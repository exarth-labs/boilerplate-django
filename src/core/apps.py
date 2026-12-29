from django.apps import AppConfig
from django.core.management import call_command
from django.db.models.signals import post_migrate


def make_cache_table(using, **kwargs):
    call_command('createcachetable', database=using, verbosity=0)  # does nothing if there is no database cache


class CoreConfig(AppConfig):
    name = 'src.core'
    verbose_name = 'Core'
    verbose_name_plural = 'Core'
    default_auto_field = 'django.db.models.BigAutoField'

    def ready(self):
        post_migrate.connect(make_cache_table, sender=self)

