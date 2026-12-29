from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.forms import ModelForm
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column

from .emails import drop_old_addresses


class PowerFieldsMixin:
    """Only a superuser can make someone staff or superuser."""
    power_fields = ('is_staff', 'is_superuser')

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        if not actor.is_superuser:
            for name in self.power_fields:
                del self.fields[name]

    def status_row(self):
        names = [name for name in ('user_type', *self.power_fields, 'is_active') if name in self.fields]
        return Row(*[Column(name, css_class='form-group col-md-3 mb-0') for name in names])


class UserCreateForm(PowerFieldsMixin, UserCreationForm):

    class Meta:
        model = get_user_model()  # Replace with your custom User model if needed
        fields = (
            "username",
            "email",
            "phone_number",
            "first_name",
            "last_name",
            "user_type",
            "is_staff",
            "is_superuser",
            "is_active",
            "password1",
            "password2",
        )
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Last name"}),
            "email": forms.EmailInput(attrs={"placeholder": "name@example.com"}),
            "username": forms.TextInput(attrs={"placeholder": "Username"}),
            "password1": forms.PasswordInput(attrs={"placeholder": "Password"}),
            "password2": forms.PasswordInput(attrs={"placeholder": "Confirm Password"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='form-group col-md-6 mb-0'),
                Column('last_name', css_class='form-group col-md-6 mb-0'),
            ),
            Row(
                Column('username', css_class='form-group col-md-4 mb-0'),
                Column('email', css_class='form-group col-md-4 mb-0'),
                Column('phone_number', css_class='form-group col-md-4 mb-0'),
            ),
            Row(
                Column('password1', css_class='form-group col-md-6 mb-0'),
                Column('password2', css_class='form-group col-md-6 mb-0'),
            ),
            self.status_row(),
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
        return user


class UserUpdateForm(PowerFieldsMixin, ModelForm):

    class Meta:
        model = get_user_model()  # Replace with your custom User model if needed
        fields = (
            "username",
            "email",
            "phone_number",
            "first_name",
            "last_name",
            "user_type",
            "is_staff",
            "is_superuser",
            "is_active",
        )
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Last name"}),
            "email": forms.EmailInput(attrs={"placeholder": "name@example.com"}),
            "username": forms.TextInput(attrs={"placeholder": "Username"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='form-group col-md-6 mb-0'),
                Column('last_name', css_class='form-group col-md-6 mb-0'),
            ),
            Row(
                Column('username', css_class='form-group col-md-4 mb-0'),
                Column('email', css_class='form-group col-md-4 mb-0'),
                Column('phone_number', css_class='form-group col-md-4 mb-0'),
            ),
            self.status_row(),
        )

    def save(self, commit=True):
        user = super().save(commit)
        if commit and 'email' in self.changed_data:
            drop_old_addresses(user)
        return user


class UserUpdateLimitedForm(ModelForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)

    class Meta:
        model = get_user_model()
        fields = ['profile_image', 'first_name', 'last_name', 'phone_number']


class GroupForm(ModelForm):
    class Meta:
        model = Group
        fields = "__all__"
