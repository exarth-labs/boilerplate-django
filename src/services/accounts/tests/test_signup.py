from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

User = get_user_model()
DATA = {'email': 'new@example.com', 'username': 'new', 'password1': 'Str0ng-pass-1', 'password2': 'Str0ng-pass-1'}


class SignupTests(TestCase):

    def test_signup_is_closed_by_default(self):
        response = self.client.get(reverse('account_signup'))
        self.assertTemplateUsed(response, 'account/signup_closed.html')
        self.client.post(reverse('account_signup'), DATA)
        self.assertFalse(User.objects.exists())

    @override_settings(ACCOUNT_SIGNUP_ENABLED=True)
    def test_signup_can_be_opened(self):
        self.client.post(reverse('account_signup'), DATA)
        self.assertTrue(User.objects.filter(email='new@example.com', is_staff=False, is_superuser=False).exists())
