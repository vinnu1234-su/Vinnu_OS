# Platform Admin service

This service is started independently from `backend/services/platform_admin`. Shared backend configuration and the SQL Server connection live under `backend`; SQL statements are kept under `backend/sql`.

## Run only this service

If Uvicorn is already running, stop it with **Ctrl+C** first. From Command Prompt:

```cmd
cd C:\Vinnu\VinnuOS\backend\services\platform_admin
if not exist ..\..\.env copy ..\..\.env.example ..\..\.env
set "PYTHONPATH=C:\Vinnu\VinnuOS\backend"
..\..\.venv\Scripts\python.exe -m uvicorn services.platform_admin.main:app --reload
```

The `PYTHONPATH` line lets this service import shared backend code while keeping the working directory inside this service. Open [http://localhost:8000/docs](http://localhost:8000/docs).

If dependencies have not been installed yet, run this once from the service folder:

```cmd
..\..\.venv\Scripts\python.exe -m pip install -r ..\..\requirements.txt
```

The requirements include PyJWT. Run the install command after updating project dependencies, then restart Uvicorn.

If `JWT_SECRET_KEY` is blank or missing, the service automatically generates a strong local signing key on the first successful login and persists it in the Git-ignored file `backend/.jwt_signing_key`. It reuses that key after restarts. Keep that file; deleting it invalidates existing JWTs. For deployment, set `JWT_SECRET_KEY` through a secret manager or a protected environment variable instead.

## SQL Server setup (manual)

The shared `.env.example` is at `backend/.env.example`. Copy it to `backend/.env` once and keep the settings aligned with the server/database shown in SSMS. For the current local setup these are `(localdb)\MSSQLLocalDB`, database `VinnuOS`, and Windows Authentication.

In SSMS, connect to `(localdb)\MSSQLLocalDB` with Windows Authentication and select `VinnuOS`. Run these files manually, in order:

1. `backend/sql/01_platform_admin_identity_schema.sql`
2. `backend/sql/02_seed_first_platform_admin.sql`
3. `backend/sql/05_seed_platform_roles.sql`

For existing databases, run `backend/sql/07_consolidate_platform_admin_roles_and_soft_delete.sql` manually before starting the updated service. It consolidates the legacy `PlatformSuperAdmin` membership into the single `Platform Admin` role and adds the role soft-delete timestamp column. Run `backend/sql/08_purge_expired_soft_deleted_roles.sql` manually when you want to permanently remove roles that have been inactive for 30 days.
4. `backend/sql/06_password_reset_otp_schema.sql`

The first seed adds the first Platform Admin account, the `Platform Admin` role, and platform permissions. The role seed adds the named workspace roles and maps the permissions that already exist. The provided initial password is stored only as a PBKDF2-SHA256 hash. It is marked for a password change on first login.

The seed query is safe to rerun. Rerun it after updating the file so newly added permission codes, including `platform.permissions.manage`, are assigned to the system admin role.
If the smoke test reports that the signed-in `Platform Admin` lacks `platform.permissions.manage`, run `backend/sql/03_grant_platform_permissions_manage.sql` manually in SSMS.

No SQL schema or seed file is run by the service at startup. The auth endpoints execute parameterized SQL only when you call them.

## Email password reset

Add the SMTP host, port, username, password, sender email, and TLS options from your email provider to `backend/.env`. The names and safe defaults are listed in `backend/.env.example`. Keep SMTP credentials out of source control and use provider-issued application credentials where available. Restart Uvicorn after changing `.env`.

- `POST /api/v1/platform-admin/auth/forgot-password/request-otp` accepts `{ "email": "person@example.com" }` and sends a six-digit code if the email belongs to an active user. The response text is the same whether the email exists or not.
- `POST /api/v1/platform-admin/auth/forgot-password/reset` accepts `{ "email": "person@example.com", "otp": "123456", "new_password": "a-new-password-with-12-chars" }`.

Codes expire after 10 minutes, allow at most five attempts, and are limited to one request per minute and five per account per hour. Only a keyed hash is stored in `PasswordResetOtps`. A successful reset revokes all active sessions for that user. If SMTP is not configured, the request endpoint returns 503 before checking the account.

## Endpoints

- `GET /api/health` — confirms the Platform Admin API process is running; it does not contact SQL Server.
- `POST /api/v1/platform-admin/auth/login` — sign in with an email address or phone number and password.
- `GET /api/v1/platform-admin/auth/me` — returns the signed-in user, roles, and permission codes.
- `POST /api/v1/platform-admin/auth/change-password` — change the current password; new password must be at least 12 characters.
- `POST /api/v1/platform-admin/auth/forgot-password/request-otp` — request a password-reset OTP by email.
- `POST /api/v1/platform-admin/auth/forgot-password/reset` — verify the OTP and set a new password.
- `POST /api/v1/platform-admin/auth/logout` — revoke the current session.
- `GET /api/v1/platform-admin/access-check` — example route requiring `platform.dashboard.read`.
- `GET /api/v1/platform-admin/employees` and `GET /api/v1/platform-admin/employees/{user_id}` — list and view platform employees.
- `POST /api/v1/platform-admin/employees` — create an employee with a temporary password and one or more roles.
- `PATCH /api/v1/platform-admin/employees/{user_id}` — update employee name/contact or deactivate the account.
- `PUT /api/v1/platform-admin/employees/{user_id}/roles` — replace an employee's roles.
- `GET /api/v1/platform-admin/roles`, `POST /api/v1/platform-admin/roles`, `PUT /api/v1/platform-admin/roles/{role_id}/permissions`, and `PATCH /api/v1/platform-admin/roles/{role_id}/status` — inspect, create, edit, soft-delete, and restore roles.
- `GET /api/v1/platform-admin/permissions` and `POST /api/v1/platform-admin/permissions` — inspect and add permission codes.

Use the login token as `Authorization: Bearer <access_token>` for protected routes. Sessions expire after 12 hours. Tokens are HS256 JWTs, validated with a fixed algorithm, issuer, expiry, and a matching active database session. Passwords are PBKDF2-SHA256 hashed; only a SHA-256 hash of each access token is stored in the session table.

## Run the API smoke test

With the service running, open a second Command Prompt in the service folder and run:

```cmd
cd C:\Vinnu\VinnuOS\backend\services\platform_admin
set "PYTHONPATH=C:\Vinnu\VinnuOS\backend"
..\..\.venv\Scripts\python.exe smoke_test.py
```

The script prompts for the admin email or phone and password without echoing the password. It checks every currently registered API route, including successful employee, role, and permission creation and update operations. It generates unique test records, deactivates the test employee, and leaves the test employee, role, and permission in the database. Remove those records by manually running `backend/sql/04_cleanup_smoke_test_data.sql` in SSMS. It also checks duplicate and invalid requests. It creates and closes a normal login session, updating the usual last-login/last-used fields. If the account still requires its first password change, the script asks you to choose a new password and applies that change so it can test the protected management routes.

Before creating test records, the script checks that the signed-in account has `platform.permissions.manage`. If that permission is absent, the test stops and explains whether the mapping is missing from `Platform Admin` or the user is not assigned that role. Check that `SQL_SERVER` and `SQL_DATABASE` in `backend/.env` match the SSMS connection, then run `backend/sql/03_grant_platform_permissions_manage.sql` manually in that same database.

The script exits with code `0` when every check passes and `1` if a check fails. It never prints the access token or password.

Login stores the request User-Agent and the IP address seen by the backend. Browser/location metadata is not required in the login request. LocalDB requests usually show a loopback IP; network/provider and IP-derived country/region fields stay empty until a trusted geolocation source is deliberately added.

## Current scope

This service provides platform employee management and role/permission administration. Employee accounts can be deactivated but are not physically deleted. Retailer lifecycle and revenue management are later platform-admin capabilities.
