import io
import re
import tempfile
from pathlib import Path

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'
PASSWORD = 'Str0ng-pass-1'


def photo(image_format='PNG', name='me.png'):
    data = io.BytesIO()
    Image.new('RGB', (400, 300), 'red').save(data, image_format)
    return SimpleUploadedFile(name, data.getvalue(), 'image/png')


class AccountCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(username='boss', email='boss@example.com', password=PASSWORD)
        cls.member = User.objects.create_user(username='member', email='member@example.com', password=PASSWORD)

    def setUp(self):
        cache.clear()  # the counters of the rate limits

    def confirm(self, user):
        EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)

    def login(self, email, password=PASSWORD):
        return self.client.post(reverse('account_login'), {'login': email, 'password': password})

    def logged_in(self):
        return '_auth_user_id' in self.client.session

    def mailed_link(self):
        return re.search(r'https?://testserver(\S+)', mail.outbox[-1].body).group(1)


class LoginTests(AccountCase):

    def test_everyone_lands_on_a_page_that_opens(self):
        self.confirm(self.member)
        for email, page in (('member@example.com', 'accounts:profile'), ('boss@example.com', 'dashboard:dashboard')):
            with self.subTest(email=email):
                self.login(email)
                response = self.client.get(reverse('accounts:cross-auth'), follow=True)
                self.assertEqual(response.redirect_chain, [(reverse(page), 302)])
                self.assertEqual(response.status_code, 200)
                self.client.logout()

    def test_dashboard_is_only_for_staff(self):
        self.client.force_login(self.member, backend=BACKEND)
        self.assertEqual(self.client.get(reverse('dashboard:dashboard')).status_code, 404)

    def test_unconfirmed_email_cannot_log_in_until_the_link_is_used(self):
        self.login('member@example.com')
        self.assertFalse(self.logged_in())
        self.assertEqual(mail.outbox[0].to, ['member@example.com'])
        link = self.mailed_link()
        self.client.get(link)  # mail scanners open links, so opening alone confirms nothing
        self.assertFalse(EmailAddress.objects.get(email='member@example.com').verified)
        self.client.post(link)
        self.client.logout()
        self.login('member@example.com')
        self.assertTrue(self.logged_in())

    def test_first_superuser_needs_no_email(self):
        self.login('boss@example.com')
        self.assertTrue(self.logged_in())
        self.assertEqual(mail.outbox, [])

    def test_email_is_stored_in_lower_case_once(self):
        user = User.objects.create_user(username='mixed', email='Mixed@Example.com')
        self.assertEqual(user.email, 'mixed@example.com')
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username='mixed2', email='MIXED@example.com')
        self.client.force_login(self.boss, backend=BACKEND)
        response = self.client.post(reverse('accounts:user_create'), {
            'username': 'again', 'email': 'MIXED@example.com', 'user_type': 'client',
            'password1': PASSWORD, 'password2': PASSWORD,
        })
        self.assertIn('email', response.context['form'].errors)


@override_settings(ACCOUNT_SIGNUP_ENABLED=True)
class SignupTests(AccountCase):

    def sign_up(self, email):
        return self.client.post(reverse('account_signup'), {'email': email, 'password1': PASSWORD, 'password2': PASSWORD})

    def test_sign_up_then_confirm(self):
        response = self.sign_up('new@example.com')
        self.assertRedirects(response, reverse('account_email_verification_sent'))
        self.assertFalse(self.logged_in())
        self.client.post(self.mailed_link())
        self.login('new@example.com')
        self.assertTrue(self.logged_in())

    def test_sign_up_does_not_tell_that_an_email_is_taken(self):
        self.confirm(self.member)
        response = self.sign_up('member@example.com')
        self.assertRedirects(response, reverse('account_email_verification_sent'))
        self.assertEqual(User.objects.filter(email='member@example.com').count(), 1)


class PasswordTests(AccountCase):

    def test_forgot_password(self):
        self.confirm(self.member)
        self.client.post(reverse('account_reset_password'), {'email': 'member@example.com'})
        response = self.client.get(self.mailed_link(), follow=True)
        self.client.post(response.redirect_chain[-1][0], {'password1': 'N3w-strong-pass', 'password2': 'N3w-strong-pass'})
        self.login('member@example.com', 'N3w-strong-pass')
        self.assertTrue(self.logged_in())

    def test_forgot_password_does_not_tell_who_has_an_account(self):
        pages = [self.client.post(reverse('account_reset_password'), {'email': email})
                 for email in ('member@example.com', 'nobody@example.com')]
        self.assertEqual(*[(page.status_code, page.url) for page in pages])

    def test_member_changes_own_password_and_is_told(self):
        self.confirm(self.member)
        self.client.force_login(self.member, backend=BACKEND)
        self.client.post(reverse('account_change_password'), {
            'oldpassword': PASSWORD, 'password1': 'N3w-strong-pass', 'password2': 'N3w-strong-pass'})
        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password('N3w-strong-pass'))
        self.assertEqual(mail.outbox[0].to, ['member@example.com'])


class EmailChangeTests(AccountCase):

    def test_new_email_counts_only_after_the_link_and_asks_for_the_password(self):
        self.confirm(self.member)
        self.login('member@example.com')
        url = reverse('account_email')
        response = self.client.post(url, {'action_add': '', 'email': 'next@example.com'})
        self.assertIn(reverse('account_reauthenticate'), response.url)
        self.assertEqual(mail.outbox, [])
        self.client.post(response.url, {'password': PASSWORD})
        self.client.post(url, {'action_add': '', 'email': 'next@example.com'})
        self.member.refresh_from_db()
        self.assertEqual(self.member.email, 'member@example.com')
        link = next(re.search(r'http://testserver(\S+)', m.body).group(1) for m in mail.outbox if m.to == ['next@example.com'])
        self.client.post(link)
        self.member.refresh_from_db()
        self.assertEqual(self.member.email, 'next@example.com')
        self.assertEqual(EmailAddress.objects.filter(user=self.member).count(), 1)

    def test_old_email_is_useless_after_staff_change_it(self):
        self.client.force_login(self.boss, backend=BACKEND)
        data = {'username': 'member', 'user_type': 'client', 'is_active': 'on',
                'date_joined_0': '2026-01-01', 'date_joined_1': '10:00:00'}
        for number, url in enumerate((reverse('accounts:user_update', args=[self.member.pk]),
                                      reverse('admin:accounts_user_change', args=[self.member.pk]))):
            with self.subTest(url=url):
                self.member.refresh_from_db()
                old = self.member.email
                self.confirm(self.member)
                self.client.force_login(self.boss, backend=BACKEND)
                self.assertEqual(self.client.post(url, {**data, 'email': f'new{number}@example.com'}).status_code, 302)
                self.client.logout()
                mail.outbox.clear()
                self.client.post(reverse('account_reset_password'), {'email': old})
                self.assertNotIn('/key/', mail.outbox[0].body)
                self.login(old)
                self.assertFalse(self.logged_in())


class ProfileTests(AccountCase):

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        settings = override_settings(MEDIA_ROOT=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.url = reverse('accounts:profile')
        self.client.force_login(self.member, backend=BACKEND)

    def files(self):
        return [path for path in self.folder.rglob('*') if path.is_file()]

    def test_needs_login(self):
        self.client.logout()
        self.assertRedirects(self.client.get(self.url), f'{reverse("account_login")}?next={self.url}')

    def test_member_edits_own_profile_and_nothing_else(self):
        self.client.post(self.url, {
            'first_name': 'Sam', 'last_name': 'Lee', 'phone_number': '+12025550123',
            'email': 'x@example.com', 'is_staff': 'on', 'is_superuser': 'on', 'user_type': 'administration',
        })
        self.member.refresh_from_db()
        self.assertEqual((str(self.member), str(self.member.phone_number)), ('Sam Lee', '+12025550123'))
        self.assertEqual((self.member.email, self.member.user_type), ('member@example.com', 'client'))
        self.assertFalse(self.member.is_staff or self.member.is_superuser)

    def test_phone_needs_a_country_code(self):
        response = self.client.post(self.url, {'phone_number': '0300 1234567'})
        self.assertIn('phone_number', response.context['form'].errors)
        self.client.post(self.url, {'phone_number': '+92 300 1234567'})
        self.member.refresh_from_db()
        self.assertEqual(self.member.phone_number, '+923001234567')

    def test_new_photo_replaces_the_old_file(self):
        self.client.post(self.url, {'profile_image': photo()})
        first = self.files()
        self.assertEqual(len(first), 1)
        self.client.post(self.url, {'profile_image': photo('JPEG', 'other.jpg')})
        second = self.files()
        self.assertEqual(len(second), 1)
        self.assertNotEqual(first, second)
        self.client.post(self.url, {'first_name': 'Sam'})
        self.assertEqual(self.files(), second)
        self.client.post(self.url, {'profile_image-clear': 'on'})
        self.assertEqual(self.files(), [])

    def test_bad_photos_are_refused(self):
        big = photo()
        big.size = 6 * 1024 * 1024
        for name, file in (('not a photo', SimpleUploadedFile('a.png', b'<script>', 'image/png')),
                           ('other format with a png name', photo('TIFF')),):
            with self.subTest(name):
                response = self.client.post(self.url, {'profile_image': file})
                self.assertIn('profile_image', response.context['form'].errors)
        with self.subTest('too large'):
            from src.services.accounts.forms import ProfileForm
            self.assertIn('profile_image', ProfileForm({}, {'profile_image': big}, instance=self.member).errors)
        self.assertEqual(self.files(), [])
