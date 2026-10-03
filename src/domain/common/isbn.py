"""ISBN 值对象（标题编目用，可空，论文类可空，C10）。"""

from __future__ import annotations


class ISBN:
    __slots__ = ("_value",)

    def __init__(self, value: str | None) -> None:
        if value is None:
            self._value: str | None = None
        else:
            stripped = value.strip()
            self._value = stripped if stripped != "" else None

    @property
    def value(self) -> str | None:
        return self._value

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ISBN):
            return NotImplemented
        return self._value == other._value

    def __hash__(self) -> int:
        return hash(self._value)

    def __repr__(self) -> str:
        return f"ISBN({self._value!r})"

    def __str__(self) -> str:
        return self._value if self._value is not None else ""
