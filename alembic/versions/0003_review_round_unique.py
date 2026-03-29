"""ensure unique review per reviewer and round

Revision ID: 0003_review_round_unique
Revises: 0002_c_features
Create Date: 2026-02-23 00:00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0003_review_round_unique"
down_revision = "0002_c_features"
branch_labels = None
depends_on = None


def _has_unique(name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    unique_constraints = inspector.get_unique_constraints("experiment_reviews")
    return any(item.get("name") == name for item in unique_constraints)


def upgrade() -> None:
    if not _has_unique("uq_experiment_reviewer_round"):
        op.create_unique_constraint(
            "uq_experiment_reviewer_round",
            "experiment_reviews",
            ["experiment_id", "reviewer_id", "review_round"],
        )


def downgrade() -> None:
    if _has_unique("uq_experiment_reviewer_round"):
        op.drop_constraint(
            "uq_experiment_reviewer_round",
            "experiment_reviews",
            type_="unique",
        )
