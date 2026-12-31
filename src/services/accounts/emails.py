from allauth.account.models import EmailAddress


def drop_old_addresses(user):
    """
    Call after staff changed user.email. allauth keeps its own record of each address, and an old one could
    still log in and reset the password. The new address is checked at the next login.
    """
    EmailAddress.objects.filter(user=user).exclude(email=user.email).delete()
