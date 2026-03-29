"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-02-12 19:30:00
"""

from __future__ import annotations

from pathlib import Path
import sys

from alembic import op

BASE_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = BASE_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from app.models.base import Base  # noqa: E402
from app import models  # noqa: F401,E402

# revision identifiers, used by Alembic.
revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
