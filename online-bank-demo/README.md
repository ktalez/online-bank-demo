# The Online Bank

A simple local Django demo application demonstrating the OWASP Top Ten (2021) security flaws and fixes for those. The following flaws are covered:

1. A01 Broken Access Control
2. A02 Cryptographic Failures
3. A03 Injection
4. A07 Identification and Authentication Failures
5. A09 Security Logging and Monitoring Failures

The fixes are commented out in the code. In addition to that there are fixed versions of corresponding functions in views.py and tests.py to demonstrate the actual fixes in use. In the UI there are by purpose "Before" and "After" links so that the fixed behavior can be tested in practice. To try the fixed version, the application should be installed with ```python manage.py seed_demo --fixed```instead in order to use the hashed passwords (FLAW 2: Cryptographic Failures (A02)).

> **Disclaimer.** This application contains multiple security flaws for demonstrating purposes. Don't use the code for any production purposes.


## Requirements

- Python 3.10 or later
- Pip


## Installation

1. Clone the project

***Windows/macOS/Linux***

```git clone https://github.com/ktalez/online-bank-demo.git```

2. Create the virtual environment

***Windows/macOS/Linux***

```python3 -m venv venv```

3. Activate the virtual environment
***Windows***

```.venv\Scripts\activate.bat```

***macOS/Linux***

```source venv/bin/activate```

4. Install the dependencies and prepare the local database
***Windows/macOS/Linux***

```
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

5. Open <http://127.0.0.1:8000/> in your browser. Demo credentials are `alice / alice-demo-123` and `bob / bob-demo-456`.

## Demonstrations

| OWASP 2021 category | Before | After | Demonstration |
|---|---|---|---|
| A01 Broken Access Control | `/account/2/` | `/fixed/account/2/` | Sign in as Alice and open Bob’s account. Before returns it; after returns HTTP 403. |
| A02 Cryptographic Failures | `/lab/password-storage/` | `/fixed/password-storage/` | The before page displays plaintext passwords stored in the database. Restart the application in fixed mode to show hashed storage: `python manage.py seed_demo --fixed`. |
| A03 Injection | `/search/?q=...` | `/fixed/search/?q=...` | Sign in as Alice and search for a memo. The vulnerable version inserts the search field input directly into SQL query. The fixed version uses the Django ORM and limits query to current user. |
| A07 Identification and Authentication Failures | `/login/` | `/fixed/login/` | The vulnerable route has no failed-login limit. The fixed route rejects the sixth failed attempt within a 60-second window. For fixed login restart the application with  `python manage.py seed_demo --fixed`. |
| A09 Security Logging and Monitoring Failures | `/transfer/` | `/fixed/transfer/` | Submit an amount larger than the balance, then compare `/lab/audit/`. The before route leaves no event; the fixed route records the rejection. |

Starting the application with `seed_demo --fixed` resets all local demo records and stores passwords using Django’s password hasher.  Starting the application with `python manage.py seed_demo` resets the values to the original state for vulnerability demonstration purposes.


## Screenshots

The `screenshots/` directory contains screenshots demonstrating the effects of the each flaw before and after the fix.

| Flaw | Before | After |
|---|---|---|
| A01 | `screenshots/flaw-1-before.png` | `screenshots/flaw-1-after.png` |
| A02 | `screenshots/flaw-2-before.png` | `screenshots/flaw-2-after.png` |
| A03 | `screenshots/flaw-3-before.png` | `screenshots/flaw-3-after.png` |
| A07 | `screenshots/flaw-4-before.png` | `screenshots/flaw-4-after.png` |
| A09 | `screenshots/flaw-5-before.png` | `screenshots/flaw-5-after.png` |


## Detailed description of the flaws


### FLAW 1: Broken Access Control (A01)

**Source:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L91`

**Fix:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L101`

**Description of the flaw.** Currently the account view (/account/{customer_id}/) only checks that the user is logged and it is assumed that the user views only ones own account by clicking a user specific link, but there is no check that the requested account belongs to the user. A logged-in attacker can change the ID in the URL, for example from 1 to 2, and read another customer's account. In pratice this can be demonstrated for example by logging in as Alice (user: 1) and requesting the account of Bob (/account/2/). This is known as an insecure direct object reference (IDOR). Sequential IDs make guessing easy, but hiding or randomising them would not replace an authorisation check.

**How to fix it.** The requested account view must match with the requested id with the user stored in the session. This is set earlier in ```request.session["customer_id"] = customer.pk```and properly checked later with ```customer = current_customer(request)```and ```if customer.pk != customer_id:```.

The commented fix inside the vulnerable check is:

```python
# FIX:
# if account.pk != current_customer(request).pk:
#     return HttpResponseForbidden("You can only view your own account.")
```

The `fixed_account` function does the same check before the lookup and returns HTTP 403 with `access_denied.html` if requested other users' account view:

```python
# customer = current_customer(request)
# if not customer:
#     return redirect("fixed_login")
# if customer.pk != customer_id:
#     return render(request, "pages/access_denied.html", status=403)
# account = get_object_or_404(Customer, pk=customer_id)
```

After the fix it can be tested again logging in as Alice and requesting Bob's account, which now correctly returns 403 Access denied.

### FLAW 2: Cryptographic Failures (A02)

**Source:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/management/commands/seed_demo.py#L23`

**Fix (login check):** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L74`

**Description of the flaw.** By default, the seed command stores passwords in plain text exactly as written. Anyone who gets access to the database, a backup or a copy of the Customer table can easily see every password. Restricting access to the database helps, but it is not considered as adequate safety measure to store the credidebtionas in plain text.

**How to fix it.** Storing the password using Django's `make_password` uses PBKDF2 with SHA-256 by default and adds a random salt, so the passwords are stored securely salted and random salt ensures those are unique.

When installing the application with ```python manage.py seed_demo --fixed``` it uses the `make_password` in storing tha password salted.

```python
# from django.contrib.auth.hashers import make_password, check_password
# ...
# FIX: use make_password for stored passwords; the default keeps the vulnerable demo reproducible.
# password = make_password if options["fixed"] else lambda value: value
# ...
# password=password("alice-demo-123"),
```

Hashing password requires using Django's `check_password` respectively to compare if the password provided by a user in the login matches with one stored salted at the database for the corresponding username. This is fully done in views.py in fixed_login function.


```python
# from django.contrib.auth.hashers import check_password, identify_hasher
# ...
# FIX: look up by username, then check_password(password, customer.password).
# customer = Customer.objects.filter(username=username).first()
# if customer and check_password(password, customer.password):
#     request.session["customer_id"] = customer.pk
#     return redirect("home")
```

Both `make_password` and `check_password` are required to make the salted passwords work. Changing the seed code does not convert rows already stored, so the database must be re-seeded (`python manage.py seed_demo --fixed`). `identify_hasher` is used only on the fixed password-storage page to show whether a value is a Django hash. 

To demonstrate this flaw there is a special password storage view in the application; `/lab/password-storage/`. Screenshots `flaw-2-before` and `flaw-2-after` show the difference. This kind of view would not normally exist for a basic user.

### FLAW 3: Injection (A03)

**Source:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L133`

**Fix:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L149`

**Description of the flaw.** The search function inserts user input directly into an SQL statement. Unsanitized input can lead to unexpected errors or allow access to unauthorized information via maliocously formed queries, such as a condition that is always true. Depending on the query, an attacker could bypass the customer restriction and read other customers' data. For example a test query `' OR 1=1 --` lists all transaction data from all customers in the search view; `/search/?q=%27+OR+1%3D1+--`.

**How to fix it.** Using Django's ORM (Object-Relational Mapper), which passes values as query parameters, and limit the search to the logged-in customer.

```python
# query = request.GET.get("q", "")
# results = Account.objects.filter(
#     customer_id=request.session["customer_id"],
#     name__icontains=query,
# )
```

Both parameterization for stopping the input changing the query and limiting the results for the current is important.


### FLAW 4: Identification and Authentication Failures (A07)

**Source:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L35`

**Fix:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L65`

**Description of the flaw.** The vulnerable login accepts an unlimited number of attempts. An attacker can automate password guessing trying brute force tactic or commonly knownn leaked username and password lists available online. Password hashing does not prevent this, because the application itself performs the check for each guess.

**How to fix it.** Counting the login attempts on the server and limiting amount of failed logins attempts. If the limit is reached, returning HTTP 429.

`fixed_login` uses Django's cache. The key is not a raw `"login:ip:username"` string: it is an HMAC of address plus username, so the cache does not store those values in the clear. Constants at the top of `views.py` set the policy: `MAX_LOGIN_ATTEMPTS = 5` and `LOGIN_WINDOW_SECONDS = 60`.

```python
# FIX: enforce MAX_LOGIN_ATTEMPTS with the shared cache; see fixed_login().
# attempt_key = salted_hmac(
#     "login-attempt",
#     f"{request.META.get('REMOTE_ADDR', '')}:{username}",
# ).hexdigest()
# attempts = cache.get(attempt_key, 0)
# if attempts >= MAX_LOGIN_ATTEMPTS:
#     return render(
#         request,
#         "pages/login.html",
#         {"error": "Too many login attempts. Wait one minute and try again.", "fixed": True},
#         status=429,
#     )
```

Only if the counter is still below five the credidentials are checked with the matching user id and calling `check_password`. A successful login deletes the key. A failed login does `cache.set(attempt_key, attempts + 1, LOGIN_WINDOW_SECONDS)`, so the count expires after one minute. The 429 response is the same login template with an error message.


### FLAW 5: Security Logging and Monitoring Failures (A09)

**Source:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L165`

**Fix:** `https://github.com/ktalez/online-bank-demo/blob/main/online-bank-demo/pages/views.py#L168`

**Description of the flaw.** In the vulnerable path, a rejected transfer leaves no security record. Repeated attempts to overdraw an account or move money from someone else's account can stay unnoticed. The rejection itself may work correctly; the flaw is that nobody can see that it happened.

**How to fix it.** Recording an audit event and write a warning at the point of rejection.

```python
# logger = logging.getLogger("bank.security")
#
# AuditEvent.objects.create(
#     customer_id=request.session["customer_id"],
#     action="transfer_rejected",
#     detail=rejection_reason,
# )
# logger.warning("transfer_rejected customer=%s reason=%s",
#                request.session["customer_id"], rejection_reason)
```

The event should have an automatic timestamp, and the reason should be a fixed code such as `insufficient_funds` rather than free user text. For financial applications logging user events is often required by regulations too.
