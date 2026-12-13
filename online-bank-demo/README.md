# Online Bank

A local Django training app for five categories from the **OWASP Top 10 (2021)**:

1. A01 Broken Access Control
2. A02 Cryptographic Failures
3. A03 Injection
4. A07 Identification and Authentication Failures
5. A09 Security Logging and Monitoring Failures

Each category has an intentionally vulnerable “Before” route and a functioning “After” route. The vulnerable examples are in `pages/views.py`; the fixed counterparts are next to them. The unsafe code is labeled, and its correction is also called out in comments.

> **Local training only.** This project deliberately includes real vulnerabilities. It is not production software. It uses fake data, a development secret key, SQLite, and no TLS. Do not expose it to a network, deploy it, or enter real credentials or financial information.

## Requirements and installation

Python 3.10 or later and pip are required. The steps are the same on Windows, macOS, and Linux; use the platform-specific virtual-environment activation command.

```text
python -m venv .venv
```

Activate the environment:

- Windows Command Prompt: `.venv\Scripts\activate.bat`
- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Install dependencies and prepare a local database:

```text
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
```

Start the development server bound to the local machine only:

```text
python manage.py runserver 127.0.0.1:8000
```

Open <http://127.0.0.1:8000/>. Demo credentials are `alice / alice-demo-123` and `bob / bob-demo-456`.

## Demonstrations

| OWASP 2021 category | Before | After | Demonstration |
|---|---|---|---|
| A01 Broken Access Control | `/account/2/` | `/fixed/account/2/` | Sign in as Alice and open Bob’s account. Before returns it; after returns HTTP 403. |
| A02 Cryptographic Failures | `/lab/password-storage/` | `/fixed/password-storage/` | The before page displays plaintext passwords stored in the database. Reset fake data in fixed mode to show hashed storage: `python manage.py seed_demo --fixed`. |
| A03 Injection | `/search/?q=...` | `/fixed/search/?q=...` | Sign in as Alice and search for a memo. The before route concatenates the query into SQL; the fixed route uses the ORM and remains scoped to Alice’s transactions. |
| A07 Identification and Authentication Failures | `/login/` | `/fixed/login/` | The before route has no failed-login limit. The fixed route rejects the sixth failed attempt within a 60-second window. For fixed login, seed data with `--fixed`. |
| A09 Security Logging and Monitoring Failures | `/transfer/` | `/fixed/transfer/` | Submit an amount larger than the balance, then compare `/lab/audit/`. The before route leaves no event; the fixed route records the rejection. |

`seed_demo --fixed` resets all local demo records and stores passwords using Django’s password hasher. Run `python manage.py seed_demo` to reset to the intentionally vulnerable plaintext-password state. The rate-limit cache is local to the running Django process and resets when that process stops.

## Tests

Run the focused security demonstration tests with:

```text
python manage.py test pages
```

## Screenshots and review

The `screenshots/` directory contains the original before/after browser images; they have not been updated for this version. Replace them with fresh screenshots before submission. All accounts and values shown are invented. Do not replace them with personal or real financial information.

| Flaw | Before | After |
|---|---|---|
| A01 | `screenshots/flaw-1-before-1.png` | `screenshots/flaw-1-after-1.png` |
| A02 | `screenshots/flaw-2-before-1.png` | `screenshots/flaw-2-after-1.png` |
| A03 | `screenshots/flaw-3-before-1.png` | `screenshots/flaw-3-after-1.png` |
| A07 | `screenshots/flaw-4-before-1.png` | `screenshots/flaw-4-after-1.png` |
| A09 | `screenshots/flaw-5-before-1.png` | `screenshots/flaw-5-after-1.png` |

The public repository URL and line-number source links can be added to the course report after the repository is published. This local project cannot create or publish a public repository by itself.
