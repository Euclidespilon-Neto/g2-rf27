---
name: culture-os-feature
description: >-
  Use this skill when planning, implementing, or reviewing a backend/frontend feature
  in Culture OS, especially features touching authentication, permissions (RBAC),
  database models, or LGPD-sensitive employee data.
---

# Culture OS Feature Implementation Runbook

Follow these project-specific rules whenever implementing or extending a requirement in Culture OS.

## 1. Reuse Existing Architecture Before Creating New Files

- **Authentication & Password Recovery (`BackEnd/app/modules/auth/`):**
  - `router.py`, `models.py` (`PasswordResetRequest`, `LoginAttempt`), `schemas.py`, `mail.py`, and `throttle.py` already exist.
  - Password changes **must** increment `employee.auth_version += 1` before issuing any new JWT (`security.create_access_token(subject=user.id, version=user.auth_version)`), so previous sessions are invalidated.
- **Audit Trail (`BackEnd/app/modules/audit.py`):**
  - `record_audit(...)` requires an authenticated `actor_id` (raises `RuntimeError` if `actor_id` is `None`). Do **not** call `record_audit` from unauthenticated public endpoints without an explicit actor; use module-specific tables instead.

## 2. Database Schema Without Migrations

- Culture OS does **not** use Alembic migrations.
- Any new SQLAlchemy model must be imported before `Base.metadata.create_all` in `BackEnd/app/main.py`, and any new column on an existing table must be added safely in `startup` via `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`.
- Keep SQLAlchemy queries compatible with both PostgreSQL 15 and in-memory SQLite (used by `BackEnd/tests`). Avoid PostgreSQL-only SQL functions in unit-tested paths unless guarded.

## 3. Mandatory RBAC Permissions

1. Register any new restricted action in `BackEnd/app/modules/permissions/catalog.py` (`MODULES` tuple, format `module.action`).
2. Enforce it on the FastAPI route with `Depends(require_permission("module.action"))` from `app.modules.permissions.dependencies`.
3. If it adds a top-level routine visible in `/rotinas`, register it in `BackEnd/app/modules/routines/service.py`.
4. Hide unauthorized UI controls in React using `usePermissions()`, while always keeping the server-side `403` check.

## 4. Security & LGPD Checklist

- Never return or log `hashed_password`, reset tokens, `token_digest`, `email_digest`, `requester_digest`, raw client IPs, or `cpf` in list/admin endpoints.
- Public auth endpoints (`/auth/login*`, `/auth/password-reset/*`) must prevent account enumeration (uniform message for unknown or inactive accounts; send emails via `BackgroundTasks` to Mailpit/SMTP).
- All user-facing UI strings and FastAPI `HTTPException(detail=...)` messages must be written in Brazilian Portuguese (`pt-BR`).

## 5. Verification Steps

- **Back-end tests:** Run `unittest` in `BackEnd/tests` using in-memory SQLite.
- **Front-end checks:** Ensure ARIA labels/roles match Testing Library queries (`getByRole`, `getByLabelText`), then run `npm test`, `npm run lint`, and `npm run build` inside `FrontEnd/`.
