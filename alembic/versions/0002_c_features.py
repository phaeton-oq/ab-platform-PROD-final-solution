"""c features schema

Revision ID: 0002_c_features
Revises: 0001_initial
Create Date: 2026-02-22 00:00:00
"""

from __future__ import annotations

from sqlalchemy import inspect
import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "0002_c_features"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _has_table(table_name: str) -> bool:
    bind = op.get_bind()
    return inspect(bind).has_table(table_name)


def upgrade() -> None:
    if not _has_table("notification_rules"):
        op.create_table(
            "notification_rules",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("severity_min", sa.String(length=32), nullable=False),
            sa.Column("source_scope_type", sa.String(length=32), nullable=False),
            sa.Column("source_scope_id", sa.String(length=64), nullable=True),
            sa.Column("metric_key", sa.String(length=128), nullable=True),
            sa.Column("channel_type", sa.String(length=32), nullable=False),
            sa.Column("channel_target", sa.String(length=255), nullable=False),
            sa.Column("environment", sa.String(length=32), nullable=False),
            sa.Column("rate_limit_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("rate_limit_window_seconds", sa.Integer(), nullable=False, server_default="300"),
            sa.Column("dedup_window_seconds", sa.Integer(), nullable=False, server_default="300"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("template_json", sa.JSON(), nullable=False),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
        )
        op.create_index("ix_notification_rules_event_type", "notification_rules", ["event_type"])
        op.create_index(
            "ix_notification_rules_source_scope_id", "notification_rules", ["source_scope_id"]
        )

    if not _has_table("notification_deliveries"):
        op.create_table(
            "notification_deliveries",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_id", sa.String(length=36), nullable=True),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("severity", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("channel_type", sa.String(length=32), nullable=False),
            sa.Column("channel_target", sa.String(length=255), nullable=False),
            sa.Column("dedup_key", sa.String(length=255), nullable=False),
            sa.Column("experiment_id", sa.String(length=36), nullable=True),
            sa.Column("payload_json", sa.JSON(), nullable=False),
            sa.Column("error_text", sa.String(length=1000), nullable=True),
            sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["rule_id"], ["notification_rules.id"]),
            sa.ForeignKeyConstraint(["experiment_id"], ["experiments.id"]),
        )
        op.create_index(
            "ix_notification_deliveries_rule_id", "notification_deliveries", ["rule_id"]
        )
        op.create_index(
            "ix_notification_deliveries_event_type", "notification_deliveries", ["event_type"]
        )
        op.create_index("ix_notification_deliveries_status", "notification_deliveries", ["status"])
        op.create_index(
            "ix_notification_deliveries_dedup_key", "notification_deliveries", ["dedup_key"]
        )

    if not _has_table("learnings"):
        op.create_table(
            "learnings",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("experiment_id", sa.String(length=36), nullable=False),
            sa.Column("flag_key", sa.String(length=128), nullable=False),
            sa.Column("owner_id", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("hypothesis", sa.String(length=2000), nullable=False),
            sa.Column("primary_metric_key", sa.String(length=128), nullable=False),
            sa.Column("guardrail_keys_json", sa.JSON(), nullable=False),
            sa.Column("outcome", sa.String(length=32), nullable=False),
            sa.Column("action", sa.String(length=32), nullable=False),
            sa.Column("summary", sa.String(length=4000), nullable=False),
            sa.Column("tags_json", sa.JSON(), nullable=False),
            sa.Column("context_json", sa.JSON(), nullable=False),
            sa.Column("report_url", sa.String(length=1000), nullable=True),
            sa.Column("ticket_url", sa.String(length=1000), nullable=True),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("updated_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["experiment_id"], ["experiments.id"]),
            sa.ForeignKeyConstraint(["owner_id"], ["users.id"]),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.ForeignKeyConstraint(["updated_by"], ["users.id"]),
            sa.UniqueConstraint("experiment_id", name="uq_learnings_experiment"),
        )
        op.create_index("ix_learnings_experiment_id", "learnings", ["experiment_id"])
        op.create_index("ix_learnings_flag_key", "learnings", ["flag_key"])
        op.create_index("ix_learnings_owner_id", "learnings", ["owner_id"])

    if not _has_table("learning_revisions"):
        op.create_table(
            "learning_revisions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("learning_id", sa.String(length=36), nullable=False),
            sa.Column("revision", sa.Integer(), nullable=False),
            sa.Column("editor_id", sa.String(length=64), nullable=True),
            sa.Column("snapshot_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["learning_id"], ["learnings.id"]),
            sa.ForeignKeyConstraint(["editor_id"], ["users.id"]),
            sa.UniqueConstraint("learning_id", "revision", name="uq_learning_revision"),
        )
        op.create_index("ix_learning_revisions_learning_id", "learning_revisions", ["learning_id"])

    if not _has_table("autopilot_plans"):
        op.create_table(
            "autopilot_plans",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("experiment_id", sa.String(length=36), nullable=False),
            sa.Column("mode", sa.String(length=32), nullable=False),
            sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("steps_json", sa.JSON(), nullable=False),
            sa.Column("current_step_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("min_step_minutes", sa.Integer(), nullable=False, server_default="30"),
            sa.Column("min_exposures_total", sa.Integer(), nullable=False, server_default="100"),
            sa.Column("min_exposures_per_variant", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("max_error_rate", sa.Float(), nullable=False, server_default="0.10"),
            sa.Column("max_latency_avg", sa.Float(), nullable=False, server_default="1000"),
            sa.Column("safety_action", sa.String(length=32), nullable=False),
            sa.Column("last_evaluated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_transition_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["experiment_id"], ["experiments.id"]),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.UniqueConstraint("experiment_id", name="uq_autopilot_plan_experiment"),
        )
        op.create_index("ix_autopilot_plans_experiment_id", "autopilot_plans", ["experiment_id"])

    if not _has_table("autopilot_decision_logs"):
        op.create_table(
            "autopilot_decision_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("plan_id", sa.String(length=36), nullable=False),
            sa.Column("experiment_id", sa.String(length=36), nullable=False),
            sa.Column("decision_type", sa.String(length=64), nullable=False),
            sa.Column("from_step", sa.Integer(), nullable=True),
            sa.Column("to_step", sa.Integer(), nullable=True),
            sa.Column("reason", sa.String(length=500), nullable=False),
            sa.Column("metrics_json", sa.JSON(), nullable=False),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["plan_id"], ["autopilot_plans.id"]),
            sa.ForeignKeyConstraint(["experiment_id"], ["experiments.id"]),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
        )
        op.create_index(
            "ix_autopilot_decision_logs_plan_id", "autopilot_decision_logs", ["plan_id"]
        )
        op.create_index(
            "ix_autopilot_decision_logs_experiment_id",
            "autopilot_decision_logs",
            ["experiment_id"],
        )


def downgrade() -> None:
    for table_name in [
        "autopilot_decision_logs",
        "autopilot_plans",
        "learning_revisions",
        "learnings",
        "notification_deliveries",
        "notification_rules",
    ]:
        if _has_table(table_name):
            op.drop_table(table_name)
