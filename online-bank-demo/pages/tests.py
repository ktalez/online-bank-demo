from decimal import Decimal

from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from .models import AuditEvent, Customer, Transaction


class BankingSecurityDemoTests(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = Customer.objects.create(
            username="alice",
            password="alice-demo-123",
            full_name="Alice Example",
            balance=Decimal("1000.00"),
        )
        self.bob = Customer.objects.create(
            username="bob",
            password="bob-demo-456",
            full_name="Bob Example",
            balance=Decimal("800.00"),
        )
        self.alice_transaction = Transaction.objects.create(
            customer=self.alice, memo="Coffee shop", amount=Decimal("-4.50")
        )
        self.bob_transaction = Transaction.objects.create(
            customer=self.bob, memo="Private book purchase", amount=Decimal("-22.00")
        )

    def login_as_alice(self):
        session = self.client.session
        session["customer_id"] = self.alice.pk
        session.save()

    def test_homepage_uses_online_bank_branding_without_local_url(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Welcome to the Online Bank")
        self.assertContains(response, "Online Bank")
        self.assertNotContains(response, "Local URL")
        self.assertNotContains(response, "Northstar")

    def test_account_owner_check_blocks_other_customer(self):
        self.login_as_alice()
        self.assertContains(self.client.get(reverse("vulnerable_account", args=[self.bob.pk])), "Bob Example")
        response = self.client.get(reverse("fixed_account", args=[self.bob.pk]))
        self.assertEqual(response.status_code, 403)

    def test_fixed_password_storage_requires_a_hash(self):
        self.login_as_alice()
        self.assertContains(
            self.client.get(reverse("vulnerable_password_storage")),
            "alice-demo-123",
        )
        self.alice.password = make_password("alice-demo-123")
        self.alice.save(update_fields=["password"])
        self.assertTrue(check_password("alice-demo-123", self.alice.password))
        response = self.client.get(reverse("fixed_password_storage"))
        self.assertContains(response, "Hashed with Django")
        self.assertNotContains(response, "alice-demo-123")

    def test_fixed_search_does_not_return_other_customers_transactions(self):
        self.login_as_alice()
        payload = "' OR 1=1 -- "
        vulnerable = self.client.get(reverse("vulnerable_search"), {"q": payload})
        fixed = self.client.get(reverse("fixed_search"), {"q": payload})
        self.assertContains(vulnerable, "Private book purchase")
        self.assertNotContains(fixed, "Private book purchase")

    def test_fixed_login_limits_repeated_failed_attempts(self):
        payload = {"username": "alice", "password": "wrong"}
        for _ in range(5):
            response = self.client.post(reverse("fixed_login"), payload)
            self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse("fixed_login"), payload)
        self.assertEqual(response.status_code, 429)

    def test_fixed_login_accepts_a_hashed_demo_password(self):
        self.alice.password = make_password("alice-demo-123")
        self.alice.save(update_fields=["password"])
        response = self.client.post(
            reverse("fixed_login"),
            {"username": "alice", "password": "alice-demo-123"},
        )
        self.assertRedirects(response, reverse("home"))

    def test_vulnerable_login_does_not_limit_failed_attempts(self):
        payload = {"username": "alice", "password": "wrong"}
        responses = [self.client.post(reverse("vulnerable_login"), payload) for _ in range(7)]
        self.assertTrue(all(response.status_code == 200 for response in responses))

    def test_fixed_transfer_records_rejected_attempt(self):
        self.login_as_alice()
        payload = {"amount": "5000"}
        self.client.post(reverse("vulnerable_transfer"), payload)
        self.assertFalse(AuditEvent.objects.exists())
        self.client.post(reverse("fixed_transfer"), payload)
        self.assertEqual(AuditEvent.objects.filter(event="transfer_rejected").count(), 1)
