from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from allauth.socialaccount.models import SocialAccount, SocialApp
from allauth.usersessions.models import UserSession
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'


def permission(codename):
    return Permission.objects.get(codename=codename)


class AccessCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(username='boss', email='boss@example.com', password='x')
        cls.member = User.objects.create_user(username='member', email='member@example.com')
        cls.staff = User.objects.create_user(username='staff', email='staff@example.com', is_staff=True)
        cls.staff.user_permissions.set(Permission.objects.all())  # every permission, but not a superuser
        cls.group = Group.objects.create(name='Editors')
        cls.group.permissions.add(permission('view_user'))

    def setUp(self):
        self.client.force_login(self.boss, backend=BACKEND)


class GroupPageTests(AccessCase):

    def test_add_change_and_delete(self):
        self.client.post(reverse('accounts:group_create'), {'name': 'Support', 'permissions': [permission('view_user').pk]})
        group = Group.objects.get(name='Support')
        self.assertEqual(list(group.permissions.values_list('codename', flat=True)), ['view_user'])
        self.client.post(reverse('accounts:group_update', args=[group.pk]), {
            'name': 'Help desk', 'permissions': [permission('change_user').pk, permission('view_emailnotification').pk]})
        group.refresh_from_db()
        self.assertEqual(group.name, 'Help desk')
        self.assertEqual(set(group.permissions.values_list('codename', flat=True)), {'change_user', 'view_emailnotification'})
        self.client.post(reverse('accounts:group_delete', args=[group.pk]))
        self.assertFalse(Group.objects.filter(pk=group.pk).exists())

    def test_list_counts_users_and_permissions(self):
        self.group.permissions.add(permission('change_user'))
        self.group.user_set.add(self.member, self.staff, self.boss)
        row = self.client.get(reverse('accounts:group_list')).context['object_list'][0]
        self.assertEqual((row.user_count, row.permission_count), (3, 2))

    def test_list_does_not_query_for_each_group(self):
        url = reverse('accounts:group_list')
        self.client.get(url)
        with self.assertNumQueries(5):
            self.client.get(url)
        Group.objects.bulk_create(Group(name=f'Group {i}') for i in range(15))
        with self.assertNumQueries(5):
            self.client.get(url)

    def test_delete_page_says_who_is_affected(self):
        self.group.user_set.add(self.member)
        self.assertContains(self.client.get(reverse('accounts:group_delete', args=[self.group.pk])), '1 user will lose')

    def test_a_permission_the_page_does_not_show_is_refused(self):
        hidden = permission('change_emailaddress')
        url = reverse('accounts:group_update', args=[self.group.pk])
        self.assertNotContains(self.client.get(url), f'value="{hidden.pk}"')
        response = self.client.post(url, {'name': 'Editors', 'permissions': [hidden.pk]})
        self.assertIn('permissions', response.context['form'].errors)
        self.assertFalse(self.group.permissions.filter(pk=hidden.pk).exists())

    def test_a_hidden_permission_given_before_is_kept(self):
        hidden = permission('change_emailaddress')
        self.group.permissions.add(hidden)
        self.client.post(reverse('accounts:group_update', args=[self.group.pk]), {'name': 'Editors'})
        self.assertEqual(list(self.group.permissions.all()), [hidden])

    def test_a_rejected_form_keeps_the_choices(self):
        change = permission('change_user')
        response = self.client.post(reverse('accounts:group_create'), {'name': '', 'permissions': [change.pk]})
        self.assertContains(response, f'value="{change.pk}" checked')

    def test_only_superusers_open_these_pages(self):
        self.client.force_login(self.staff, backend=BACKEND)
        for name, args in (('group_list', []), ('group_create', []), ('group_update', [self.group.pk]),
                           ('group_delete', [self.group.pk]), ('user_access', [self.staff.pk])):
            url = reverse(f'accounts:{name}', args=args)
            with self.subTest(name):
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, {'name': 'x'}).status_code, 404)
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, 'Editors')


class UserAccessTests(AccessCase):

    def url(self, user):
        return reverse('accounts:user_access', args=[user.pk])

    def test_groups_and_extra_permissions(self):
        self.client.post(self.url(self.member), {
            'groups': [self.group.pk], 'user_permissions': [permission('view_emailnotification').pk]})
        user = User.objects.get(pk=self.member.pk)
        self.assertTrue(user.has_perm('accounts.view_user') and user.has_perm('whisper.view_emailnotification'))
        self.assertContains(self.client.get(self.url(user)), 'by group')
        self.client.post(self.url(user), {})
        user = User.objects.get(pk=self.member.pk)
        self.assertEqual(user.get_all_permissions(), set())

    def test_a_superuser_has_no_access_page(self):
        self.assertEqual(self.client.get(self.url(self.boss)).status_code, 404)

    def test_user_list_filters(self):
        self.group.user_set.add(self.member)
        User.objects.create_user(username='sam', email='sam@example.com', first_name='Sam', last_name='Lee', is_active=False)
        for query, expected in (({'group': self.group.pk}, {'member'}), ({'is_active': 'false'}, {'sam'}),
                                ({'search': 'sam lee'}, {'sam'}), ({'search': 'MEMBER@'}, {'member'})):
            with self.subTest(query):
                response = self.client.get(reverse('accounts:user_list'), query)
                self.assertEqual({user.username for user in response.context['object_list']}, expected)


class OwnAccountTests(AccessCase):
    """A superuser cannot lock everybody out by mistake."""

    def test_cannot_delete_yourself(self):
        self.assertEqual(self.client.post(reverse('accounts:user_delete', args=[self.boss.pk])).status_code, 403)
        self.assertEqual(self.client.post(
            reverse('admin:accounts_user_delete', args=[self.boss.pk]), {'post': 'yes'}).status_code, 403)
        self.client.post(reverse('admin:accounts_user_changelist'), {
            'action': 'delete_selected', '_selected_action': [self.boss.pk], 'post': 'yes'})
        self.assertTrue(User.objects.filter(pk=self.boss.pk).exists())

    def test_cannot_switch_off_your_own_power(self):
        data = {'username': 'boss', 'email': 'boss@example.com', 'first_name': 'New', 'user_type': 'administration',
                'date_joined_0': '2026-01-01', 'date_joined_1': '10:00:00'}
        for url in (reverse('accounts:user_update', args=[self.boss.pk]),
                    reverse('admin:accounts_user_change', args=[self.boss.pk])):
            with self.subTest(url):
                User.objects.filter(pk=self.boss.pk).update(first_name='')
                self.assertEqual(self.client.post(url, data).status_code, 302)
                self.boss.refresh_from_db()
                self.assertEqual(self.boss.first_name, 'New')
                self.assertTrue(self.boss.is_active and self.boss.is_staff and self.boss.is_superuser)


class AdminRecordTests(AccessCase):

    def test_login_records_are_only_for_superusers(self):
        """An email or social record of someone else is a way into their account."""
        EmailAddress.objects.create(user=self.member, email='member@example.com')
        for model in (Group, EmailAddress, Authenticator, UserSession, SocialAccount, SocialApp):
            url = reverse(f'admin:{model._meta.app_label}_{model._meta.model_name}_changelist')
            add = reverse(f'admin:{model._meta.app_label}_{model._meta.model_name}_add')
            with self.subTest(model=model.__name__):
                self.client.force_login(self.staff, backend=BACKEND)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.get(add).status_code, 403)
                self.client.force_login(self.boss, backend=BACKEND)
                self.assertEqual(self.client.get(url).status_code, 200)
