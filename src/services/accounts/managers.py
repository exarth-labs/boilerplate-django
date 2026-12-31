from django.contrib.auth.models import UserManager as DjangoUserManager


class UserManager(DjangoUserManager):

    def create_superuser(self, *args, **kwargs):
        """
        The email counts as checked: whoever runs createsuperuser already controls the server,
        and the first login must work before email sending does.
        """
        user = super().create_superuser(*args, **kwargs)
        from allauth.account.models import EmailAddress
        EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)
        return user
