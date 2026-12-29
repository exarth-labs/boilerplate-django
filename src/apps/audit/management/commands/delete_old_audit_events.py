from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from src.apps.audit.models import AuditEvent


class Command(BaseCommand):
    help = "Delete audit events older than a number of days."

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=365)

    def handle(self, *args, days, **options):
        if days < 1:
            raise CommandError("--days must be 1 or more.")
        count, _ = AuditEvent.objects.filter(created_at__lt=timezone.now() - timedelta(days=days)).delete()
        self.stdout.write(f"{count} events deleted.")
