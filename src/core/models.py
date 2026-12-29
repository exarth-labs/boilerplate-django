import re

from django.core.exceptions import ValidationError
from django.db import models
from phonenumber_field.modelfields import PhoneNumberField


def phone_number_null_or_validator(value):
    if value is None or value == '':
        return
    pattern = r'^\(\d{3}\) \d{3}-\d{4}$'
    if not re.match(pattern, value):
        raise ValidationError('Phone number must be in the format (xxx) xxx-xxxx')


class Application(models.Model):
    name = models.CharField(max_length=100, help_text='Application name', default='Django Boilerplate')
    short_name = models.CharField(max_length=10, help_text='Your application short name', default='DB')
    tagline = models.CharField(
        max_length=100, help_text='Your application business line', blank=True
    )
    description = models.TextField(
        blank=True, help_text='Application description'
    )

    favicon = models.ImageField(
        upload_to='core/application/images', null=True, blank=True, help_text='Application favicon'
    )
    logo = models.ImageField(
        upload_to='core/application/images', null=True, blank=True,
        help_text='Application real colors logo'
    )
    logo_dark = models.ImageField(
        upload_to='core/application/images', null=True, blank=True, help_text='For dark theme only'
    )
    logo_light = models.ImageField(
        upload_to='core/application/images', null=True, blank=True, help_text='For light theme only'
    )

    contact_email1 = models.EmailField(
        max_length=100, blank=True, help_text='Application contact email 1'
    )
    contact_email2 = models.EmailField(
        max_length=100, blank=True, help_text='Application contact email 2'
    )
    contact_phone1 = PhoneNumberField(
        help_text='Application contact phone 1', blank=True
    )
    contact_phone2 = PhoneNumberField(
        help_text='Application contact phone 2', blank=True
    )

    address = models.CharField(
        max_length=255, help_text='office address', blank=True
    )
    latitude = models.DecimalField(max_digits=10, decimal_places=6, help_text='latitude', null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=6, help_text='longitude', null=True, blank=True)

    terms_url = models.URLField(
        max_length=255, blank=True, help_text='Terms and Conditions page link'
    )

    version = models.CharField(max_length=10, help_text='Current version', default='1.0.0')
    is_active = models.BooleanField(default=True)
    created_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Application"
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self,  *args, **kwargs):
        if Application.objects.exists() and not self.pk:
            raise ValidationError("Only one record allowed.")
        super(Application, self).save(*args, **kwargs)
