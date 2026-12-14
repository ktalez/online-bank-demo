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

