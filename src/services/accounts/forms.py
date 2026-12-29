from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, Permission
from django.forms import ModelForm
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column

from .emails import drop_old_addresses
from .permissions import offered_permissions


class PowerFieldsMixin:
    """
    Only a superuser can make someone staff or superuser. Nobody can switch off
    their own account or power, so a site always keeps one working superuser.
    """
    power_fields = ('is_staff', 'is_superuser')

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        closed = () if actor.is_superuser else self.power_fields
        if self.instance == actor:
            closed = (*self.power_fields, 'is_active')
        for name in closed:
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


class ProfileForm(ModelForm):
    """What people may change about themselves. The email has its own page, because a new one must be checked."""
    PHOTO_FORMATS = ('JPEG', 'PNG', 'WEBP')
    PHOTO_MAX_BYTES = 5 * 1024 * 1024

    class Meta:
        model = get_user_model()
        fields = ['first_name', 'last_name', 'phone_number', 'profile_image']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.old_photo = self.instance.profile_image.name

    def clean_profile_image(self):
        photo = self.cleaned_data['profile_image']
        if photo and 'profile_image' in self.changed_data:
            if photo.size > self.PHOTO_MAX_BYTES:
                raise forms.ValidationError('The photo is larger than 5 MB.')
            # The format Pillow found in the file, not what its name says.
            if photo.image.format not in self.PHOTO_FORMATS:
                raise forms.ValidationError('Use a JPEG, PNG or WebP photo.')
        return photo

    def save(self, commit=True):
        user = super().save(commit)
        if commit and self.old_photo and self.old_photo != user.profile_image.name:
            user.profile_image.storage.delete(self.old_photo)
        return user


class PermissionTableMixin:
    """Shows a permissions field as a table: one row for each model, one checkbox for each action."""
    permission_field = ''
    actions = ('view', 'add', 'change', 'delete')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.permission_field].queryset = offered_permissions()

    def clean(self):
        data = super().clean()
        if self.instance.pk and self.permission_field in data:
            # Keep what this page does not show, for example a permission given in /admin/.
            held = getattr(self.instance, self.permission_field).all()
            hidden = held.exclude(pk__in=offered_permissions().values('pk'))
            data[self.permission_field] = Permission.objects.filter(
                pk__in=[*(p.pk for p in data[self.permission_field]), *(p.pk for p in hidden)])
        return data

    def inherited_permissions(self):
        """Ids of permissions that already come from somewhere else."""
        return set()

    def permission_rows(self):
        checked = {str(getattr(value, 'pk', value)) for value in self[self.permission_field].value() or []}
        inherited = self.inherited_permissions()
        rows = {}
        for permission in self.fields[self.permission_field].queryset:
            permission.checked = str(permission.pk) in checked
            permission.inherited = permission.pk in inherited
            row = rows.setdefault(permission.content_type_id, {
                'app': permission.content_type.app_label,
                'model': permission.content_type.name,
                'actions': dict.fromkeys(self.actions),
                'other': [],
            })
            action = permission.codename.split('_')[0]
            if permission.codename == f'{action}_{permission.content_type.model}' and action in self.actions:
                row['actions'][action] = permission
            else:
                row['other'].append(permission)
        return list(rows.values())


class GroupForm(PermissionTableMixin, ModelForm):
    permission_field = 'permissions'

    class Meta:
        model = Group
        fields = ('name', 'permissions')


class UserAccessForm(PermissionTableMixin, ModelForm):
    permission_field = 'user_permissions'

    class Meta:
        model = get_user_model()
        fields = ('groups', 'user_permissions')
        widgets = {'groups': forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'})}
        labels = {'user_permissions': 'Extra permissions'}
        help_texts = {'groups': ''}

    def inherited_permissions(self):
        return set(Permission.objects.filter(group__user=self.instance).values_list('pk', flat=True))
