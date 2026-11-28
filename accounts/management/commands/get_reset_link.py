from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes


class Command(BaseCommand):
    help = 'Generates a clean, unbroken password reset link for a given username'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str)

    def handle(self, *args, **options):
        username = options['username']
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f"No user found with username '{username}'"))
            return

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        link = f"http://127.0.0.1:8000/accounts/reset/{uid}/{token}/"
        self.stdout.write(self.style.SUCCESS("Reset link (copy this entire line):"))
        self.stdout.write(link)