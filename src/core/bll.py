from .models import Application


def get_or_create_application():
    return Application.objects.first() or Application.objects.create()
