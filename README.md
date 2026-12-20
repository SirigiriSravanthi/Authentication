# AuthStack – Production-Quality Full-Stack Web Application

A professional, decoupled, full-stack authentication web application engineered with modern software design principles, OWASP Top 10 security standards, and comprehensive automated testing.

---

## 1. System Architecture

AuthStack follows a **Decoupled Three-Tier Client-Server Architecture**:
- **Client Tier**: Pure semantic HTML5, CSS3 with centralized design tokens, and modular Vanilla JavaScript (ES6+). Zero build-step or framework overhead.
- **Application Tier**: Python 3.10+ / FastAPI with asynchronous ASGI request processing, Pydantic type validation, Argon2id cryptography, and centralized exception handling.
- **Data Tier**: MySQL 8.0+ persistent relational database managed via SQLAlchemy 2.0 ORM connection pooling and Alembic schema version migrations.

```
[ Browser Client ]                    [ FastAPI Backend ]                 [ MySQL Database ]
(HTML5 / CSS3 / ES6+)                 (Python / Uvicorn)                  (Port 3306)
  localhost:3000                        localhost:8000                     auth_db / auth_test_db
        |                                     |                                      |
        |--- fetch() with credentials ------->|                                      |
        |    (HttpOnly Cookie Transport)      |--- SQLAlchemy ORM (PyMySQL) -------->|
        |                                     |    (Parameterized SQL Queries)       |
        |<-- JSON Response + Set-Cookie ------|<-- Database Result Rows -------------|
```

---

## 2. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | HTML5, CSS3 (Custom Properties / Design Tokens), Vanilla JavaScript (ES6+ Modules) |
| **Backend** | Python 3.10+, FastAPI, Uvicorn (ASGI), Pydantic v2, Pydantic-Settings |
| **Database & ORM** | MySQL 8.0+, SQLAlchemy 2.0, Alembic Migrations, PyMySQL Driver |
| **Authentication & Security** | Argon2id Hashing, PyJWT (HS256), Rotating Refresh Tokens, HttpOnly & SameSite Cookies |
| **Testing** | Pytest, FastAPI TestClient, HTTPX, Pytest-Asyncio |
| **Version Control** | Git (`main` branch) |

---

## 3. Project Directory Structure

```
Authentication/
|-- .gitignore
|-- README.md
|-- frontend/                     # Pure static client (Decoupled presentation layer)
|   |-- index.html                # Welcome / Landing Page
|   |-- signup.html               # Registration Page with inline validation & strength meter
|   |-- login.html                # Login Page with "Remember Me" and visibility toggle
|   |-- forgot-password.html      # Password Reset Request Page
|   |-- dashboard.html            # User Dashboard with responsive layout
|   |-- profile.html              # User Profile and Password Settings
|   |-- design-system.html        # Interactive UI Component & Token Showcase
|   |-- css/
|   |   |-- tokens.css            # Centralized design tokens (palette, spacing, shadows)
|   |   |-- reset.css             # Modern browser reset & typography baseline
|   |   |-- components.css        # Reusable buttons, form groups, badges, toasts
|   |   `-- layouts.css           # Navigation bar, auth cards, dashboard grid
|   `-- js/
|       |-- api/client.js         # Centralized Fetch API client with silent refresh retry
|       |-- auth/session.js       # Client session manager & route guards (requireAuth)
|       |-- components/           # Toasts and accessible input error helpers
|       |-- utils/validators.js   # RFC 5322 email regex, username check, password scoring
|       `-- pages/                # Page controller scripts (signup, login, dashboard, etc.)
|
`-- backend/                      # FastAPI Application (Application & Data layer)
    |-- requirements.txt          # Explicitly pinned dependencies
    |-- .env.example              # Public environment variables template
    |-- alembic.ini               # Alembic migration configuration
    |-- alembic/                  # Schema migration versions
    |-- app/
    |   |-- main.py               # Application factory, CORS, and lifecycle events
    |   |-- config.py             # Pydantic BaseSettings (.env loading)
    |   |-- database.py           # SQLAlchemy engine, connection pool, and get_db dependency
    |   |-- models/               # SQLAlchemy entities (User, UserSession)
    |   |-- schemas/              # Pydantic request & response models
    |   |-- services/             # Business logic (AuthService, UserService)
    |   |-- core/                 # Cryptography (Argon2id, JWT), cookies, exceptions, logging
    |   `-- api/
    |       |-- deps.py           # Authentication dependency (get_current_user)
    |       `-- v1/               # Versioned REST API routers (/auth, /users)
    `-- tests/                    # Automated Test Suite (48 automated tests)
        |-- conftest.py           # Test fixtures and isolated test database session
        |-- test_api_v1.py        # Endpoints, schemas, status codes, OpenAPI docs
        |-- test_database.py      # CRUD, unique constraints, foreign keys, cascade deletes
        |-- test_auth.py          # Registration, login, cookies, token rotation, logout
        |-- test_security.py      # Argon2id verification, JWT signing, token expiration
        |-- test_security_penetration.py # SQL injection, XSS, JWT forgery, cookie flags
        |-- test_frontend_validators.py  # Frontend regex and scoring parity tests
        `-- test_e2e_flow.py      # Complete end-to-end user lifecycle test
```

---

## 4. Local Setup & Running Instructions

### Prerequisites
1. **Python 3.10+**
2. **MySQL Server 8.0+** running on `localhost:3306`
3. **Git**

---

### Step 1: Database Setup
Open MySQL command line and verify the databases exist:
```sql
CREATE DATABASE IF NOT EXISTS auth_db;
CREATE DATABASE IF NOT EXISTS auth_test_db;
```

---

### Step 2: Backend Setup & Migrations
1. Open PowerShell and navigate to the `backend` folder:
   ```powershell
   cd d:\projects\Authentication\backend
   ```
2. Activate virtual environment (already set up in `backend/venv`):
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
3. Run Alembic database migrations:
   ```powershell
   python -m alembic upgrade head
   ```
4. Start the FastAPI development server:
   ```powershell
   python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
   - **Interactive API Documentation (Swagger)**: Visit [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - **Alternative Documentation (ReDoc)**: Visit [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
   - **Health Check**: Visit [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

---

### Step 3: Frontend Setup
In a second terminal window, start the local static web server:
```powershell
cd d:\projects\Authentication
python -m http.server 3000 --directory frontend
```
Visit the application in your browser: [http://localhost:3000/index.html](http://localhost:3000/index.html)

---

## 5. REST API Reference (`/api/v1`)

| Method | Endpoint | Purpose | Auth Required | Status Code |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Register new user account | No | `201 Created` |
| `POST` | `/api/v1/auth/login` | Authenticate credentials & set HttpOnly cookies | No | `200 OK` |
| `POST` | `/api/v1/auth/refresh` | Rotate refresh token and issue new access token | Cookie | `200 OK` |
| `POST` | `/api/v1/auth/logout` | Revoke database session & clear cookies | Cookie | `200 OK` |
| `GET` | `/api/v1/auth/me` | Fetch authenticated user profile | Cookie | `200 OK` |
| `POST` | `/api/v1/auth/forgot-password` | Request password reset instructions | No | `200 OK` |
| `POST` | `/api/v1/auth/change-password` | Update password & revoke old sessions | Cookie | `200 OK` |
| `PUT` | `/api/v1/users/me` | Update display name or username | Cookie | `200 OK` |
| `GET` | `/health` | Application health and environment status | No | `200 OK` |

---

## 6. Security Architecture & OWASP Mitigations

- **Argon2id Password Hashing**: Utilizes OWASP-recommended parameters ($64\text{ MiB}$ memory cost, 3 iterations, 4 threads, 16-byte cryptographic salt). Resistant to GPU/ASIC brute-force cracking.
- **Dual-Token System with Single-Use Rotation**:
  - Access Token: 15-minute expiration, sent in HttpOnly cookie.
  - Refresh Token: 7-day expiration, single-use rotating token.
- **Replay Attack Detection**: If a revoked refresh token is submitted, the server detects potential token theft and immediately revokes all active sessions for that user across all devices.
- **Safe Cookie Storage**: All authentication cookies declare `HttpOnly` (preventing theft via XSS) and `SameSite=Lax` (preventing CSRF). The refresh cookie is path-restricted to `path="/api/v1/auth"`.
- **SQL Injection Defense**: Built entirely on SQLAlchemy 2.0 parameterized queries. Literal input strings are never concatenated into SQL statements.
- **Stored XSS Prevention**: All JSON responses return strict `application/json` MIME types, and client-side DOM manipulation uses `textContent` to prevent script execution.
- **User Enumeration Defense**: The forgot-password endpoint returns an identical generic response whether an email exists or not, preventing enumeration of registered accounts.

---

## 7. Running the Automated Test Suite

The project includes **48 automated unit, integration, database, and security tests**.

Execute the full test suite using PowerShell:
```powershell
$env:PYTHONPATH="backend"
.\backend\venv\Scripts\python.exe -m pytest backend/tests -v
```

### Test Suite Breakdown:
- `backend/tests/test_api_v1.py`: **8 Tests** (Endpoints, Pydantic validation, OpenAPI documentation)
- `backend/tests/test_database.py`: **5 Tests** (CRUD, unique email/username, foreign keys, cascade deletes)
- `backend/tests/test_auth.py`: **9 Tests** (Registration, login, cookie setting, protected routes, token rotation, logout)
- `backend/tests/test_security.py`: **6 Tests** (Argon2id verification, JWT signing, token expiration, SHA-256 token hashing)
- `backend/tests/test_security_penetration.py`: **16 Tests** (SQLi injection payloads, stored XSS, JWT forgery, cookie security flags)
- `backend/tests/test_frontend_validators.py`: **3 Tests** (Frontend regex and password scoring parity tests)
- `backend/tests/test_e2e_flow.py`: **1 Test** (Full end-to-end user lifecycle test)

**Test Status: 48 passed (100% passing).**
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m http.server 3000 --directory frontend