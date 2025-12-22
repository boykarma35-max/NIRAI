"""Create video generation schema

Revision ID: 20251222_0001
Revises: 
Create Date: 2025-12-22

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20251222_0001"
down_revision = None
branch_labels = None
depends_on = None


SYSTEM_USER_ID = "00000000-0000-0000-0000-000000000000"


def upgrade() -> None:
    job_type_enum = sa.Enum(
        "image_to_video",
        "text_to_video",
        "image_generation",
        "batch_job",
        name="job_type",
    )
    job_status_enum = sa.Enum(
        "pending",
        "processing",
        "completed",
        "failed",
        "cancelled",
        "timeout",
        name="job_status",
    )
    job_priority_enum = sa.Enum(
        "low",
        "medium",
        "high",
        "critical",
        name="job_priority",
    )

    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("username", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.UniqueConstraint("username", name="uq_users_username"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "model_configs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("model_name", sa.String(length=200), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False),
        sa.Column("parameters", sa.JSON(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "temperature >= 0.0 AND temperature <= 2.0",
            name="ck_model_configs_temperature_range",
        ),
        sa.UniqueConstraint("model_name", name="uq_model_configs_model_name"),
    )
    op.create_index("ix_model_configs_model_name", "model_configs", ["model_name"], unique=True)

    op.create_table(
        "batch_jobs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("status", job_status_enum, nullable=False, server_default="pending"),
        sa.Column("priority", job_priority_enum, nullable=False, server_default="medium"),
        sa.Column("job_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("webhook_url", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "file_uploads",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("original_filename", sa.String(length=500), nullable=False),
        sa.Column("file_path", sa.String(length=1000), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("uploaded_by", sa.String(length=100), nullable=True),
    )

    op.create_table(
        "generation_jobs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("job_type", job_type_enum, nullable=False),
        sa.Column("status", job_status_enum, nullable=False, server_default="pending"),
        sa.Column("input_data", sa.JSON(), nullable=True),
        sa.Column("output_path", sa.String(length=1000), nullable=True),
        sa.Column("priority", job_priority_enum, nullable=False, server_default="medium"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_retries", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("prompt", sa.Text(), nullable=True),
        sa.Column("file_id", sa.String(length=36), nullable=True),
        sa.Column("motion_intensity", sa.Float(), nullable=True),
        sa.Column("duration", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("fps", sa.Integer(), nullable=False, server_default="24"),
        sa.Column("style", sa.String(length=100), nullable=True),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("result_id", sa.String(length=36), nullable=True),
        sa.Column("webhook_url", sa.String(length=500), nullable=True),
        sa.Column("webhook_secret", sa.String(length=100), nullable=True),
        sa.Column("batch_id", sa.String(length=36), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("error_details", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["batch_id"], ["batch_jobs.id"]),
    )

    op.create_index("ix_generation_jobs_user_id", "generation_jobs", ["user_id"])
    op.create_index("ix_generation_jobs_status", "generation_jobs", ["status"])

    op.create_table(
        "generated_videos",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("job_id", sa.String(length=36), nullable=False),
        sa.Column("file_path", sa.String(length=1000), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=True),
        sa.Column("duration", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["job_id"], ["generation_jobs.id"], ondelete="CASCADE"),
    )

    op.create_index("ix_generated_videos_job_id", "generated_videos", ["job_id"])

    # Seed minimal data
    users_table = sa.table(
        "users",
        sa.column("id", sa.String),
        sa.column("username", sa.String),
        sa.column("email", sa.String),
    )
    op.bulk_insert(
        users_table,
        [
            {
                "id": SYSTEM_USER_ID,
                "username": "system",
                "email": "system@localhost",
            }
        ],
    )

    model_configs_table = sa.table(
        "model_configs",
        sa.column("model_name", sa.String),
        sa.column("temperature", sa.Float),
        sa.column("parameters", sa.JSON),
    )
    op.bulk_insert(
        model_configs_table,
        [
            {
                "model_name": "default",
                "temperature": 0.8,
                "parameters": {"preset": "creative"},
            }
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_generated_videos_job_id", table_name="generated_videos")
    op.drop_table("generated_videos")

    op.drop_index("ix_generation_jobs_status", table_name="generation_jobs")
    op.drop_index("ix_generation_jobs_user_id", table_name="generation_jobs")
    op.drop_table("generation_jobs")

    op.drop_table("file_uploads")
    op.drop_table("batch_jobs")

    op.drop_index("ix_model_configs_model_name", table_name="model_configs")
    op.drop_table("model_configs")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")

    job_type_enum = sa.Enum(
        "image_to_video",
        "text_to_video",
        "image_generation",
        "batch_job",
        name="job_type",
    )
    job_status_enum = sa.Enum(
        "pending",
        "processing",
        "completed",
        "failed",
        "cancelled",
        "timeout",
        name="job_status",
    )
    job_priority_enum = sa.Enum(
        "low",
        "medium",
        "high",
        "critical",
        name="job_priority",
    )

    bind = op.get_bind()
    job_type_enum.drop(bind, checkfirst=True)
    job_status_enum.drop(bind, checkfirst=True)
    job_priority_enum.drop(bind, checkfirst=True)
