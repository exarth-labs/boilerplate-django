from django.contrib import messages
from django.contrib.auth.forms import AdminPasswordChangeForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import View, DetailView, UpdateView, CreateView, DeleteView, ListView

from src.core.mixins import CoreListViewMixin, CustomPermissionMixin

from .filters import GroupFilter, UserFilter
from .forms import GroupForm, ProfileForm, UserAccessForm, UserCreateForm, UserUpdateForm
from .mixins import ManagedUserMixin, StaffMixin, SuperUserMixin
from .models import User


class CrossAuthView(LoginRequiredMixin, View):
    """Where people land after login."""

    def get(self, request):
        return redirect('dashboard:dashboard' if request.user.is_staff else 'accounts:profile')


class UserListView(StaffMixin, CustomPermissionMixin, ListView):
    model = User
    paginate_by = 50
    filter_class = UserFilter
    permission_prefix = 'accounts'
    permission_action = 'view'
    queryset = User.objects.all().order_by('-date_joined')

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filterset = self.filter_class(self.request.GET, queryset=queryset)
        return self.filterset.qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filterset.form
        return context


class UserDetailView(StaffMixin, CustomPermissionMixin, DetailView):
    model = User
    template_name = 'accounts/user_detail.html'
    permission_prefix = 'accounts'
    permission_action = 'view'


class UserCreateView(StaffMixin, CustomPermissionMixin, CreateView):
    model = User
    form_class = UserCreateForm
    permission_prefix = 'accounts'
    permission_action = 'add'

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), 'actor': self.request.user}

    def get_success_url(self):
        messages.success(self.request, "User created successfully.")
        return reverse_lazy('accounts:user_detail', kwargs={'pk': self.object.pk})


class UserUpdateView(StaffMixin, CustomPermissionMixin, ManagedUserMixin, UpdateView):
    model = User
    form_class = UserUpdateForm
    permission_prefix = 'accounts'
    permission_action = 'change'

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), 'actor': self.request.user}

    def get_success_url(self):
        messages.success(self.request, "User updated successfully.")
        return reverse_lazy('accounts:user_detail', kwargs={'pk': self.object.pk})


class ProfileView(LoginRequiredMixin, UpdateView):
    """Everyone's own profile."""
    form_class = ProfileForm
    template_name = 'accounts/profile.html'
    success_url = reverse_lazy('accounts:profile')

    def get_object(self, queryset=None):
        # A second copy, so a rejected form does not change the name shown in the menu.
        return User.objects.get(pk=self.request.user.pk)

    def form_valid(self, form):
        messages.success(self.request, "Your profile is saved.")
        return super().form_valid(form)


class UserDeleteView(StaffMixin, CustomPermissionMixin, ManagedUserMixin, SuccessMessageMixin, DeleteView):
    model = User
    permission_prefix = 'accounts'
    permission_action = 'delete'
    success_url = reverse_lazy('accounts:user_list')
    success_message = 'The user is deleted.'

    def get_object(self, queryset=None):
        user = super().get_object(queryset)
        if user == self.request.user:
            raise PermissionDenied
        return user


class UserPasswordResetView(StaffMixin, CustomPermissionMixin, ManagedUserMixin, View):
    model = User
    permission_prefix = 'accounts'
    permission_action = 'change'

    def get(self, request, pk):
        user = self.get_object()
        form = AdminPasswordChangeForm(user=user)
        return render(request, 'accounts/admin_password_reset.html', {'form': form, 'object': user})

    def post(self, request, pk):
        user = self.get_object()
        form = AdminPasswordChangeForm(data=request.POST, user=user)
        if form.is_valid():
            form.save(commit=True)
            messages.success(request, f"The password of {user} is changed.")
            return redirect('accounts:user_detail', pk=user.pk)
        return render(request, 'accounts/admin_password_reset.html', {'form': form, 'object': user})


class UserAccessView(SuperUserMixin, SuccessMessageMixin, UpdateView):
    """Groups and extra permissions of one user. A superuser can do everything, so has no such page."""
    queryset = User.objects.filter(is_superuser=False)
    form_class = UserAccessForm
    template_name = 'accounts/user_access.html'
    success_message = 'The access is saved.'

    def get_success_url(self):
        return reverse('accounts:user_detail', args=[self.object.pk])


class GroupListView(SuperUserMixin, CoreListViewMixin):
    model = Group
    permission_prefix = 'auth'
    filter_class = GroupFilter
    template_name = 'accounts/group_list.html'

    def get_qs(self):
        return Group.objects.order_by('name').annotate(
            user_count=Count('user', distinct=True), permission_count=Count('permissions', distinct=True))


class GroupCreateView(SuperUserMixin, SuccessMessageMixin, CreateView):
    model = Group
    form_class = GroupForm
    template_name = 'accounts/group_form.html'
    success_url = reverse_lazy('accounts:group_list')
    success_message = 'The group is added.'


class GroupUpdateView(SuperUserMixin, SuccessMessageMixin, UpdateView):
    model = Group
    form_class = GroupForm
    template_name = 'accounts/group_form.html'
    success_url = reverse_lazy('accounts:group_list')
    success_message = 'The group is saved.'


class GroupDeleteView(SuperUserMixin, SuccessMessageMixin, DeleteView):
    model = Group
    template_name = 'accounts/group_delete.html'
    success_url = reverse_lazy('accounts:group_list')
    success_message = 'The group is deleted.'
