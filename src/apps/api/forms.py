from django import forms


class ApiKeyForm(forms.Form):
    name = forms.CharField(max_length=60, label='Name', help_text='What will use it, for example "Accounting export"')
    days = forms.TypedChoiceField(
        coerce=int, label='Stops working after', initial=90, choices=[(30, '30 days'), (90, '90 days'), (365, '1 year')])
