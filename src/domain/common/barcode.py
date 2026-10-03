"""馆藏副本条码值对象（全局唯一，FR-008）。"""

from __future__ import annotations

from src.domain.common.errors import ValidationError


class Barcode:
    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        if not isinstance(value, str) or value.strip() == "":
            raise ValidationError("barcode must be a non-empty string")
        self._value = value.strip()

    @property
    def value(self) -> str:
        return self._value

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Barcode):
            return NotImplemented
        return self._value == other._value

    def __hash__(self) -> int:
        return hash(self._value)

    def __repr__(self) -> str:
        return f"Barcode({self._value!r})"

    def __str__(self) -> str:
        return self._value
