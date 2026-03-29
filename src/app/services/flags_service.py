from __future__ import annotations

from app.core.errors import ConflictError, NotFoundError, ValidationFailure
from app.models.base import FlagValueType
from app.models.feature_flag import FeatureFlag
from app.repositories.flags_repo import FlagsRepo


class FlagsService:
    @staticmethod
    def _validate_default(value_type: FlagValueType, value: object) -> None:
        if value_type == FlagValueType.STRING and not isinstance(value, str):
            raise ValidationFailure("default_value must be string")
        if value_type == FlagValueType.NUMBER and not isinstance(value, (int, float)):
            raise ValidationFailure("default_value must be number")
        if value_type == FlagValueType.BOOL and not isinstance(value, bool):
            raise ValidationFailure("default_value must be bool")

    @staticmethod
    def create_flag(db, payload) -> FeatureFlag:
        if FlagsRepo.get_by_key(db, payload.key):
            raise ConflictError("flag key already exists", details={"key": payload.key})

        FlagsService._validate_default(payload.value_type, payload.default_value)

        row = FeatureFlag(
            key=payload.key,
            value_type=payload.value_type,
            default_value=payload.default_value,
            description=payload.description,
        )
        return FlagsRepo.create(db, row)

    @staticmethod
    def update_default(db, key: str, default_value: object) -> FeatureFlag:
        flag = FlagsRepo.get_by_key(db, key)
        if flag is None:
            raise NotFoundError("flag not found", details={"key": key})

        FlagsService._validate_default(flag.value_type, default_value)
        return FlagsRepo.update_default(db, flag, default_value)
