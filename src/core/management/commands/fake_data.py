import random
import secrets
from datetime import timedelta

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django_tasks_db.models import DBTaskResult, get_date_max

from src.apps.api.models import ApiKey
from src.apps.audit.models import AuditEvent
from src.apps.notes.models import Note
from src.apps.whisper.models import EmailNotification

User = get_user_model()

# Everything fake carries one of these, so --delete finds it and leaves the rest alone.
DOMAIN = '@demo.example.com'
GROUP = 'Demo '
TASK = 'demo.'

FIRST = 'Ali Sara Omar Lina Adam Maya Noah Zara Leo Hana Yusuf Emma Bilal Nora Hugo Iman'.split()
LAST = 'Khan Reed Malik Stone Haddad Novak Silva Tanaka Weber Rossi Ahmed Clark'.split()
GROUPS = {'Editors': ('notes',), 'Support': ('notes', 'whisper'), 'Auditors': ('audit',)}
TITLES = ('Meeting', 'Call back', 'Plan for the week', 'Invoice question', 'Website texts', 'New printer', 'Ideas')
SUBJECTS = ('Your invoice', 'Welcome', 'Meeting tomorrow', 'New API key for your account', 'Monthly report')


class Command(BaseCommand):
    help = 'Fill a local site with fake records to look at. --delete removes them again.'

    def add_arguments(self, parser):
        parser.add_argument('--delete', action='store_true', help='Remove the fake records and add nothing')

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Only for your own computer. A server never gets fake records.')
        if options['delete']:
            self.delete()
            self.stdout.write('The fake records are deleted.')
            return
        if User.objects.filter(email__endswith=DOMAIN).exists():
            raise CommandError('The fake records are here already. Remove them first with --delete.')
        self.random = random.Random(1)
        self.now = timezone.now()
        users = self.users()
        self.groups(users)
        self.notes(users)
        self.emails(users)
        self.audit(users)
        self.keys(users)
        self.tasks()

    def ago(self, days):
        return self.now - timedelta(minutes=self.random.randrange(days * 24 * 60))

    def add(self, items, **dates):
        """Save items, then set the dates that Django fills in by itself."""
        model = type(items[0])
        items = model.objects.bulk_create(items)
        for name, days in dates.items():
            for item in items:
                setattr(item, name, self.ago(days))
        if dates:
            model.objects.bulk_update(items, list(dates))
        self.stdout.write(f'{len(items)} {model._meta.verbose_name_plural.lower()}')
        return items

    def users(self):
        users = []
        for number in range(60):
            first, last = self.random.choice(FIRST), self.random.choice(LAST)
            staff = number < 5
            joined = self.ago(60)
            users.append(User(
                username=f'demo{number}', email=f'{first}.{last}{number}{DOMAIN}'.lower(), first_name=first, last_name=last,
                password=make_password(None),  # nobody can log in as a fake person
                is_staff=staff, is_active=number % 9 != 8, user_type='administration' if staff else 'client',
                phone_number=f'+1202555{100 + number:04}', date_joined=joined,
                last_login=None if number % 4 == 3 else joined + (self.now - joined) * self.random.random()))
        users = self.add(users)
        self.add([EmailAddress(user=user, email=user.email, primary=True, verified=user.last_login is not None)
                  for user in users])
        return users

    def groups(self, users):
        for number, (name, apps) in enumerate(GROUPS.items()):
            group = Group(name=GROUP + name)
            Group.objects.bulk_create([group])  # no signals, so the audit log is not filled with this
            Group.permissions.through.objects.bulk_create([
                Group.permissions.through(group=group, permission=permission)
                for permission in Permission.objects.filter(content_type__app_label__in=apps)])
            User.groups.through.objects.bulk_create([
                User.groups.through(user=user, group=group) for user in users[number::4]])
        self.stdout.write(f'{len(GROUPS)} groups')

    def notes(self, users):
        self.add([Note(title=f'{self.random.choice(TITLES)} {number}', created_by=self.random.choice(users),
                       text='This is a fake note.\n\nIt has a second paragraph.' if number % 5 else '')
                  for number in range(45)], created_at=40)

    def emails(self, users):
        emails = []
        for number in range(70):
            status = 'failed' if number % 9 == 8 else 'retry' if number % 20 == 1 else 'sent'
            emails.append(EmailNotification(
                subject=self.random.choice(SUBJECTS), body='This is a fake email.', recipient=self.random.choice(users).email,
                status=status, failed_attempts={'failed': 3, 'retry': 1}.get(status, 0),
                error_message='' if status == 'sent' else 'ConnectionError: The mail server did not answer'))
        self.add(emails, created_at=30)

    def audit(self, users):
        Action = AuditEvent.Action
        events = []
        for number in range(120):
            actor, target = self.random.choice(users), self.random.choice(users)
            action = self.random.choice([Action.LOGIN] * 5 + [Action.LOGOUT] * 2 + [
                Action.LOGIN_FAILED, Action.PASSWORD, Action.CHANGED, Action.ACCESS])
            changes = {Action.CHANGED: {'kind': 'user', 'is_active': [True, False]},
                       Action.ACCESS: {'added': [GROUP + 'Editors']}}.get(action, {})
            failed = action == Action.LOGIN_FAILED
            events.append(AuditEvent(
                action=action, actor=None if failed else actor, actor_name='' if failed else actor.email,
                target='' if action in (Action.LOGIN, Action.LOGOUT) else target.email, changes=changes,
                ip=f'192.0.2.{self.random.randrange(1, 255)}'))
        self.add(events, created_at=30)

    def keys(self, users):
        # The digest belongs to no key, so none of these opens the API.
        self.add([ApiKey(user=user, name=name, prefix=secrets.token_hex(6), digest=secrets.token_hex(32),
                         expires_at=self.now + timedelta(days=days))
                  for user, name, days in zip(users, ('Accounting export', 'Website', 'Old import'), (60, 300, -5))],
                 created_at=20)

    def tasks(self):
        # Finished ones only: a waiting task would be picked up by a real worker.
        tasks = []
        for number in range(25):
            failed, start = number % 8 == 7, self.ago(14)
            tasks.append(DBTaskResult(
                status='FAILED' if failed else 'SUCCESSFUL', task_path=f'{TASK}tasks.{"import_file" if failed else "send_report"}',
                args_kwargs={'args': [number], 'kwargs': {}}, backend_name='default', run_after=get_date_max(),
                started_at=start, finished_at=start + timedelta(seconds=3), worker_ids=['demo'],
                exception_class_path='builtins.ValueError' if failed else '',
                traceback='ValueError: a fake error' if failed else ''))
        self.add(tasks, enqueued_at=14)

    def delete(self):
        users = User.objects.filter(email__endswith=DOMAIN)
        Note.objects.filter(created_by__in=users).delete()
        EmailNotification.objects.filter(recipient__endswith=DOMAIN).delete()
        DBTaskResult.objects.filter(task_path__startswith=TASK).delete()
        users.delete()
        Group.objects.filter(name__in=[GROUP + name for name in GROUPS]).delete()
        # Last, because the deletes above are recorded too.
        AuditEvent.objects.filter(
            Q(actor_name__endswith=DOMAIN) | Q(target__endswith=DOMAIN)
            | Q(target__in=[GROUP + name for name in GROUPS])).delete()
