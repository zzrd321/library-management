"""金额值对象（以「分」为最小单位存储，禁止浮点比较）。

依据：specs/05-domain-model.md §1 建模原则(4)、§4；specs/02-requirements.md BR-004(封顶)、BR-017(金额口径，两位小数)；
specs/14-api-spec.md §1.4(金额以分存储、对外元)。
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Union


class Money:
    """以「分」(int) 存储的固定精度金额，币种默认 CNY。

    禁止 float 参与任何金额运算；元↔分换算统一经 Decimal 完成（BR-017）。
    """

    __slots__ = ("_cents", "_currency")

    def __init__(self, cents: int, currency: str = "CNY") -> None:
        if not isinstance(cents, int) or isinstance(cents, bool):
            raise TypeError("cents must be an int")
        if cents != int(cents):
            raise ValueError("cents must be an integer number of fen")
        self._cents = int(cents)
        self._currency = currency

    # ---- 构造 ----
    @classmethod
    def from_yuan(cls, yuan: Union[Decimal, str, int]) -> "Money":
        """由「元」构造金额，使用 Decimal 避免浮点误差。"""
        dec = Decimal(str(yuan)) if not isinstance(yuan, Decimal) else yuan
        cents = int((dec * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return cls(cents)

    # ---- 读取 ----
    @property
    def cents(self) -> int:
        return self._cents

    @property
    def currency(self) -> str:
        return self._currency

    def as_yuan(self) -> Decimal:
        """返回「元」(Decimal，保留两位小数)。"""
        return (Decimal(self._cents) / 100).quantize(Decimal("0.01"))

    def capped(self, cap: "Money") -> "Money":
        """封顶：返回不超过 cap 的金额（BR-004）。"""
        if self._currency != cap._currency:
            raise ValueError("cannot cap across currencies")
        return Money(min(self._cents, cap._cents), self._currency)

    # ---- 运算 ----
    def __add__(self, other: "Money") -> "Money":
        if not isinstance(other, Money):
            return NotImplemented
        if self._currency != other._currency:
            raise ValueError("cannot add across currencies")
        return Money(self._cents + other._cents, self._currency)

    def __sub__(self, other: "Money") -> "Money":
        if not isinstance(other, Money):
            return NotImplemented
        if self._currency != other._currency:
            raise ValueError("cannot subtract across currencies")
        return Money(self._cents - other._cents, self._currency)

    def __mul__(self, other: int) -> "Money":
        if not isinstance(other, int) or isinstance(other, bool):
            raise TypeError("Money can only multiply by int")
        return Money(self._cents * other, self._currency)

    def __rmul__(self, other: int) -> "Money":
        return self.__mul__(other)

    # ---- 比较 ----
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return self._cents == other._cents and self._currency == other._currency

    def __ne__(self, other: object) -> bool:
        result = self.__eq__(other)
        if result is NotImplemented:
            return result
        return not result

    def __lt__(self, other: "Money") -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self._currency != other._currency:
            raise ValueError("cannot compare across currencies")
        return self._cents < other._cents

    def __le__(self, other: "Money") -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self._currency != other._currency:
            raise ValueError("cannot compare across currencies")
        return self._cents <= other._cents

    def __gt__(self, other: "Money") -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self._currency != other._currency:
            raise ValueError("cannot compare across currencies")
        return self._cents > other._cents

    def __ge__(self, other: "Money") -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self._currency != other._currency:
            raise ValueError("cannot compare across currencies")
        return self._cents >= other._cents

    def __hash__(self) -> int:
        return hash((self._cents, self._currency))

    def __repr__(self) -> str:
        return f"Money({self._cents} fen {self._currency})"
