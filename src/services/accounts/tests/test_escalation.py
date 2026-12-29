from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'


class EscalationTests(TestCase):
    """Staff who manage users can never gain, or give, more power than they have."""

    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(username='boss', email='boss@example.com', password='old-pass-1')
        cls.manager = cls.make_staff('manager', 'add_user', 'change_user', 'delete_user', 'view_user')
        cls.stronger = cls.make_staff('stronger', 'change_user', 'add_group')
        cls.member = User.objects.create_user(username='member', email='member@example.com', password='old-pass-1')

    @staticmethod
    def make_staff(name, *codenames):
        user = User.objects.create_user(username=name, email=f'{name}@example.com', password='old-pass-1', is_staff=True)
        user.user_permissions.set(Permission.objects.filter(
            codename__in=codenames, content_type__app_label__in=('accounts', 'auth'),
        ))
        return user

    def setUp(self):
        self.client.force_login(self.manager, backend=BACKEND)

    def data(self, user, **extra):
        return {
            'username': user.username, 'email': user.email, 'first_name': 'A', 'last_name': 'B',
            'user_type': 'client', 'is_active': 'on', **extra,
        }

    # ---- pages
    def test_manager_cannot_make_self_superuser(self):
        for name in ('accounts:user_update_full', 'accounts:user_update'):
            self.client.post(reverse(name, args=[self.manager.pk]), self.data(self.manager, is_staff='on', is_superuser='on'))
            self.manager.refresh_from_db()
            self.assertFalse(self.manager.is_superuser, name)
            self.assertTrue(self.manager.is_staff, name)

    def test_manager_cannot_create_staff_or_superuser(self):
        self.client.post(reverse('accounts:user_create'), {
            'username': 'new', 'email': 'new@example.com', 'user_type': 'client', 'is_active': 'on',
            'password1': 'Str0ng-pass-1', 'password2': 'Str0ng-pass-1', 'is_staff': 'on', 'is_superuser': 'on',
        })
        user = User.objects.get(username='new')
        self.assertFalse(user.is_superuser or user.is_staff)

    def test_manager_cannot_touch_a_stronger_user(self):
        inactive = self.make_staff('inactive', 'add_group')
        User.objects.filter(pk=inactive.pk).update(is_active=False)
        by_group = User.objects.create_user(username='grouped', email='grouped@example.com')
        group = Group.objects.create(name='Powerful')
        group.permissions.add(Permission.objects.get(codename='add_group'))
        by_group.groups.add(group)
        for target in (self.boss, self.stronger, inactive, by_group):
            password = target.password
            for name in ('user_update_full', 'user_update', 'user-password-reset-view', 'user_delete'):
                with self.subTest(target=target.username, page=name):
                    url = reverse(f'accounts:{name}', args=[target.pk])
                    self.assertEqual(self.client.get(url).status_code, 403)
                    response = self.client.post(url, self.data(
                        target, email='taken@example.com', password1='Str0ng-pass-1', password2='Str0ng-pass-1'))
                    self.assertEqual(response.status_code, 403)
            fresh = User.objects.get(pk=target.pk)
            self.assertEqual((fresh.password, fresh.email), (password, target.email))

    def test_manager_can_still_manage_a_member(self):
        self.client.post(reverse('accounts:user_update_full', args=[self.member.pk]), self.data(self.member))
        self.member.refresh_from_db()
        self.assertEqual(self.member.first_name, 'A')
        self.client.post(reverse('accounts:user-password-reset-view', args=[self.member.pk]),
                         {'password1': 'Str0ng-pass-1', 'password2': 'Str0ng-pass-1'})
        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password('Str0ng-pass-1'))
        self.client.post(reverse('accounts:user_delete', args=[self.member.pk]))
        self.assertFalse(User.objects.filter(pk=self.member.pk).exists())

    def test_superuser_can_make_a_superuser(self):
        self.client.force_login(self.boss, backend=BACKEND)
        self.client.post(reverse('accounts:user_update_full', args=[self.member.pk]),
                         self.data(self.member, is_staff='on', is_superuser='on'))
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_superuser and self.member.is_staff)

    # ---- admin
    def admin_data(self, user, **extra):
        return {
            **self.data(user), 'date_joined_0': '2026-01-01', 'date_joined_1': '10:00:00', **extra,
        }

    def test_admin_manager_cannot_gain_power(self):
        permission = Permission.objects.get(codename='add_group')
        group = Group.objects.create(name='Powerful')
        response = self.client.post(
            reverse('admin:accounts_user_change', args=[self.manager.pk]),
            self.admin_data(self.manager, is_staff='on', is_superuser='on',
                            user_permissions=[permission.pk], groups=[group.pk]),
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(pk=self.manager.pk)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.has_perm('auth.add_group'))
        self.assertFalse(user.groups.exists())
        self.assertTrue(user.has_perm('accounts.change_user'))

    def test_admin_manager_cannot_touch_a_stronger_user(self):
        for target in (self.boss, self.stronger):
            with self.subTest(target=target.username):
                password_url = reverse('admin:auth_user_password_change', args=[target.pk])
                change_url = reverse('admin:accounts_user_change', args=[target.pk])
                delete_url = reverse('admin:accounts_user_delete', args=[target.pk])
                self.assertEqual(self.client.post(password_url, {
                    'password1': 'Str0ng-pass-1', 'password2': 'Str0ng-pass-1', 'usable_password': 'true',
                }).status_code, 403)
                self.assertEqual(self.client.post(change_url, self.admin_data(target)).status_code, 403)
                self.assertEqual(self.client.post(delete_url, {'post': 'yes'}).status_code, 403)
        self.client.post(reverse('admin:accounts_user_changelist'), {
            'action': 'delete_selected', '_selected_action': [self.boss.pk], 'post': 'yes',
        })
        self.assertTrue(User.objects.filter(pk=self.boss.pk).exists())

    def test_admin_only_superuser_edits_groups(self):
        group = Group.objects.create(name='Mine')
        self.manager.groups.add(group)
        group.permissions.add(*Permission.objects.filter(codename__in=['change_group', 'add_group', 'view_group']))
        url = reverse('admin:auth_group_change', args=[group.pk])
        response = self.client.post(url, {
            'name': 'Mine', 'permissions': list(Permission.objects.values_list('pk', flat=True)),
        })
        self.assertEqual(response.status_code, 403)
        self.client.force_login(self.boss, backend=BACKEND)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_admin_superuser_can_add_user(self):
        self.client.force_login(self.boss, backend=BACKEND)
        self.client.post(reverse('admin:accounts_user_add'), {
            'username': 'fresh', 'email': 'fresh@example.com', 'usable_password': 'true',
            'password1': 'Str0ng-pass-1', 'password2': 'Str0ng-pass-1',
        })
        self.assertTrue(User.objects.filter(email='fresh@example.com').exists())
