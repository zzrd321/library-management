"""LibrarianRepository 抽象接口（领域层）。

偏离④（T-12）：T-03b 仅实现 9 个 Repository，未覆盖 Librarian；
但 specs/03-use-cases.md UC-004（添加图书管理员）与 specs/05-domain-model.md §3.18
明确需要按 staff_no 查重与持久化，属实现缺陷（同 T-09/T-11 先例）。
修正方向同 T-11 偏离①：缺接口即在领域层补抽象方法，不在 specs 修改。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.model.staff import Librarian


class LibrarianRepository(ABC):
    @abstractmethod
    def get_by_staff_no(self, staff_no: str) -> "Optional[Librarian]":
        """按工号查（仅未逻辑删除；UC-004 唯一性约束）。"""
        ...

    @abstractmethod
    def save(self, librarian: Librarian) -> Librarian:
        """新增或更新，返回持久化后的领域实体（含分配 id）。"""
        ...
