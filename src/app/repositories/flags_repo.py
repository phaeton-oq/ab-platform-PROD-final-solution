from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.feature_flag import FeatureFlag


class FlagsRepo:
    @staticmethod
    def get_by_key(db: Session, key: str) -> FeatureFlag | None:
        stmt = select(FeatureFlag).where(FeatureFlag.key == key)
        return db.scalar(stmt)

    @staticmethod
    def list(db: Session, *, limit: int | None = None, offset: int = 0) -> list[FeatureFlag]:
        stmt = select(FeatureFlag).order_by(FeatureFlag.key.asc()).offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(db.scalars(stmt))

    @staticmethod
    def create(db: Session, flag: FeatureFlag) -> FeatureFlag:
        db.add(flag)
        db.flush()
        return flag

    @staticmethod
    def update_default(db: Session, flag: FeatureFlag, default_value: object) -> FeatureFlag:
        flag.default_value = default_value
        db.flush()
        return flag
