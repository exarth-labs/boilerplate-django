import re
import time

from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from allauth.mfa.totp.internal.auth import TOTP, format_hotp_value, hotp_value
from allauth.usersessions.models import UserSession
from django.contrib.auth import SESSION_KEY, get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from src.core.templatetags.core_tags import device

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'
PASSWORD = 'Long-test-pass-91'
SECRET = 'JBSWY3DPEHPK3PXP'


def totp_code():
    return format_hotp_value(hotp_value(SECRET, int(time.time()) // 30))


class SecurityCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.member = User.objects.create_user(username='member', email='member@example.com', password=PASSWORD)
        cls.staff = User.objects.create_user(username='staff', email='staff@example.com', password=PASSWORD, is_staff=True)
        cls.boss = User.objects.create_superuser(username='boss', email='boss@example.com', password=PASSWORD)
        for user in (cls.member, cls.staff):
            EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)

    def setUp(self):
        cache.clear()  # the login limits live there
        self.addCleanup(cache.clear)

    def log_in(self, user, password=PASSWORD, client=None, **extra):
        return (client or self.client).post(
            reverse('account_login'), {'login': user.email, 'password': password}, **extra)

    def logged_in(self, client=None):
        return SESSION_KEY in (client or self.client).session


class LockoutTests(SecurityCase):

    def test_five_wrong_passwords_close_the_account_for_every_address(self):
        for number in range(5):
            self.log_in(self.member, 'wrong', REMOTE_ADDR=f'10.0.0.{number}')
        response = self.log_in(self.member, REMOTE_ADDR='10.0.0.99')
        self.assertFalse(self.logged_in())
        self.assertContains(response, 'Too many failed login attempts')
        other = Client()
        self.log_in(self.staff, client=other, REMOTE_ADDR='10.0.0.99')
        self.assertTrue(self.logged_in(other))

    def test_right_password_works_before_the_limit(self):
        for _ in range(4):
            self.log_in(self.member, 'wrong')
        self.log_in(self.member)
        self.assertTrue(self.logged_in())

    def test_admin_has_no_login_of_its_own(self):
        url = reverse('admin:login')
        for method in (self.client.get, self.client.post):
            response = method(url, {'username': self.boss.email, 'password': PASSWORD, 'next': '/admin/'})
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse('account_login')))
        self.assertFalse(self.logged_in())


class TwoFactorTests(SecurityCase):

    def test_password_alone_is_not_enough(self):
        TOTP.activate(self.staff, SECRET)
        response = self.log_in(self.staff)
        self.assertRedirects(response, reverse('mfa_authenticate'))
        self.assertFalse(self.logged_in())
        self.client.post(reverse('mfa_authenticate'), {'code': '000000'})
        self.assertFalse(self.logged_in())
        code = totp_code()
        self.client.post(reverse('mfa_authenticate'), {'code': code})
        self.assertTrue(self.logged_in())

        again = Client()  # a code that somebody saw does not work a second time
        self.log_in(self.staff, client=again)
        again.post(reverse('mfa_authenticate'), {'code': code})
        self.assertFalse(self.logged_in(again))

    def test_wrong_codes_are_limited(self):
        TOTP.activate(self.staff, SECRET)
        self.log_in(self.staff)
        for _ in range(5):
            self.client.post(reverse('mfa_authenticate'), {'code': '000000'})
        self.client.post(reverse('mfa_authenticate'), {'code': totp_code()})
        self.assertFalse(self.logged_in())

    def test_secrets_are_encrypted(self):
        TOTP.activate(self.staff, SECRET)
        RecoveryCodes.activate(self.staff)
        saved = {item.type: item.data for item in Authenticator.objects.all()}
        self.assertNotIn(SECRET, str(saved['totp']))
        self.assertTrue(saved['totp']['secret'].startswith('gAAAA'))
        self.assertTrue(saved['recovery_codes']['seed'].startswith('gAAAA'))

    def test_recovery_code_works_once(self):
        TOTP.activate(self.staff, SECRET)
        code = RecoveryCodes.activate(self.staff).get_unused_codes()[0]
        for expected in (True, False):
            client = Client()
            self.log_in(self.staff, client=client)
            client.post(reverse('mfa_authenticate'), {'code': code})
            self.assertEqual(self.logged_in(client), expected)

    @override_settings(STAFF_2FA_REQUIRED=True)
    def test_staff_must_set_it_up(self):
        for user in (self.staff, self.boss):
            with self.subTest(user=user.username):
                self.client.force_login(user, backend=BACKEND)
                for url in (reverse('dashboard:dashboard'), reverse('admin:index'), reverse('accounts:user_list'),
                            reverse('accounts:profile'), '/media/accounts/images/profiles/x.png'):
                    self.assertRedirects(self.client.get(url), reverse('mfa_index'), msg_prefix=url)
                    self.assertRedirects(self.client.post(url), reverse('mfa_index'), msg_prefix=url)
                for name in ('mfa_index', 'account_email', 'account_change_password', 'account_logout',
                             'usersessions_list'):
                    self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
                RecoveryCodes.activate(user)  # these alone are not a second step
                self.assertRedirects(self.client.get(reverse('admin:index')), reverse('mfa_index'))
                TOTP.activate(user, SECRET)
                self.assertEqual(self.client.get(reverse('admin:index')).status_code,
                                 200)

    @override_settings(STAFF_2FA_REQUIRED=True)
    def test_others_choose_for_themselves(self):
        self.client.force_login(self.member, backend=BACKEND)
        self.assertEqual(self.client.get(reverse('accounts:profile')).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('website:home')).status_code, 200)

    def test_set_up_asks_the_password_and_shows_the_qr_code(self):
        self.log_in(self.staff)
        url = reverse('mfa_activate_totp')
        ask = self.client.get(url).url
        self.assertTrue(ask.startswith(reverse('account_reauthenticate')))
        self.client.post(ask, {'password': 'wrong'})
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.post(ask, {'password': PASSWORD})
        response = self.client.get(url)
        self.assertContains(response, 'data:image/svg+xml')


class EmailedCodeTests(SecurityCase):

    def ask(self, email):
        return self.client.post(reverse('account_request_login_code'), {'email': email})

    def test_code_logs_in(self):
        self.ask(self.member.email)
        code = re.search(r'^([A-Z0-9]{3,}-?[A-Z0-9]{2,})$', mail.outbox[-1].body, re.M).group(1)
        self.client.post(reverse('account_confirm_login_code'), {'code': code})
        self.assertTrue(self.logged_in())

    def test_code_does_not_skip_the_second_step(self):
        TOTP.activate(self.member, SECRET)
        self.ask(self.member.email)
        code = re.search(r'^([A-Z0-9]{3,}-?[A-Z0-9]{2,})$', mail.outbox[-1].body, re.M).group(1)
        response = self.client.post(reverse('account_confirm_login_code'), {'code': code})
        self.assertRedirects(response, reverse('mfa_authenticate'))
        self.assertFalse(self.logged_in())

    def test_answer_does_not_tell_who_has_an_account(self):
        known, unknown = self.ask(self.member.email), self.ask('nobody@example.com')
        self.assertEqual((known.status_code, known.url), (unknown.status_code, unknown.url))


class SessionTests(SecurityCase):

    def test_activity_is_saved_once_a_minute(self):
        self.log_in(self.member)
        url = reverse('accounts:profile')
        self.client.get(url)
        first = self.client.session['active_at']
        self.client.get(url)
        self.assertEqual(self.client.session['active_at'], first)
        session = self.client.session
        session['active_at'] = first - 61
        session.save()
        response = self.client.get(url)
        self.assertGreaterEqual(self.client.session['active_at'], first)
        self.assertIn('sessionid', response.cookies)

    @override_settings(SESSION_COOKIE_AGE=1)
    def test_idle_session_ends(self):
        self.log_in(self.member)
        self.assertEqual(self.client.get(reverse('accounts:profile')).status_code, 200)
        time.sleep(1.1)
        self.assertEqual(self.client.get(reverse('accounts:profile')).status_code, 302)

    def test_session_ends_with_the_browser(self):
        self.log_in(self.member)
        self.assertEqual(self.client.cookies['sessionid']['max-age'], '')

    def test_person_sees_and_ends_only_their_own_devices(self):
        phone, stranger = Client(), Client()
        self.log_in(self.member, HTTP_USER_AGENT='Mozilla/5.0 (Macintosh; Intel Mac OS X) Chrome/140 Safari/537')
        self.log_in(self.member, client=phone, HTTP_USER_AGENT='Mozilla/5.0 (iPhone; CPU Mac OS X) Version/19 Safari/604')
        self.log_in(self.staff, client=stranger, HTTP_USER_AGENT='Mozilla/5.0 (X11; Linux) Firefox/150')
        url = reverse('usersessions_list')
        response = self.client.get(url, HTTP_USER_AGENT='Mozilla/5.0 (Macintosh; Intel Mac OS X) Chrome/140 Safari/537')
        self.assertContains(response, 'Chrome on macOS')
        self.assertContains(response, 'Safari on iPhone')
        self.assertNotContains(response, 'Firefox')
        self.client.post(url)
        self.assertTrue(self.logged_in())
        self.assertEqual(phone.get(reverse('accounts:profile')).status_code, 302)
        self.assertTrue(self.logged_in(stranger))
        self.assertEqual(UserSession.objects.filter(user=self.member).count(), 1)

    def test_device_names(self):
        for agent, name in (('Mozilla/5.0 (Windows NT 10.0) Chrome/140 Safari/537 Edg/140', 'Edge on Windows'),
                            ('Mozilla/5.0 (Linux; Android 16) Chrome/140', 'Chrome on Android'),
                            ('curl/8', 'Unknown browser'), ('', 'Unknown browser')):
            self.assertEqual(device(agent), name)


class PolicyTests(SecurityCase):

    def test_every_page_has_a_content_security_policy(self):
        for url in (reverse('website:home'), reverse('account_login'), '/missing/'):
            policy = self.client.get(url).headers['Content-Security-Policy']
            self.assertIn("default-src 'self'", policy)
            self.assertIn("frame-ancestors 'none'", policy)
            self.assertNotIn('unsafe', policy)
