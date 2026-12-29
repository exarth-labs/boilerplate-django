from django.urls import path
from .views import (
    CrossAuthView, GroupCreateView, GroupDeleteView, GroupListView, GroupUpdateView, ProfileView, UserAccessView,
    UserCreateView, UserDeleteView, UserDetailView, UserListView, UserPasswordResetView, UserUpdateView,
)

app_name = 'accounts'

urlpatterns = [
    path('cross-auth/', CrossAuthView.as_view(), name='cross-auth'),
    path('profile/', ProfileView.as_view(), name='profile'),
]

urlpatterns += [
    path('user/', UserListView.as_view(), name='user_list'),
    path('user/create/', UserCreateView.as_view(), name='user_create'),
    path('user/<int:pk>/', UserDetailView.as_view(), name='user_detail'),
    path('user/<int:pk>/delete/', UserDeleteView.as_view(), name='user_delete'),
    path('user/<int:pk>/update/', UserUpdateView.as_view(), name='user_update'),
    path('user/<int:pk>/password/reset/', UserPasswordResetView.as_view(), name='user-password-reset-view'),
]

urlpatterns += [
    path('user/<int:pk>/access/', UserAccessView.as_view(), name='user_access'),
    path('group/', GroupListView.as_view(), name='group_list'),
    path('group/create/', GroupCreateView.as_view(), name='group_create'),
    path('group/<int:pk>/update/', GroupUpdateView.as_view(), name='group_update'),
    path('group/<int:pk>/delete/', GroupDeleteView.as_view(), name='group_delete'),
]
