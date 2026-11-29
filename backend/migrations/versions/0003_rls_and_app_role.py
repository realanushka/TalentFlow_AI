"""row level security + restricted app role

Creates `talentflow_app`, the role the API connects as. It is NOT a superuser and
does NOT have BYPASSRLS, so the policies below always apply to it.

The API tells PostgreSQL who is asking, per transaction:
    SET LOCAL app.user_id    -- after the JWT is verified
    SET LOCAL app.user_email -- after the JWT is verified
    SET LOCAL app.org_id     -- after the membership check (TenantContext)

`users` is global (no organization_id) and has no RLS; it is only reached through
the repository layer.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-29
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "talentflow_app"


def upgrade() -> None:
    # 1. Restricted application role (created once per database cluster).
    op.execute(f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP_ROLE}') THEN
                CREATE ROLE {APP_ROLE} NOLOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
            END IF;
        END
        $$;
    """)

    # 2. Privileges. audit_logs is append-only for the app: no UPDATE or DELETE.
    op.execute(f"GRANT USAGE ON SCHEMA public TO {APP_ROLE}")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE "
        f"ON users, organizations, memberships, invitations TO {APP_ROLE}"
    )
    op.execute(f"GRANT SELECT, INSERT ON audit_logs TO {APP_ROLE}")
    # Tables created by future migrations get CRUD grants automatically.
    # Each of those migrations must still add its own RLS policy.
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {APP_ROLE}"
    )

    # 3. Helpers that read the per-transaction settings (NULL when unset).
    #    One statement per execute(): asyncpg cannot prepare multiple commands.
    for name, setting, returns, expr in (
        ("app_current_org", "app.org_id", "uuid", "NULLIF({s}, '')::uuid"),
        ("app_current_user", "app.user_id", "uuid", "NULLIF({s}, '')::uuid"),
        ("app_current_email", "app.user_email", "text", "lower(NULLIF({s}, ''))"),
    ):
        body = expr.format(s=f"current_setting('{setting}', true)")
        op.execute(
            f"CREATE OR REPLACE FUNCTION {name}() RETURNS {returns} "
            f"LANGUAGE sql STABLE AS $$ SELECT {body} $$"
        )

    # 4. Policies.
    for table in ("organizations", "memberships", "invitations", "audit_logs"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")

    # Memberships: rows of the active org, plus the user's own rows (needed to
    # build TenantContext and the /me organization list before an org is chosen).
    op.execute("""
        CREATE POLICY tenant_isolation ON memberships
        USING (organization_id = app_current_org() OR user_id = app_current_user())
        WITH CHECK (organization_id = app_current_org())
    """)

    # Invitations: the active org's invitations, plus invitations addressed to
    # the signed-in user's email (needed to accept one).
    op.execute("""
        CREATE POLICY tenant_isolation ON invitations
        USING (organization_id = app_current_org() OR lower(email) = app_current_email())
        WITH CHECK (organization_id = app_current_org())
    """)

    # Organizations: the active org, orgs the user belongs to, and orgs that
    # have a pending invitation for the user (to show the org name on the invite page).
    op.execute("""
        CREATE POLICY tenant_isolation ON organizations
        USING (
            id = app_current_org()
            OR EXISTS (
                SELECT 1 FROM memberships m
                WHERE m.organization_id = organizations.id
                  AND m.user_id = app_current_user()
            )
            OR EXISTS (
                SELECT 1 FROM invitations i
                WHERE i.organization_id = organizations.id
                  AND lower(i.email) = app_current_email()
                  AND i.accepted_at IS NULL AND i.revoked_at IS NULL
            )
        )
        WITH CHECK (id = app_current_org())
    """)

    # Standard policy, used by every org-owned table from now on.
    op.execute("""
        CREATE POLICY tenant_isolation ON audit_logs
        USING (organization_id = app_current_org())
        WITH CHECK (organization_id = app_current_org())
    """)


def downgrade() -> None:
    for table in ("audit_logs", "organizations", "invitations", "memberships"):
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    op.execute("DROP FUNCTION IF EXISTS app_current_org()")
    op.execute("DROP FUNCTION IF EXISTS app_current_user()")
    op.execute("DROP FUNCTION IF EXISTS app_current_email()")
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM {APP_ROLE}"
    )
    op.execute(f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {APP_ROLE}")
    op.execute(f"REVOKE USAGE ON SCHEMA public FROM {APP_ROLE}")
    # The role itself is kept: roles are cluster-wide and may be used elsewhere.
