from django import forms

from .models import Application


class ApplicationForm(forms.ModelForm):
    IMAGES = ('favicon', 'logo', 'logo_light', 'logo_dark')
    IMAGE_MAX_BYTES = 2 * 1024 * 1024

    class Meta:
        model = Application
        fields = ['name', 'short_name', 'tagline', 'description', 'logo', 'logo_light', 'logo_dark', 'favicon',
                  'contact_email1', 'contact_email2', 'contact_phone1', 'contact_phone2', 'address', 'terms_url']
        labels = {
            'logo_light': 'Logo for the light theme', 'logo_dark': 'Logo for the dark theme',
            'contact_email1': 'Support email', 'contact_email2': 'Second email',
            'contact_phone1': 'Phone', 'contact_phone2': 'Second phone', 'terms_url': 'Terms page',
        }
        help_texts = {
            'name': 'Shown in the menu, on the login page and in emails.', 'short_name': '', 'tagline': '',
            'description': '', 'address': '', 'terms_url': '',
            'logo': 'PNG, JPEG or WebP, up to 2 MB. It replaces the name in the menu.',
            'logo_light': 'If the logo is hard to see on a light background.',
            'logo_dark': 'If the logo is hard to see on a dark background.',
            'favicon': 'The small picture in the browser tab.',
            'contact_email1': 'Shown at the bottom of emails.', 'contact_email2': '',
            'contact_phone1': 'With the country code, for example +1 202 555 0123', 'contact_phone2': '',
        }
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def clean(self):
        for name in self.IMAGES:
            image = self.cleaned_data.get(name)
            if image and name in self.changed_data and image.size > self.IMAGE_MAX_BYTES:
                self.add_error(name, 'The picture is larger than 2 MB.')
        return super().clean()
