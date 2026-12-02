"""AI features: parse cache on documents, embeddings, match results, interview kits

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-02

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ORG_TABLES = (
    "candidate_embeddings",
    "job_embeddings",
    "match_results",
    "interview_kits",
    "interview_questions",
)

DIMENSIONS = 768


def _base_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    ]


def _org_fk(table: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["organization_id"],
        ["organizations.id"],
        name=f"fk_{table}_organization_id_organizations",
        ondelete="CASCADE",
    )


def upgrade() -> None:
    # --- Parse cache on documents ----------------------------------------------------
    op.add_column("documents", sa.Column("ai_result_json", postgresql.JSONB(), nullable=True))
    op.add_column("documents", sa.Column("ai_prompt_version", sa.String(100), nullable=True))
    op.add_column("documents", sa.Column("ai_model_version", sa.String(100), nullable=True))

    # --- Embeddings ------------------------------------------------------------------
    for table, owner in (("candidate_embeddings", "candidates"), ("job_embeddings", "jobs")):
        op.create_table(
            table,
            *_base_columns(),
            sa.Column("owner_id", sa.UUID(), nullable=False),
            sa.Column("chunk_type", sa.String(30), nullable=False),
            sa.Column("content_hash", sa.String(64), nullable=False),
            sa.Column("model_version", sa.String(100), nullable=False),
            sa.Column("embedding", Vector(DIMENSIONS), nullable=False),
            _org_fk(table),
            sa.ForeignKeyConstraint(
                ["owner_id"],
                [f"{owner}.id"],
                name=f"fk_{table}_owner_id_{owner}",
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id", name=f"pk_{table}"),
            sa.UniqueConstraint("owner_id", "chunk_type", name=f"uq_{table}_owner_id"),
        )
        op.create_index(f"ix_{table}_organization_id", table, ["organization_id"])
        # No ANN (ivfflat/hnsw) index yet: matching compares one pair at a time.

    # --- Match results ---------------------------------------------------------------
    op.create_table(
        "match_results",
        *_base_columns(),
        sa.Column("application_id", sa.UUID(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("band", sa.String(20), nullable=False),
        sa.Column("components_json", postgresql.JSONB(), nullable=False),
        sa.Column("explanation_json", postgresql.JSONB(), nullable=False),
        sa.Column("scoring_version", sa.String(50), nullable=False),
        sa.Column("model_version", sa.String(100), nullable=True),
        sa.Column("prompt_version", sa.String(100), nullable=True),
        sa.Column("is_current", sa.Boolean(), nullable=False),
        _org_fk("match_results"),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["applications.id"],
            name="fk_match_results_application_id_applications",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_match_results"),
    )
    op.create_index("ix_match_results_organization_id", "match_results", ["organization_id"])
    op.create_index(
        "ix_match_results_app_current", "match_results", ["application_id", "is_current"]
    )

    # --- Interview kits & questions --------------------------------------------------
    op.create_table(
        "interview_kits",
        *_base_columns(),
        sa.Column("application_id", sa.UUID(), nullable=False),
        sa.Column("candidate_summary", sa.Text(), nullable=True),
        sa.Column("prompt_version", sa.String(100), nullable=True),
        sa.Column("model_version", sa.String(100), nullable=True),
        sa.Column("generated_by", sa.UUID(), nullable=True),
        _org_fk("interview_kits"),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["applications.id"],
            name="fk_interview_kits_application_id_applications",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["generated_by"],
            ["users.id"],
            name="fk_interview_kits_generated_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_interview_kits"),
        sa.UniqueConstraint("application_id", name="uq_interview_kits_application_id"),
    )
    op.create_index("ix_interview_kits_organization_id", "interview_kits", ["organization_id"])

    op.create_table(
        "interview_questions",
        *_base_columns(),
        sa.Column("application_id", sa.UUID(), nullable=False),
        sa.Column("competency", sa.String(100), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("follow_ups", postgresql.JSONB(), nullable=False),
        sa.Column("rationale", sa.String(500), nullable=True),
        sa.Column(
            "source",
            sa.Enum(
                "ai",
                "human",
                name="question_source",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("edited", sa.Boolean(), nullable=False),
        sa.Column("approved", sa.Boolean(), nullable=False),
        sa.Column("approved_by", sa.UUID(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        _org_fk("interview_questions"),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["applications.id"],
            name="fk_interview_questions_application_id_applications",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["approved_by"],
            ["users.id"],
            name="fk_interview_questions_approved_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_interview_questions"),
    )
    op.create_index(
        "ix_interview_questions_organization_id", "interview_questions", ["organization_id"]
    )
    op.create_index(
        "ix_interview_questions_app_position", "interview_questions", ["application_id", "position"]
    )

    # --- Row Level Security: the standard tenant policy on every new table -----------
    for table in ORG_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            "USING (organization_id = app_current_org()) "
            "WITH CHECK (organization_id = app_current_org())"
        )
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO talentflow_app")


def downgrade() -> None:
    for table in ORG_TABLES:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
    op.drop_table("interview_questions")
    op.drop_table("interview_kits")
    op.drop_table("match_results")
    op.drop_table("job_embeddings")
    op.drop_table("candidate_embeddings")
    op.drop_column("documents", "ai_model_version")
    op.drop_column("documents", "ai_prompt_version")
    op.drop_column("documents", "ai_result_json")
