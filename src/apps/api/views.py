from allauth.account.decorators import reauthentication_required
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import DeleteView, View

from src.apps.audit.main import record
from src.apps.audit.models import AuditEvent
from src.apps.whisper.main import send_email

from .forms import ApiKeyForm
from .models import ApiKey

MAX_KEYS = 10


class OwnKeysMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """People see and delete only their own keys, superusers too. They find the others in /admin/."""
    permission_required = 'api.add_apikey'

    def get_queryset(self):
        return ApiKey.objects.filter(user=self.request.user)


@method_decorator(never_cache, name='dispatch')
class ApiKeyListView(OwnKeysMixin, View):

    def page(self, form, new_key=None):
        return render(self.request, 'api/apikey_list.html', {
            'form': form, 'new_key': new_key, 'keys': self.get_queryset()})

    def get(self, request):
        return self.page(ApiKeyForm())

    @method_decorator(reauthentication_required)
    def post(self, request):
        form = ApiKeyForm(request.POST)
        if form.is_valid() and self.get_queryset().count() >= MAX_KEYS:
            form.add_error(None, f'You have {MAX_KEYS} keys. Delete one you do not use first.')
        if not form.is_valid():
            return self.page(form)
        key, text = ApiKey.make(request.user, form.cleaned_data['name'], form.cleaned_data['days'])
        record(AuditEvent.Action.CREATED, request.user, kind='API key', name=key.name)
        send_email(
            'New API key for your account',
            f'The API key "{key.name}" was made for your account. If this was not you, delete it and change your password.',
            [request.user.email], link=reverse('api:key_list'), link_text='See your API keys', obj=key)
        return self.page(ApiKeyForm(), new_key=text)


class ApiKeyDeleteView(OwnKeysMixin, DeleteView):
    model = ApiKey
    success_url = reverse_lazy('api:key_list')

    def form_valid(self, form):
        name = self.object.name
        self.object.delete()
        record(AuditEvent.Action.DELETED, self.request.user, kind='API key', name=name)
        messages.success(self.request, 'The key is deleted. It stopped working.')
        return redirect(self.success_url)
