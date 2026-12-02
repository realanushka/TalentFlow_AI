"""Data retention: per-organization retention period and a safe purge scheduler

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-02

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # NULL = keep candidates until someone deletes them.
    op.add_column("organizations", sa.Column("retention_days", sa.Integer(), nullable=True))
    op.create_check_constraint(
        "ck_organizations_retention_days_range",
        "organizations",
        "retention_days IS NULL OR retention_days BETWEEN 30 AND 3650",
    )

    # The worker can't see other organizations (RLS), so, like claim_processing_job(),
    # this narrow SECURITY DEFINER function does exactly one thing: queue one
    # purge_retention job per organization that has a retention period and no purge
    # waiting. The purge itself then runs inside that organization under RLS.
    op.execute("""
        CREATE OR REPLACE FUNCTION enqueue_retention_purges()
        RETURNS integer
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            queued integer;
        BEGIN
            INSERT INTO processing_jobs
                (id, organization_id, type, payload, status, attempts, max_attempts, run_after)
            SELECT gen_random_uuid(), o.id, 'purge_retention', '{}'::jsonb, 'queued', 0, 3, now()
              FROM organizations o
             WHERE o.retention_days IS NOT NULL
               AND NOT EXISTS (
                   SELECT 1 FROM processing_jobs j
                    WHERE j.organization_id = o.id
                      AND j.type = 'purge_retention'
                      AND j.status IN ('queued', 'running'));
            GET DIAGNOSTICS queued = ROW_COUNT;
            RETURN queued;
        END
        $$
    """)
    op.execute("REVOKE ALL ON FUNCTION enqueue_retention_purges() FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION enqueue_retention_purges() TO talentflow_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS enqueue_retention_purges()")
    op.drop_constraint("ck_organizations_retention_days_range", "organizations", type_="check")
    op.drop_column("organizations", "retention_days")
