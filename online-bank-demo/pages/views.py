from decimal import Decimal, InvalidOperation
import logging

from django.core.cache import cache
from django.db import connection
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.crypto import salted_hmac
from django.views.decorators.http import require_http_methods
from django.contrib.auth.hashers import check_password, identify_hasher

from .models import AuditEvent, Customer, Transaction


logger = logging.getLogger("pages.security")
MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 60

# Returns the customer id stored in the current session
def current_customer(request):
    customer_id = request.session.get("customer_id")
    if not customer_id:
        return None
    return Customer.objects.filter(pk=customer_id).first()

# Rendering the home page with the current customer and customers list
def home(request):
    return render(
        request,
        "pages/home.html",
        {"customer": current_customer(request), "customers": Customer.objects.all()},
    )

# Vulnerable login authenticates with plaintext passwords and doesn't limit failed login attempts
@require_http_methods(["GET", "POST"])
def vulnerable_login(request):
    error = ""
    failed_attempts_vulnerable = request.session.get("failed_login_attempts", 0)
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        customer = Customer.objects.filter(username=username, password=password).first()
        if customer:
            request.session.pop("failed_login_attempts", None)
            request.session["customer_id"] = customer.pk
            return redirect("home")
        error = "Username or password is incorrect."
        failed_attempts_vulnerable += 1
        request.session["failed_login_attempts"] = failed_attempts_vulnerable
        # FIX: look up by username, then check_password(password, customer.password).
    return render(
        request,
        "pages/login.html",
        {"error": error, "fixed": False, "failed_attempts_vulnerable": failed_attempts_vulnerable},
    )

# Fixed login authenticates with hashed passwords and limits failed login attempts
@require_http_methods(["GET", "POST"])
def fixed_login(request):
    error = ""
    failed_attempts_fixed = 0
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        attempt_key = salted_hmac("login-attempt", request.META.get("REMOTE_ADDR", "")).hexdigest()
        failed_attempts_fixed = cache.get(attempt_key, 0)
        if failed_attempts_fixed >= MAX_LOGIN_ATTEMPTS:
            return render(
                request,
                "pages/login.html",
                {
                    "error": "Too many login attempts. Wait one minute and try again.",
                    "fixed": True,
                    "failed_attempts_fixed": failed_attempts_fixed,
                },
                status=429,
            )

        customer = Customer.objects.filter(username=username).first()
        if customer and check_password(password, customer.password):
            cache.delete(attempt_key)
            request.session["customer_id"] = customer.pk
            return redirect("home")

        failed_attempts_fixed += 1
        cache.set(attempt_key, failed_attempts_fixed, LOGIN_WINDOW_SECONDS)
        error = "Username or password is incorrect."
        # FIX: enforce MAX_LOGIN_ATTEMPTS with the shared cache; see fixed_login().
        # FIX: hash passwords with make_password() when creating or changing customer credentials.
    return render(
        request,
        "pages/login.html",
        {"error": error, "fixed": True, "failed_attempts_fixed": failed_attempts_fixed},
    )

# Logs out the user by clearing the session and returning to the home page
def logout(request):
    request.session.flush()
    return redirect("home")

# Vulenable account renders any requested account without checking if it belongs to the current user
def vulnerable_account(request, customer_id):
    customer = current_customer(request)
    if not customer:
        return redirect("vulnerable_login")
    account = get_object_or_404(Customer, pk=customer_id)
    # FIX:
    # if account.pk != current_customer(request).pk:
    #     return HttpResponseForbidden("You can only view your own account.")
    return render(
        request,
        "pages/account.html",
        {"account": account, "customer": customer, "fixed": False},
    )

# Fixed account shows only the account of the current user
def fixed_account(request, customer_id):
    customer = current_customer(request)
    if not customer:
        return redirect("fixed_login")
    if customer.pk != customer_id:
        return render(
            request,
            "pages/access_denied.html",
            status=403,
        )
    account = get_object_or_404(Customer, pk=customer_id)
    return render(
        request,
        "pages/account.html",
        {"account": account, "customer": customer, "fixed": True},
    )

# Shows the transactions of the current user
def transactions(request):
    customer = current_customer(request)
    if not customer:
        return redirect("vulnerable_login")
    return render(
        request,
        "pages/transactions.html",
        {"transactions": Transaction.objects.filter(customer=customer), "fixed": False},
    )

# Vulnerable search allows SQL injection by directly including user input in the SQL query
def vulnerable_search(request):
    customer = current_customer(request)
    if not customer:
        return redirect("vulnerable_login")
    query = request.GET.get("q", "")
    with connection.cursor() as cursor:
        # Intentionally unsafe: user input is joined directly into SQL.
        cursor.execute(
            "SELECT id, customer_id, memo, amount FROM pages_transaction "
            f"WHERE customer_id = {customer.pk} AND memo LIKE '%{query}%' "
            "ORDER BY id DESC"
        )
        rows = cursor.fetchall()
    results = [{"id": row[0], "customer_id": row[1], "memo": row[2], "amount": row[3]} for row in rows]
    # FIX: Transaction.objects.filter(customer=customer, memo__icontains=query)
    return render(request, "pages/search.html", {"query": query, "results": results, "fixed": False})

# Fixed search uses Django's ORM to safely filter transactions
def fixed_search(request):
    customer = current_customer(request)
    if not customer:
        return redirect("fixed_login")
    query = request.GET.get("q", "")
    results = Transaction.objects.filter(customer=customer, memo__icontains=query)
    return render(request, "pages/search.html", {"query": query, "results": results, "fixed": True})

# Processes the transfers and also audits it in the fixed version
def transfer(request, fixed):
    customer = current_customer(request)
    if not customer:
        return redirect("fixed_login" if fixed else "vulnerable_login")
    error = ""
    if request.method == "POST":
        try:
            amount = Decimal(request.POST.get("amount", ""))
        except InvalidOperation:
            amount = Decimal("0")
        if not amount.is_finite():
            amount = Decimal("0")
        if amount <= 0 or amount > customer.balance:
            error = "Enter a positive amount no greater than your available balance."
            if fixed:
                AuditEvent.objects.create(
                    customer=customer,
                    event="transfer_rejected",
                    details=f"Rejected transfer amount: {request.POST.get('amount', '')[:40]}",
                )
                logger.warning("Transfer rejected for customer_id=%s", customer.pk)
            # FIX: write an AuditEvent and logger.warning() for rejected transfers.
        else:
            customer.balance -= amount
            customer.save(update_fields=["balance"])
            Transaction.objects.create(customer=customer, memo="Demo transfer", amount=-amount)
            if fixed:
                AuditEvent.objects.create(customer=customer, event="transfer_completed", details="Demo transfer")
            return redirect("audit_log" if fixed else "transactions")
    return render(
        request,
        "pages/transfer.html",
        {"customer": customer, "error": error, "fixed": fixed},
    )

# Handles vulnerable transfer requests
@require_http_methods(["GET", "POST"])
def vulnerable_transfer(request):
    return transfer(request, fixed=False)

# Handles fixed transfer requests
@require_http_methods(["GET", "POST"])
def fixed_transfer(request):
    return transfer(request, fixed=True)

# Shaws all customers and passwords in the vulnerable version
def vulnerable_password_storage(request):
    if not current_customer(request):
        return redirect("vulnerable_login")
    return render(
        request,
        "pages/password_storage.html",
        {"customers": Customer.objects.all(), "fixed": False},
    )

# Shoes all customers and password status in the fixed version
def fixed_password_storage(request):
    if not current_customer(request):
        return redirect("fixed_login")
    customers = Customer.objects.all()
    password_status = []
    for customer in customers:
        try:
            identify_hasher(customer.password)
            status = "Hashed with Django's password hasher"
        except ValueError:
            status = "Plaintext (run seed_demo --fixed to demonstrate the fix)"
        password_status.append({"username": customer.username, "status": status})
    return render(
        request,
        "pages/password_storage.html",
        {"password_status": password_status, "fixed": True},
    )

# Shows stored audit events for the current customer
def audit_log(request):
    customer = current_customer(request)
    if not customer:
        return redirect("vulnerable_login")
    return render(
        request,
        "pages/audit.html",
        {"events": AuditEvent.objects.filter(customer=customer), "fixed": False},
    )
