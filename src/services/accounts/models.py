from django.db import models
from django.contrib.auth.models import AbstractUser
from django_resized import ResizedImageField
from phonenumber_field.modelfields import PhoneNumberField

from .managers import UserManager


class UserType(models.TextChoices):
    administration = 'administration', 'Administration'
    client = 'client', 'Client'


class User(AbstractUser):
    email = models.EmailField(unique=True, max_length=200)
    profile_image = ResizedImageField(
        upload_to='accounts/images/profiles/', null=True, blank=True, size=[250, 250], quality=75, force_format='PNG',
        help_text='JPEG, PNG or WebP, up to 5 MB. It is cut to a square.', crop=['middle', 'center']
    )
    phone_number = PhoneNumberField(blank=True, help_text='With the country code, for example +1 202 555 0123')
    user_type = models.CharField(max_length=50, choices=UserType.choices, default=UserType.client)
    description = models.TextField(null=True, blank=True)

    objects = UserManager()

    REQUIRED_FIELDS = ["username"]
    USERNAME_FIELD = "email"

    class Meta:
        ordering = ['-id']
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.get_full_name() or self.username or self.email

    @property
    def role(self):
        return 'Superuser' if self.is_superuser else 'Staff' if self.is_staff else 'Member'

    @property
    def initials(self):
        names = [name for name in (self.first_name, self.last_name) if name] or [self.username or self.email]
        return ''.join(name[0] for name in names).upper()

    def delete(self, *args, **kwargs):
        if self.profile_image:
            self.profile_image.delete(save=False)
        super().delete(*args, **kwargs)

    def clean(self):
        super().clean()
        self.email = self.email.lower()  # before the uniqueness check, so A@x.com and a@x.com are one account

    def save(self, *args, **kwargs):
        self.email = self.email.lower()
        if (self.is_staff or self.is_superuser) and self.user_type == UserType.client:
            self.user_type = UserType.administration

        super().save(*args, **kwargs)
