from datetime import timedelta
from io import StringIO

from allauth.account.models import EmailAddress
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from allauth.mfa.totp.internal.auth import TOTP
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from src.apps.audit.models import AuditEvent

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'
PASSWORD = 'Long-test-pass-91'


class AuditCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(username='boss', email='boss@example.com', password=PASSWORD)
        cls.staff = User.objects.create_user(username='staff', email='staff@example.com', password=PASSWORD, is_staff=True)
        cls.member = User.objects.create_user(username='member', email='member@example.com', password=PASSWORD)
        EmailAddress.objects.create(user=cls.member, email=cls.member.email, verified=True, primary=True)
        cls.group = Group.objects.create(name='Editors')
        cls.view = Permission.objects.get(codename='view_auditevent')

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        AuditEvent.objects.all().delete()

    def events(self, action):
        return list(AuditEvent.objects.filter(action=action).order_by('id'))

    def one(self, action):
        events = self.events(action)
        self.assertEqual(len(events), 1, AuditEvent.objects.all())
        return events[0]

    def as_boss(self):
        self.client.force_login(self.boss, backend=BACKEND)
        AuditEvent.objects.all().delete()


class RecordTests(AuditCase):

    def log_in(self, login, password):
        return self.client.post(reverse('account_login'), {'login': login, 'password': password}, REMOTE_ADDR='10.1.2.3')

    def test_login_logout_and_failures(self):
        self.log_in(self.member.email, 'wrong-pass')
        failed = self.one('login_failed')
        self.assertEqual((failed.actor, failed.target, failed.ip), (None, 'member@example.com', '10.1.2.3'))
        self.log_in(self.member.email, PASSWORD)
        self.assertEqual(self.one('login').actor, self.member)
        self.client.post(reverse('account_logout'))
        self.assertEqual(self.one('logout').actor_name, 'member@example.com')

    def test_unknown_login_text_and_passwords_are_never_kept(self):
        self.log_in('my-secret-password@example.com', 'another-secret')
        self.assertEqual(self.one('login_failed').target, 'Unknown account')
        self.as_boss()
        self.client.post(reverse('accounts:user-password-reset-view', args=[self.member.pk]),
                         {'password1': 'Brand-new-pass-77', 'password2': 'Brand-new-pass-77'})
        self.assertEqual(self.one('password').target, 'member@example.com')
        everything = str(list(AuditEvent.objects.values()))
        for secret in ('secret', 'Brand-new', 'pbkdf2', 'md5$'):
            self.assertNotIn(secret, everything)

    def test_wrong_code_is_recorded(self):
        TOTP.activate(self.member, 'JBSWY3DPEHPK3PXP')
        RecoveryCodes.activate(self.member)
        self.log_in(self.member.email, PASSWORD)
        self.assertEqual(self.events('login'), [])
        self.client.post(reverse('mfa_authenticate'), {'code': '000000'})
        self.assertEqual(self.one('login_failed').changes, {'step': 'code'})

    def test_new_power_from_our_page_and_from_admin(self):
        self.as_boss()
        page = reverse('accounts:user_update', args=[self.member.pk])
        self.client.post(page, {'username': 'member', 'email': 'member@example.com', 'user_type': 'client',
                                'is_active': 'on', 'is_staff': 'on'})
        event = self.one('changed')
        self.assertEqual((event.actor, event.target), (self.boss, 'member@example.com'))
        self.assertEqual(event.changes['is_staff'], [False, True])
        self.assertNotIn('email', event.changes)

        AuditEvent.objects.all().delete()
        self.client.post(reverse('admin:accounts_user_delete', args=[self.staff.pk]), {'post': 'yes'})
        self.assertEqual(self.one('deleted').target, 'staff@example.com')

    def test_groups_and_permissions(self):
        self.as_boss()
        change = Permission.objects.get(codename='change_user')
        page = reverse('accounts:user_access', args=[self.member.pk])
        self.client.post(page, {'groups': [self.group.pk], 'user_permissions': [change.pk]})
        self.assertEqual([event.changes for event in self.events('access')],
                         [{'added': ['Editors']}, {'added': ['change_user']}])
        AuditEvent.objects.all().delete()
        self.client.post(page, {})
        self.assertEqual([event.changes for event in self.events('access')],
                         [{'removed': ['Editors']}, {'removed': ['change_user']}])

    def test_clear_says_what_was_lost_from_both_sides(self):
        self.group.permissions.add(self.view)
        self.member.groups.add(self.group)
        AuditEvent.objects.all().delete()
        self.group.user_set.clear()
        self.assertEqual(self.one('access').changes, {'removed': ['member@example.com']})
        AuditEvent.objects.all().delete()
        self.member.groups.add(self.group)
        AuditEvent.objects.all().delete()
        self.member.groups.clear()
        self.assertEqual(self.one('access').changes, {'removed': ['Editors']})
        AuditEvent.objects.all().delete()
        self.group.permissions.clear()
        self.assertEqual(self.one('access').changes, {'removed': ['view_auditevent']})

    def test_nothing_to_say_means_no_event(self):
        self.member.first_name = 'New'
        self.member.save()
        self.member.save(update_fields=['last_login'])
        self.assertEqual(AuditEvent.objects.count(), 0)

    def test_name_stays_after_the_person_is_deleted(self):
        self.as_boss()
        Group.objects.create(name='Later')
        self.group.delete()
        self.client.post(reverse('accounts:group_create'), {'name': 'Mine'})
        User.objects.get(pk=self.boss.pk).delete()
        event = AuditEvent.objects.get(target='Mine')
        self.assertEqual((event.actor, event.actor_name), (None, 'boss@example.com'))


class PageTests(AuditCase):

    def test_who_can_open_the_log(self):
        url = reverse('audit:event_list')
        self.assertEqual(self.client.get(url).status_code, 302)
        self.member.user_permissions.add(self.view)
        for user, status in ((self.member, 404), (self.staff, 403), (self.boss, 200)):
            self.client.force_login(user, backend=BACKEND)
            self.assertEqual(self.client.get(url).status_code, status, user)
        self.staff.user_permissions.add(self.view)
        self.client.force_login(self.staff, backend=BACKEND)
        self.assertContains(self.client.get(url), 'view_auditevent')

    def test_search(self):
        self.as_boss()
        self.client.post(reverse('accounts:group_create'), {'name': 'Writers <b>'})
        url = reverse('audit:event_list')
        self.assertContains(self.client.get(url, {'search': 'writers'}), 'Writers &lt;b&gt;')
        self.assertNotContains(self.client.get(url, {'action': 'login'}), 'Writers')
        self.assertContains(self.client.get(url, {'day': timezone.localdate().isoformat()}), 'Writers')

    def test_nobody_can_change_it(self):
        self.as_boss()
        event = AuditEvent.objects.create(action='login')
        self.assertEqual(self.client.get(reverse('admin:audit_auditevent_changelist')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin:audit_auditevent_add')).status_code, 403)
        self.assertEqual(self.client.post(reverse('admin:audit_auditevent_delete', args=[event.pk]), {'post': 'yes'}).status_code, 403)
        self.client.post(reverse('admin:audit_auditevent_change', args=[event.pk]), {'action': 'logout'})
        event.refresh_from_db()
        self.assertEqual(event.action, 'login')
        self.assertEqual(Permission.objects.filter(content_type__app_label='audit').count(), 1)

    def test_old_events_are_deleted_by_the_command(self):
        old, new = AuditEvent.objects.create(action='login'), AuditEvent.objects.create(action='login')
        AuditEvent.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=400))
        call_command('delete_old_audit_events', stdout=StringIO())
        self.assertEqual(list(AuditEvent.objects.all()), [new])
