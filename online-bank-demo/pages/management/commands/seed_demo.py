from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand

from pages.models import AuditEvent, Customer, Transaction


class Command(BaseCommand):
    help = "Reset the database with fake training accounts and transactions."

    def add_arguments(self, parser):
        parser.add_argument(
            "--fixed",
            action="store_true",
            help="Store demo passwords as Django password hashes instead of plaintext.",
        )

    def handle(self, *args, **options):
        AuditEvent.objects.all().delete()
        Transaction.objects.all().delete()
        Customer.objects.all().delete()

        # FIX: use make_password for stored passwords; the default keeps the vulnerable demo reproducible.
        password = make_password if options["fixed"] else lambda value: value
        alice = Customer.objects.create(
            id=1,
            username="alice",
            password=password("alice-demo-123"),
            full_name="Alice",
            balance="1250.00",
        )
        bob = Customer.objects.create(
            id=2,
            username="bob",
            password=password("bob-demo-456"),
            full_name="Bob",
            balance="830.00",
        )
        Transaction.objects.create(customer=alice, memo="Coffee shop", amount="-4.50")
        Transaction.objects.create(customer=alice, memo="Monthly salary", amount="1500.00")
        Transaction.objects.create(customer=bob, memo="Book store", amount="-22.00")

        mode = "hashed-password" if options["fixed"] else "plaintext-password"
        self.stdout.write(self.style.SUCCESS(f"Created Alice and Bob accounts ({mode} mode)."))
        self.stdout.write("Demo credentials: alice / alice-demo-123 and bob / bob-demo-456")
