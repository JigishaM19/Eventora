# EventSphere — Phase 1 Complete Architecture Audit (Read-Only)

**Project:** EventSphere (`EventPro`) — Smart Book Fair Management System  
**Audit Date:** 2026-12-03  
**Audit Mode:** Strict Read-Only Inspection (no code, UI, package, or database modifications performed)  
**Active Entrypoint:** `app.py` (`python -m streamlit run app.py`)  
**Active Database:** `eventsphere_bookfair.db` (SQLite, 22 tables verified, `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`)

---

## Executive Summary

EventSphere is a functional, role-based **Smart Book Fair Management System** built on **Python + Streamlit** with a **SQLite** database (`eventsphere_bookfair.db`). It supports four user roles (`admin`, `organizer`, `staff`, `user`) across event setup, publisher/author/book catalog management, exhibition stall allocation and bookings, stall-level inventory, book sales, visitor registrations, QR admission ticketing with gate check-in/check-out occupancy tracking, literary activities, resource tracking, reviews, audit logging, and queued SMTP notifications.

Architecturally, the codebase shows **two distinct eras of development layered together**:
1. **ORM Era (`database/models.py`, `database/connection.py`, `services/`, and `modules/dashboard.py`, `books.py`, `categories.py`, `inventory.py`, `registrations.py`, `sales.py`)**: Uses SQLAlchemy 2.x sessions via `modules/common.py:run_db`.
2. **Operational / Security Hardening Era (`modules/account_store.py`, `authorization.py`, `bookfairs.py`, `user_portal.py`, `operations.py`)**: Bypasses SQLAlchemy and uses raw `sqlite3` connections with explicit `BEGIN IMMEDIATE` locking, RBAC enforcement, audit logging, and operational tables (`admission`, `audit_log`, `login_limits`, `notification_queue`, `user_visitor_links`).

While the application works end-to-end for its core flows, it currently carries **high structural technical debt**: a 1,840-line monolithic `modules/operations.py`, dual database access layers, unreferenced `config.py` and `services/` files, legacy dead code (`legacy_pages/`, `database/seed_data.py`, `modules/tickets.py`), uneven audit coverage, and a confirmed **SQLAlchemy 2.0 `text()` runtime bug** in `modules/registrations.py:delete_registration`.

---

## 1. Complete Folder Structure & File Inventory

Excluding `.venv/` and `__pycache__/`, the workspace contains the following directories and files:

```text
EventPro/
├── .streamlit/
│   └── config.toml                 # Sets [client] showSidebarNavigation = false
├── .env.example                    # Template env vars (APP_NAME, SECRET_KEY, BCRYPT_ROUNDS, DATABASE_URL=sqlite:///eventsphere.db, SMTP_*)
├── app.py                          # Main Streamlit entrypoint, CSS theme, session idle timeout, RBAC router & DB Overview (173 lines)
├── config.py                       # dotenv-backed Config class (59 lines) — CURRENTLY UNUSED at runtime
├── eventsphere_bookfair.db         # Active SQLite database (241,664 B; 22 tables)
├── README_UPGRADE.txt              # Setup instructions, SMTP config notes, and documented system limitations
├── requirements.txt                # 12 declared dependencies (7 actively used, 5 unused)
├── reset_password.py               # Local CLI admin script to bcrypt-hash & update a user's password
├── verify_bookfair_db.py           # Standalone SQLAlchemy script that counts records across all DB tables
│
├── database/
│   ├── __init__.py                 # Empty package marker (0 B)
│   ├── connection.py               # SQLAlchemy engine, PRAGMA foreign_keys=ON listener, SessionLocal, Base, get_db()
│   ├── credential_manager.py       # Empty placeholder (0 B)
│   ├── init_db.py                  # Runs Base.metadata.create_all() if eventsphere_bookfair.db exists
│   ├── models.py                   # 17 SQLAlchemy ORM models (767 lines)
│   ├── seed_bookfair.py            # Active sample-data seeder for eventsphere_bookfair.db (652 lines)
│   └── seed_data.py                # Legacy/broken seeder referencing removed models (Event, Exhibitor, Catalogue, Schedule)
│
├── modules/
│   ├── account_store.py            # sqlite3 connection ctx mgr, user_visitor_links DDL, current_user(), require_role()
│   ├── authorization.py            # Login (with login_limits rate-limit) & visitor signup UI
│   ├── bookfairs.py                # Book Fair CRUD (admin/organizer write; staff read-only)
│   ├── books.py                    # Book catalog CRUD (SQLAlchemy via common.run_db)
│   ├── categories.py               # BookCategory CRUD (SQLAlchemy via common.run_db)
│   ├── common.py                   # SQLAlchemy run_db(), session-only role_allowed(), money() formatter
│   ├── dashboard.py                # KPI metrics + recent 10 fairs table
│   ├── inventory.py                # Stall BookInventory CRUD (blocks deletion if sold > 0 or sales exist)
│   ├── operations.py               # 1,840-line monolith: DB init, audit, generic catalog, publishers, authors, stalls,
│   │                               # stall bookings, users, QR tickets, check-in/out, activities, resources, smart finder,
│   │                               # profile, reviews, audit log viewer, SMTP notification sender
│   ├── registrations.py            # Staff/admin visitor registration CRUD (SQLAlchemy)
│   ├── sales.py                    # BookSale recording + BookInventory decrement (SQLAlchemy)
│   ├── tickets.py                  # Legacy/unrouted QR ticket generator (plain-text payload, NOT wired into app.py)
│   └── user_portal.py              # Visitor-facing portal: Browse Fairs/Categories/Stalls, My Registrations, My Tickets
│
├── services/
│   ├── book_service.py             # Standalone SQLAlchemy CRUD helpers for Book — UNUSED by modules/books.py
│   └── category_service.py         # Standalone SQLAlchemy CRUD helpers for BookCategory — UNUSED by modules/categories.py
│
├── legacy_pages/                   # Disabled Streamlit multipage files moved out of pages/
│   ├── 1_Dashboard.py .. 14_Resources.py  # 12 files are 0 B; 2_Book_Fairs.py is 3 spaces; 4_Categories.py calls missing render_categories()
│
├── assets/                         # Empty directory (ensured by config.py)
├── generated/
│   ├── reports/                    # Empty directory (ensured by config.py)
│   └── tickets/                    # Empty directory (ensured by config.py)
├── tests/                          # Empty directory (no automated tests exist)
└── utils/                          # Empty directory
```

---

## 2. Internal Imports, Dependencies, Circular Imports & Unused Code

### 2.1 Dependency Graph (Active Runtime)

```text
app.py
 ├── modules.account_store (DB_PATH, connect, initialize_accounts, current_user, require_role)
 ├── modules.authorization (render_authorization_module) ──► modules.account_store
 ├── modules.bookfairs (render_bookfairs_module)         ──► modules.account_store
 ├── modules.user_portal (render_user_*)                 ──► modules.operations, modules.account_store
 ├── modules.operations (as op)                          ──► modules.account_store
 └── [dynamic importlib via legacy()]
      ├── modules.dashboard                              ──► database.models, modules.common
      ├── modules.books                                  ──► database.models, modules.common
      ├── modules.categories                             ──► database.models, modules.common
      ├── modules.inventory                              ──► database.models, modules.common
      ├── modules.registrations                          ──► database.models, modules.common
      └── modules.sales                                  ──► database.models, modules.common

modules.common ──► database.connection (SessionLocal)
database.models ──► database.connection (Base)
```

### 2.2 Circular Imports Check
* **Status:** **None.** There are zero circular imports in the current codebase.
  * `database/connection.py` defines `Base` without importing `database/models.py`.
  * `modules/user_portal.py` imports `ticket_ui, audit` from `modules/operations.py`, while `operations.py` does not import `user_portal.py`.
  * `services/` and `modules/*` are leaf consumers of `database/`.

### 2.3 `requirements.txt` vs Actual Package Usage

| Package in `requirements.txt` | Used in Active App? | Where Used / Notes |
|---|---|---|
| `streamlit>=1.35.0` | Yes | Core UI across `app.py` and `modules/*.py` |
| `SQLAlchemy>=2.0.25` | Yes | `database/connection.py`, `models.py`, `init_db.py`, `seed_*.py`, `verify_bookfair_db.py`, `services/`, `modules/common.py`, and 7 ORM modules |
| `pandas>=2.2.0` | Yes | `app.py` (DB overview + CSV export) and DataFrame rendering in `bookfairs.py`, `books.py`, `categories.py`, `dashboard.py`, `inventory.py`, `registrations.py`, `sales.py` |
| `bcrypt>=4.1.2` | Yes | `modules/authorization.py`, `reset_password.py` |
| `qrcode>=7.4.2` | Yes | `modules/operations.py` (`ticket_ui`), `modules/tickets.py` |
| `pillow>=10.3.0` | Indirect | Required by `qrcode` (`qrcode.make(...).save(..., format="PNG")`) |
| `python-dotenv>=1.0.1` | Partial | Imported ONLY in `config.py`, which is **never imported** by `app.py` or `modules/*` |
| `numpy>=1.26.0` | **No** | Zero imports across the codebase |
| `plotly>=5.20.0` | **No** | Zero imports across the codebase |
| `reportlab>=4.1.0` | **No** | Zero imports across the codebase |
| `pytest>=8.0.0` | **No** | Zero imports; `tests/` is empty |
| `requests>=2.31.0` | **No** | Zero imports across the codebase |

### 2.4 Verified Unused / Dead / Unreachable Code & Files

1. **`config.py` & `.env.example`:** Neither `app.py` nor any file in `modules/` or `database/` imports `config.py`. Consequently:
   - `load_dotenv(BASE_DIR / ".env")` **never executes** when running `streamlit run app.py`.
   - `modules/operations.py:notifications()` calls `os.getenv("SMTP_SERVER", ...)` directly; any `.env` file will be silently ignored unless exported in the OS shell.
   - `config.py` points `DB_PATH` and default `DATABASE_URL` to `eventsphere.db`, whereas the active app uses `eventsphere_bookfair.db`.
2. **`services/book_service.py` & `services/category_service.py`:** Verified via repository-wide search—neither file is imported anywhere. `modules/books.py` and `modules/categories.py` implement their own inline CRUD logic.
3. **`modules/tickets.py`:** `render_tickets_module()` is never imported or referenced in `app.py` or any module. `app.py` routes `'Tickets'` to `op.checkin` and visitor tickets to `user_portal.render_my_tickets` (which calls `op.ticket_ui`).
4. **`database/seed_data.py`:** Broken legacy seeder importing non-existent models (`Event`, `Exhibitor`, `Catalogue`, `Schedule`) and passing `password=` instead of `password_hash=` to `User`.
5. **`database/credential_manager.py`:** 0-byte empty file; never imported.
6. **`legacy_pages/*`:** 14 leftover multipage stubs. 12 are 0 B, `2_Book_Fairs.py` contains 3 whitespace bytes, and `4_Categories.py` tries to import `render_categories` (which doesn't exist in `modules/categories.py`, though `app.py:legacy()` still carries a dead fallback `if module=='categories': fn=getattr(target,'render_categories',None)`).
7. **Empty Directories:** `tests/`, `utils/`, `assets/`, `generated/reports/`, `generated/tickets/`.
8. **Unused Imports / Helpers:**
   - `modules/authorization.py` imports `current_user` from `.account_store` (line 4) and never calls it.
   - `database/connection.py` defines `get_db()` generator, which is never called anywhere.

---

## 3. Application Startup & Workflow Trace

### 3.1 Startup Sequence (`app.py`)
1. `st.set_page_config(...)` sets wide layout and expanded sidebar (`config.toml` hides Streamlit's automatic multipage nav).
2. Static CSS is injected via `st.markdown(..., unsafe_allow_html=True)`.
3. Checks `if not DB_PATH.exists(): st.error(...); st.stop()` against `eventsphere_bookfair.db`.
4. Runs `initialize_accounts()` (`CREATE TABLE IF NOT EXISTS user_visitor_links ...`).
5. Runs `op.initialize()` (`CREATE TABLE IF NOT EXISTS` for `admission`, `audit_log`, `login_limits`, `notification_queue`).
6. Enforces 30-minute idle timeout (`time.time() - last_activity > 1800` clears `st.session_state`).
7. Calls `current_user()` (queries `users WHERE user_id=? AND is_active=1`). If `None`, renders `render_authorization_module()` (Login / Create user account tabs) and calls `st.stop()`.
8. Updates `last_activity`, stores `current_role` and `current_user_name` in session state, filters `PAGES` by `role in roles`, renders sidebar `st.radio`, re-verifies `require_role(*roles)`, and executes the selected page function.

### 3.2 Role-Based Page Matrix (Verified from `app.py` `PAGES`)

| Page Name | Handler | `admin` | `organizer` | `staff` | `user` |
|---|---|:---:|:---:|:---:|:---:|
| Dashboard | `modules.dashboard:render_dashboard_module` | Yes | Yes | Yes | — |
| Book Fairs | `modules.bookfairs:render_bookfairs_module` | Edit | Edit | Read-only | — |
| Books | `modules.books:render_books_module` | Yes | Yes | Yes | — |
| Categories | `modules.categories:render_categories_module` | Yes | Yes | — | — |
| Inventory | `modules.inventory:render_inventory_module` | Yes | Yes | Yes | — |
| Registrations | `modules.registrations:render_registrations_module` | Yes | Yes | Yes | — |
| Sales | `modules.sales:render_sales_module` | Yes | Yes | Yes | — |
| Tickets | `modules.operations:checkin` | Yes | Yes | Yes | — |
| Stalls | `modules.operations:stalls` | Yes | Yes | — | — |
| Publishers | `modules.operations:publishers` | Yes | Yes | — | — |
| Authors | `modules.operations:authors` | Yes | Yes | — | — |
| Stall Bookings | `modules.operations:bookings` | Yes | Yes | — | — |
| Literary Activities | `modules.operations:activities` | Yes | Yes | Yes | — |
| Resources | `modules.operations:resources` | Yes | Yes | Yes | — |
| Smart Finder | `modules.operations:smart` | Yes+Insights | Yes+Insights | Yes+Insights | Search+Top10 |
| Profile | `modules.operations:profile` | Yes | Yes | Yes | Yes |
| Database Overview | `app.py:render_database_overview` | Yes | — | — | — |
| User Management | `modules.operations:users` | Yes | — | — | — |
| Audit Log | `modules.operations:logs` | Yes | — | — | — |
| Notifications | `modules.operations:notifications` | Yes | — | — | — |
| Browse Book Fairs | `modules.user_portal:render_user_fairs` | — | — | — | Yes |
| Browse Categories | `modules.user_portal:render_user_categories` | — | — | — | Yes |
| Browse Stalls | `modules.user_portal:render_user_stalls` | — | — | — | Yes |
| My Registrations | `modules.user_portal:render_my_registrations` | — | — | — | Yes |
| My Tickets | `modules.user_portal:render_my_tickets` | — | — | — | Yes |
| Reviews | `modules.operations:reviews` | — | — | — | Yes |

### 3.3 Key End-to-End Workflows & Findings
* **Visitor Registration & Admission Lifecycle (`user_portal.py` + `operations.py`):**
  1. Signup (`authorization.py`) atomically creates `users` (`role='user'`), `visitors`, and `user_visitor_links`.
  2. Visitor clicks *Register for this Fair* (`render_user_fairs`): under `BEGIN IMMEDIATE`, checks linked visitor, verifies fair is `upcoming`/`ongoing` and `end_date >= today`, prevents duplicate registration, enforces `venues.capacity` against `confirmed` count, inserts `registrations`, queues an email in `notification_queue`, and logs `fair registration` to `audit_log`.
  3. Visitor opens *My Tickets* (`render_my_tickets`): filters `confirmed` registrations for active/future fairs, generates/fetches a 32-byte `secrets.token_urlsafe(32)` token in `admission`, and renders a downloadable PNG QR code.
  4. Staff/Organizer/Admin scans or pastes token in *Tickets* (`op.checkin`): under `BEGIN IMMEDIATE`, validates token, `registration_status == 'confirmed'`, fair `status in ('upcoming', 'ongoing')`, and `start_date <= today <= end_date`, then records `entered` or `exited` timestamp, logs to `audit_log`, and updates live occupancy (`COUNT(entered) - COUNT(exited)`).
  5. Visitor can cancel in *My Registrations* only if `admission.entered IS NULL`.
* **Legacy Staff Registration Flow (`modules/registrations.py`) Divergence:**
  * Staff/Admin creating a registration via `registrations.py` uses SQLAlchemy ORM instead of `user_portal.py`: it **does not** check venue capacity, fair status, or `end_date`, **does not** queue a confirmation email, **does not** write to `audit_log`, and **crashes on `delete_registration()`** due to SQLAlchemy 2.0 requiring `text(...)` for raw SQL strings (`modules/registrations.py:237-244`).
* **Inventory & Sales (`modules/inventory.py` + `modules/sales.py`):**
  * Inventory manages `(book_id, stall_id)` stock; deletion is blocked if `quantity_sold > 0` or `book_sales` records exist.
  * Recording a sale checks `quantity <= quantity_available` in Python (note: **no `BEGIN IMMEDIATE` or atomic SQL `WHERE quantity_available >= ?`** in SQLAlchemy), creates `BookSale`, and updates `BookInventory`. Neither `inventory.py` nor `sales.py` writes to `audit_log`.
* **Stall Bookings (`modules/operations.py:bookings`):**
  * Uses `BEGIN IMMEDIATE` to verify `stalls.status = 'available'`, inserts `stall_bookings` (`payment_status='pending'`, `booking_status='confirmed'`), sets `stalls.status = 'booked'`, and logs `audit`. No UI exists to cancel bookings or record stall rental payments.

---

## 4. Database Audit (Models, Relationships, Connections & Transactions)

### 4.1 Schema Verification (`eventsphere_bookfair.db`)
Live inspection confirms **22 tables** and **0 foreign-key violations**:
* **17 SQLAlchemy ORM tables (`database/models.py`):** `users` (6), `venues` (2), `book_fairs` (2), `publishers` (9), `authors` (15), `book_categories` (15), `books` (45), `stalls` (10), `stall_books` (50), `stall_bookings` (10), `visitors` (22), `registrations` (21), `book_inventory` (50), `book_sales` (11), `book_reviews` (10), `literary_activities` (6), `resources` (15).
* **5 Operational `sqlite3` tables (unmodeled in `database/models.py`):** `user_visitor_links` (2), `admission` (1), `audit_log` (2), `login_limits` (0), `notification_queue` (1).

### 4.2 Connection & Transaction Findings
1. **Split Persistence Engines:**
   - `database/connection.py` creates a SQLAlchemy `Engine` + `SessionLocal` with `check_same_thread=False`, `timeout=15`, and `@event.listens_for(engine, "connect")` enabling `PRAGMA foreign_keys=ON`.
   - `modules/account_store.py:connect()` opens a fresh `sqlite3.connect(DB_PATH, timeout=15)` per call with `PRAGMA foreign_keys=ON`, committing on context exit and rolling back on exception.
   - `database/seed_bookfair.py` creates a **third** independent SQLAlchemy `Engine` instead of importing from `database/connection.py`.
2. **Inconsistent Commit Ownership in `modules/common.py:run_db`:**
   - `run_db(action)` rolls back on error and closes in `finally`, but does **not** commit—every caller must remember `db.commit()`.
3. **Concurrency / Race Condition Risk in ORM Modules:**
   - `modules/sales.py` checks `quantity_available` in Python inside a default SQLAlchemy transaction; under concurrent Streamlit sessions, two simultaneous sales could race unless guarded by `BEGIN IMMEDIATE` or a conditional SQL update (`CHECK (quantity_available >= 0)` would catch it at commit time with an `IntegrityError`, surfacing a raw DB error).
4. **SQLAlchemy 2.0 Compatibility Bug:**
   - `modules/registrations.py:237-244` executes a plain SQL string on a SQLAlchemy `Session` without `sqlalchemy.text()`, which fails on `SQLAlchemy>=2.0.25`.
5. **Model vs Schema Mismatches & Gaps:**
   - `admission`, `audit_log`, `login_limits`, `notification_queue`, and `user_visitor_links` exist in SQLite and are queried across `app.py`, `authorization.py`, `operations.py`, and `user_portal.py`, yet have **no SQLAlchemy models** in `database/models.py`.
   - `StallBook` (`stall_books`) is defined in `models.py` and seeded with 50 records, yet **no UI module** manages or reads `stall_books` (Smart Finder and Browse Stalls read `book_inventory` instead).
   - `users.email` uniqueness is case-sensitive at the SQLite index level (`ix_users_email`), relying solely on application-level `lower(email)` checks in `authorization.py`.
   - `BookFair` and `Book` lack `ON DELETE` rules, so all delete guards are manually re-implemented in UI code (`books.py`, `categories.py`, `stalls()`).

---

## 5. Authentication, RBAC, Session Management & Security Audit

### 5.1 Strengths Observed
* **Password Hashing:** `bcrypt` with cost factor 12 (`authorization.py` & `reset_password.py`), 8-character minimum and 72-byte bcrypt ceiling enforced on signup/reset.
* **Non-bypassable Navigation:** `.streamlit/config.toml` hides `pages/` sidebar links and `app.py` gates every page through `current_user()` + `require_role(*roles)`.
* **Live DB User Check:** `current_user()` queries `users WHERE user_id=? AND is_active=1` on every rerun, so deactivated accounts are locked out immediately on next interaction.
* **Session Hygiene:** `st.session_state.clear()` on login, logout, and 30-minute idle timeout (`1800`s).
* **Brute-Force Mitigation:** `login_limits` locks out an email for 300 seconds after 5 failed attempts.
* **Sensitive Column Redaction:** `app.py:render_database_overview()` drops columns containing `password` or `token` before rendering or exporting CSV.
* **Cryptographic Ticket Tokens:** `operations.py:ticket()` uses `secrets.token_urlsafe(32)` rather than predictable registration IDs.

### 5.2 Security & Operational Vulnerabilities / Gaps
1. **Seeded Non-Bcrypt Accounts Still Present in `eventsphere_bookfair.db`:** Live DB inspection showed `organizer1@eventsphere.com`, `organizer2@eventsphere.com`, and `staff@eventsphere.com` still hold plaintext placeholder values (`demo_or...`, `demo_st...`). `bcrypt.checkpw` catches `ValueError` so they cannot log in, but `reset_password.py` must be run for them to work.
2. **Dual RBAC Implementations:** `account_store.require_role()` verifies the live DB (`is_active=1`), whereas `common.role_allowed()` (called by `books.py`, `categories.py`, `inventory.py`, `registrations.py`, `sales.py`) only inspects `st.session_state`. `dashboard.py` calls neither internally (relying on `app.py`).
3. **Broken `.env` Loading for SMTP:** `operations.py:notifications()` reads `SMTP_*` from `os.getenv`, but `load_dotenv()` is only inside unused `config.py`. Also, `config.py` defaults `SECRET_KEY` to `"development-secret-key"` and `APP_ENV` to `"development"`.
4. **Dynamic SQL Identifier Interpolation in `operations.py`:** `catalog(table, pk, name, fields)` and `stalls()` format table/column names with f-strings. Currently safe because only hardcoded literals are passed, but lacks an explicit identifier allowlist.
5. **Email-Only Lockout DoS Vector:** `login_limits` locks by email alone—anyone can lock a known user out for 5 minutes with 5 bad guesses.
6. **Admin User Management UX Hazard (`operations.py:users`):** `st.selectbox("Role", ...)` defaults to `"user"` rather than the selected user's current role, and there is no guard preventing accidental demotion/deactivation of the last remaining admin.
7. **Incomplete Audit Trail:** Only `operations.py`, `bookfairs.py`, `user_portal.py` write to `audit_log`; `books.py`, `categories.py`, `inventory.py`, `registrations.py`, `sales.py` do not log any mutations.
8. **Legacy Ticket Script Risk (`modules/tickets.py`):** If ever re-enabled, `modules/tickets.py` encodes predictable `EVENTSPHERE|REG:{id}|FAIR:{fair_id}` strings rather than `admission.token`.

---

## 6. Duplicate Code, Technical Debt & Architectural Issues Summary

| Category | Specific Finding | Severity |
|---|---|---|
| **Runtime Bug** | `modules/registrations.py:237` raw SQL string without `sqlalchemy.text()` fails on SQLAlchemy 2.x | **High** |
| **Monolith** | `modules/operations.py` (1,840 lines) mixes 11 domains, raw SQL, UI forms, QR generation, and SMTP | **High** |
| **Dual DB Layers** | `sqlite3` (`account_store.py`) vs SQLAlchemy (`common.py`/`connection.py`) vs `seed_bookfair.py` engine | **High** |
| **Broken Config Wiring** | `config.py` never imported; `.env` ignored at runtime; `config.py` points to `eventsphere.db` not `eventsphere_bookfair.db` | **High** |
| **Duplicate Services** | `services/book_service.py` & `services/category_service.py` duplicate logic in `modules/books.py` & `modules/categories.py` | **Medium** |
| **Duplicate Registration** | `registrations.py` (staff) omits capacity/status/date checks, email queue, and audit vs `user_portal.py` | **Medium** |
| **Duplicate Ticket Logic** | `modules/tickets.py` duplicates/diverges from `operations.py:ticket_ui` | **Medium** |
| **Audit & RBAC Gaps** | ORM modules skip `audit_log` and use session-cached `common.role_allowed` | **Medium** |
| **Dead Code / Clutter** | `legacy_pages/*`, `database/seed_data.py`, `database/credential_manager.py`, empty `tests/`, `utils/`, `assets/`, `generated/`, 5 unused packages in `requirements.txt` | **Low** |
| **No Automated Tests** | `tests/` is empty despite `pytest>=8.0.0` in `requirements.txt` | **Medium** |

---

## 7. Recommended Target Architecture (Python + Streamlit)

A clean, modular **3-layer architecture** (UI Pages → Domain Services → Unified Data/ORM Layer) tailored for Streamlit:

```text
EventPro/
├── .streamlit/
│   └── config.toml                 # Keep showSidebarNavigation = false
├── .env.example                    # Aligned to DATABASE_URL=sqlite:///eventsphere_bookfair.db
├── app.py                          # Thin entrypoint: load config, init DB, auth gate, sidebar router
├── config.py                       # Single source of truth for paths, DB URL, bcrypt, SMTP, session TTL
├── eventsphere_bookfair.db         # Active SQLite DB
├── requirements.txt                # Trimmed to actual dependencies (or keep pytest for tests/)
│
├── core/                           # Cross-cutting infrastructure
│   ├── __init__.py
│   ├── auth.py                     # Login, signup, rate-limiting, session TTL, current_user(), require_role()
│   ├── security.py                 # bcrypt helpers, token generation, input validation helpers
│   ├── audit.py                    # Centralized audit logging helper used by ALL services
│   └── mailer.py                   # SMTP notification queue & dispatch using core/config.py
│
├── database/
│   ├── __init__.py
│   ├── connection.py               # Single unified SQLAlchemy Engine + SessionLocal + transactional context manager
│   ├── models.py                   # All 22 tables modeled (17 domain + 5 operational tables)
│   ├── init_db.py                  # Uses connection.py + models.py to ensure schema
│   └── seed_bookfair.py            # Uses connection.py (replaces standalone engine; remove seed_data.py)
│
├── services/                       # Pure business logic & DB transactions (no `streamlit` imports!)
│   ├── __init__.py
│   ├── fair_service.py             # Venues, BookFairs, LiteraryActivities, Resources
│   ├── catalog_service.py          # Categories, Books, Authors, Publishers
│   ├── stall_service.py            # Stalls, StallBookings, StallBooks
│   ├── commerce_service.py         # BookInventory, BookSales (atomic stock updates), BookReviews
│   ├── registration_service.py     # Unified visitor registration (capacity/status checks + notification queue)
│   ├── ticket_service.py           # Admission token generation, QR bytes, check-in/check-out & occupancy
│   ├── analytics_service.py        # Dashboard KPIs, Smart Book Finder, low-stock & daily sales insights
│   └── admin_service.py            # User role/active management, audit log queries, DB table preview
│
├── ui/                             # Pure Streamlit presentation layer (calls services/, zero raw SQL)
│   ├── __init__.py
│   ├── theme.py                    # Shared CSS & formatting helpers (e.g., INR money formatter)
│   ├── auth_view.py                # Login & Signup tabs
│   ├── dashboard_view.py           # Manager Dashboard
│   ├── fairs_view.py               # Book Fairs, Activities, Resources
│   ├── catalog_view.py             # Books, Categories, Publishers, Authors
│   ├── stalls_view.py              # Stalls & Stall Bookings
│   ├── commerce_view.py            # Inventory & Sales
│   ├── registrations_view.py       # Staff Registration Management + Gate Check-In/Tickets
│   ├── visitor_portal_view.py      # Visitor Browse Fairs/Categories/Stalls, My Registrations, My Tickets, Reviews
│   ├── smart_finder_view.py        # Smart Book Finder & Insights
│   ├── profile_view.py             # User Profile
│   └── admin_view.py               # User Management, Database Overview, Audit Log, Notifications
│
├── scripts/                        # CLI utilities (outside web UI)
│   ├── reset_password.py
│   └── verify_bookfair_db.py
│
└── tests/                          # Pytest suite testing services/ against an in-memory/temp SQLite DB
    ├── conftest.py
    ├── test_auth_and_rbac.py
    ├── test_registrations_and_tickets.py
    ├── test_inventory_and_sales.py
    └── test_catalog_and_stalls.py
```

### Why This Structure Fits Python + Streamlit
* **Testability:** Because `services/` has **zero `streamlit` imports**, `pytest` can unit/integration-test every workflow (registration capacity, ticket check-in/out, atomic sales, RBAC rules) directly against a temporary SQLite DB without needing a browser or Streamlit server.
* **Single DB & Transaction Boundary:** Unifying on SQLAlchemy `Session` (or one transaction helper supporting `BEGIN IMMEDIATE` via `connection.exec_driver_sql("BEGIN IMMEDIATE")` when needed) eliminates dual-connection drift.
* **Consistent Security & Auditing:** Every mutation goes through `services/`, guaranteeing uniform `audit_log` writes and live DB validation.

---

## 8. Current-to-Target File Mapping & Refactoring Priorities

### 8.1 Current-to-Target File Mapping

| Current File | Target Destination(s) | Action |
|---|---|---|
| `app.py` | `app.py` + `ui/theme.py` + `ui/admin_view.py` | Slim down to router/startup; extract CSS to `ui/theme.py` and DB overview to `ui/admin_view.py` |
| `config.py` + `.env.example` | `config.py` + `.env.example` | Fix default DB path to `eventsphere_bookfair.db` and import `config` at top of `app.py` |
| `database/connection.py` | `database/connection.py` | Keep; add transactional `session_scope(immediate=False)` context manager |
| `database/models.py` | `database/models.py` | Add the 5 operational models (`Admission`, `AuditLog`, `LoginLimit`, `NotificationQueue`, `UserVisitorLink`) |
| `database/seed_bookfair.py` | `database/seed_bookfair.py` | Refactor to import `engine`/`SessionLocal` from `database/connection.py` |
| `database/seed_data.py` | *(Remove)* | Delete obsolete broken seeder (after confirmation) |
| `database/credential_manager.py` | *(Remove)* | Delete 0 B empty stub |
| `modules/account_store.py` | `core/auth.py` + `database/connection.py` | Move `current_user`/`require_role` to `core/auth.py`; retire raw `sqlite3` `connect()` |
| `modules/common.py` | `core/auth.py` + `ui/theme.py` + `database/connection.py` | Replace `role_allowed()` with `core/auth.require_role()`, move `money()` to `ui/theme.py` |
| `modules/authorization.py` | `core/auth.py` + `ui/auth_view.py` | Separate login/signup/rate-limit logic from Streamlit forms |
| `modules/bookfairs.py` | `services/fair_service.py` + `ui/fairs_view.py` | Extract SQL/validation into service; keep UI in view |
| `modules/books.py` + `services/book_service.py` | `services/catalog_service.py` + `ui/catalog_view.py` | Merge duplicate book CRUD + audit logging into `catalog_service.py` |
| `modules/categories.py` + `services/category_service.py` | `services/catalog_service.py` + `ui/catalog_view.py` | Merge duplicate category CRUD + audit logging into `catalog_service.py` |
| `modules/inventory.py` | `services/commerce_service.py` + `ui/commerce_view.py` | Extract stock CRUD + audit logging |
| `modules/sales.py` | `services/commerce_service.py` + `ui/commerce_view.py` | Extract atomic sale transaction + audit logging |
| `modules/registrations.py` | `services/registration_service.py` + `ui/registrations_view.py` | Fix SQLAlchemy 2.0 `text()` bug; unify capacity, status, notification, and audit rules with visitor portal |
| `modules/user_portal.py` | `services/registration_service.py` + `ui/visitor_portal_view.py` | Keep all 5 visitor tabs intact while delegating DB logic to services |
| `modules/operations.py` | Split across `core/audit.py`, `core/mailer.py`, `services/{fair,catalog,stall,ticket,analytics,admin}_service.py`, `ui/*_view.py` | Decompose 1,840-line monolith cleanly by domain |
| `modules/tickets.py` | *(Remove)* | Retire unused/insecure plain-text ticket module (`ticket_service.py` supersedes it) |
| `legacy_pages/*` | *(Remove)* | Delete obsolete 0 B / broken stubs |
| `reset_password.py`, `verify_bookfair_db.py` | `scripts/` | Keep behavior identical; update relative `BASE_DIR` / `DB_PATH` resolution if moved |

### 8.2 Refactoring Priorities

* **P0 — Critical Bugs & Broken Wiring (Do First):**
  1. Fix SQLAlchemy 2.0 `text()` crash in `modules/registrations.py:delete_registration()`.
  2. Wire `config.py` (`load_dotenv()`) into `app.py` and align `DATABASE_URL`/`DB_PATH` to `eventsphere_bookfair.db` so `.env` SMTP settings actually load.
  3. Unify `common.role_allowed()` with `account_store.require_role()` so all pages validate `is_active=1` against the DB.
* **P1 — Data Integrity, Security & Audit Consistency:**
  4. Model the 5 operational tables (`admission`, `audit_log`, `login_limits`, `notification_queue`, `user_visitor_links`) in `database/models.py`.
  5. Unify `registration_service` (enforce venue capacity, status, audit log, and notification queue for both visitor self-service and staff registrations).
  6. Make `sales` stock decrement atomic and add `audit_log` calls across `books`, `categories`, `inventory`, `registrations`, `sales`.
  7. Fix `operations.py:users()` role pre-selection and add last-admin protection; add identifier allowlist to `catalog()` / table helpers.
* **P2 — Monolith Decomposition & Service Layer Consolidation:**
  8. Split `modules/operations.py` into domain `services/*` and `ui/*` views, retiring raw `sqlite3` `connect()` in favor of a single SQLAlchemy transaction helper.
  9. Consolidate `services/book_service.py` and `services/category_service.py` with `modules/books.py` and `modules/categories.py`.
* **P3 — Cleanup & Automated Test Suite:**
  10. Build `tests/` using `pytest` for auth/RBAC, registration capacity, ticket check-in/out, and atomic sales **before/during** splitting modules.
  11. Remove verified dead files (`legacy_pages/`, `database/seed_data.py`, `database/credential_manager.py`, `modules/tickets.py`) and trim unused packages from `requirements.txt` (keeping `pytest`).

---

## 9. Phase 2 Readiness Assessment

| Criterion | Status | Notes |
|---|---|---|
| **Database Health** | **Ready** | `eventsphere_bookfair.db` passes `PRAGMA integrity_check` (`ok`) and `PRAGMA foreign_key_check` (`[]`). |
| **Feature & Workflow Clarity** | **Ready** | All 4 role workflows (`admin`, `organizer`, `staff`, `user`) and all 26 routed UI views are fully mapped and understood. |
| **Baseline Test Safety Net** | **Not Ready (Gap)** | `tests/` is currently empty. Before decomposing `operations.py` in Phase 2, we should write characterization/smoke tests for core flows (auth, registration, check-in, sales) and back up `eventsphere_bookfair.db`. |
| **Dependency / Environment Stability** | **Ready** | `.venv` is present and `verify_bookfair_db.py` runs cleanly with exit code 0. |

### Verdict: **CONDITIONAL GO for Phase 2**
The codebase is **ready to refactor** once we follow two Phase 2 safety gates at the start of execution:
1. Create a local backup copy of `eventsphere_bookfair.db` before touching any database or migration code.
2. Add baseline `pytest` integration tests covering auth/RBAC, visitor registration + capacity checks, QR ticket check-in/out, and sales stock updates prior to splitting `modules/operations.py`.

**Awaiting your approval to begin Phase 2.**
