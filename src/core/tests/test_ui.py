import re
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.messages import constants
from django.core.management import call_command
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.views.defaults import server_error

from src.apps.whisper.main import send_email
from src.apps.whisper.models import EmailNotification
from src.core.bll import get_or_create_application

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'
STATIC = Path(settings.BASE_DIR) / 'static'


class UiTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username='admin', email='admin@example.com', password='x')
        cls.member = User.objects.create_user(username='member', email='member@example.com', password='x')
        cls.group = Group.objects.create(name='Editors')
        EmailNotification.objects.create(recipient='a@example.com', subject='Hello', status='failed')

    def open_as(self, user):
        self.client.force_login(user, backend=BACKEND)

    def test_pages_use_only_local_files_and_no_inline_code(self):
        """The strict content security policy of the security step depends on this."""
        pages = {
            None: ['website:home', 'account_login', 'account_signup', 'account_reset_password', 'account_request_login_code'],
            self.admin: ['website:home', 'dashboard:dashboard', 'accounts:user_list', 'accounts:user_create',
                         'whisper:emailnotification-list', 'accounts:group_list', 'accounts:group_create', 'account_change_password',
                         'account_logout', 'accounts:profile', 'account_email', 'mfa_index', 'api:key_list', 'notes:note_list', 'notes:note_create', 'core:site_settings', 'usersessions_list',
                         ('accounts:user_detail', self.member.pk), ('accounts:user_delete', self.member.pk),
                         ('accounts:user_update', self.member.pk), ('accounts:user_access', self.member.pk)],
        }
        for user, names in pages.items():
            if user:
                self.open_as(user)
            for name in names:
                url = reverse(name) if isinstance(name, str) else reverse(name[0], args=name[1:])
                with self.subTest(url=url):
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 200)
                    html = response.content.decode()
                    self.assertNotRegex(html, r'(?:src|href)="(?:https?:)?//')
                    self.assertNotRegex(html, r'<style|\sstyle="|\son[a-z]+="')
                    for tag in re.findall(r'<script[^>]*>', html):
                        self.assertTrue('src=' in tag or 'application/json' in tag, tag)
                    self.assertIn('data-theme-choice' if user else 'js/theme.js', html)
                    self.assertEqual(html.count('<h1'), 1)

    def test_brand_shows_our_logo_until_one_is_uploaded(self):
        app = get_or_create_application()
        for name, first, rest in (('Django Boilerplate', 'Django', 'Boilerplate'), ('Acme', 'Acme', None)):
            with self.subTest(name=name):
                app.name = name
                app.save()
                response = self.client.get(reverse('account_login'))
                self.assertContains(response, 'img/logo-light-theme.png')
                self.assertContains(response, 'img/favicon.png')
                self.assertContains(response, f'<span class="brand-name">{first}')
                self.assertEqual('brand-name-rest' in response.content.decode(), rest is not None)
        app.logo, app.favicon = 'core/application/images/own.png', 'core/application/images/own.ico'
        app.save()
        response = self.client.get(reverse('account_login'))
        self.assertContains(response, 'images/own.png')
        self.assertContains(response, 'images/own.ico')
        self.assertNotContains(response, 'img/logo-light-theme.png')

    def test_pages_admin_and_emails_share_one_colour(self):
        self.open_as(self.admin)
        self.assertContains(self.client.get(reverse('admin:index')), settings.BRAND_COLORS[settings.BRAND_COLOR])
        with override_settings(BRAND_COLOR='red'):
            for response in (self.client.get('/'), server_error(RequestFactory().get('/'))):
                self.assertIn('data-bs-theme-primary="red"', response.content.decode())
            html = send_email('Hello', 'Text', ['a@example.com'], link='/')[0].html
        self.assertEqual(html.count(settings.BRAND_COLORS['red']), 2)  # the button and the link to the site

    def test_brand_colours_are_the_ones_tabler_uses(self):
        css = (STATIC / 'vendor/tabler/tabler-themes.min.css').read_text(encoding='utf-8')
        for name, value in settings.BRAND_COLORS.items():
            with self.subTest(name=name):
                rgb = ', '.join(str(int(value[start:start + 2], 16)) for start in (1, 3, 5))
                self.assertIn(f'[data-theme-primary={name}]{{--tblr-primary-rgb:{rgb}}}', css)

    def test_every_icon_exists(self):
        names = set(re.findall(r'<symbol id="([^"]+)"', (STATIC / 'img/icons.svg').read_text()))
        templates = [*Path(settings.BASE_DIR, 'templates').rglob('*.html'),
                     *Path(settings.BASE_DIR, 'src').rglob('templates/**/*.html')]
        used = set()
        for path in templates:
            used |= set(re.findall(r"""{% icon '([^']+)'|icon_name='([^']+)'""", path.read_text()))
        used = {a or b for a, b in used}
        self.assertTrue(used)
        self.assertEqual(used - names, set())

    def test_static_files_collect_with_hashed_names(self):
        with tempfile.TemporaryDirectory() as folder, override_settings(STATIC_ROOT=folder, STORAGES={
            'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
            'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
        }):
            call_command('collectstatic', interactive=False, verbosity=0)
            self.assertRegex(self.client.get('/').content.decode(), r'tabler\.min\.[0-9a-f]+\.css')

    def test_delete_page_has_the_part_the_dialog_shows(self):
        self.open_as(self.admin)
        for url, cancel in (
            (reverse('accounts:user_delete', args=[self.member.pk]), reverse('accounts:user_detail', args=[self.member.pk])),
            (reverse('accounts:group_delete', args=[self.group.pk]), reverse('accounts:group_list')),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'data-dialog-content')
                self.assertContains(response, f'href="{cancel}"')
                self.assertEqual(self.client.post(url).status_code, 302)
        self.assertFalse(User.objects.filter(pk=self.member.pk).exists())

    def test_menu_shows_only_what_the_person_may_open(self):
        self.open_as(self.member)
        html = self.client.get(reverse('account_change_password')).content.decode()
        for url in (reverse('dashboard:dashboard'), reverse('accounts:user_list'), reverse('admin:index'),
                    reverse('whisper:emailnotification-list'),
                    reverse('accounts:user_update', args=[self.member.pk])):
            self.assertNotIn(f'href="{url}"', html)
        self.open_as(self.admin)
        response = self.client.get(reverse('dashboard:dashboard'))
        self.assertContains(response, f'href="{reverse("admin:index")}"')

    def test_forms_have_one_form_tag_and_one_token(self):
        self.open_as(self.member)
        html = self.client.get(reverse('accounts:profile')).content.decode()
        content = html[html.index('<main'):]
        self.assertEqual(content.count('<form'), 1)
        self.assertEqual(content.count('csrfmiddlewaretoken'), 1)
        self.assertIn('multipart/form-data', content)  # the profile photo

    def test_signup_link_follows_the_setting(self):
        link = f'href="{reverse("account_signup")}"'
        self.assertNotContains(self.client.get(reverse('account_login')), link)
        with override_settings(ACCOUNT_SIGNUP_ENABLED=True):
            self.assertContains(self.client.get(reverse('account_login')), link)

    def test_empty_list(self):
        self.open_as(self.admin)
        response = self.client.get(reverse('accounts:user_list'), {'search': 'nobody-has-this'})
        self.assertContains(response, 'Nothing matches this search')

    def test_expired_form_page(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse('account_login'), {'login': 'a', 'password': 'b'})
        self.assertContains(response, 'This form has expired', status_code=403)

    def test_too_many_attempts_page(self):
        with override_settings(ACCOUNT_RATE_LIMITS={'login': '1/m/ip'}):
            for _ in range(2):
                response = self.client.post(reverse('account_login'), {'login': 'a@example.com', 'password': 'b'})
        self.assertContains(response, 'Too many attempts', status_code=429)

    def test_error_page_does_not_need_the_database(self):
        with self.assertNumQueries(0):
            response = server_error(RequestFactory().get('/'))
        self.assertContains(response, 'Something went wrong', status_code=500)

    def test_error_message_is_red(self):
        self.assertEqual(settings.MESSAGE_TAGS[constants.ERROR], 'danger')
        self.open_as(self.admin)
        response = self.client.post(reverse('accounts:user_access', args=[self.member.pk]), follow=True)
        self.assertContains(response, 'alert alert-success')
