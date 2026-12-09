"""规则维护 Controller（UC-016，FR-015/FR-016）。

依据：specs/14-api-spec.md §2.11。Controller 仅做 DTO 组装 + 元→分转换（Money.from_yuan）
+ 调用 PolicyService + 序列化；角色校验在应用服务层（BR-016 / NFR-003），
本处 require_role 仅快速失败守卫。金额元→分转换只在本文件发生（验收约束 H.5）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.dependencies import get_clock, get_session, require_role
from src.api.schemas.policy import (
    BorrowPolicyView,
    FineRuleView,
    SaveBorrowPolicyRequest,
    SaveFineRuleRequest,
)
from src.application.policy_service import PolicyService
from src.domain.common.enums import ItemType, ReaderCategory, Role
from src.domain.common.money import Money
from src.infrastructure.clock import Clock

router = APIRouter(prefix="/api/v1/policies", tags=["规则维护"])


@router.get(
    "/borrow-rules",
    response_model=list[BorrowPolicyView],
    summary="查询借阅规则",
    description="返回 5 类读者的借阅规则（最大册数与借阅天数），不分页。",
)
def list_borrow_policies(
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> list[BorrowPolicyView]:
    service = PolicyService(session, clock)
    return [
        BorrowPolicyView(
            category=policy.category,
            max_books=policy.max_books,
            loan_days=policy.loan_days,
            updated_at=policy.updated_at.isoformat() if policy.updated_at else None,
        )
        for policy in service.list_borrow_policies(operator[1])
    ]


@router.get(
    "/fine-rules",
    response_model=list[FineRuleView],
    summary="查询罚款规则",
    description="返回 5 类借出物类型的日单价与封顶金额（元），不分页。",
)
def list_fine_rules(
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> list[FineRuleView]:
    service = PolicyService(session, clock)
    return [
        FineRuleView(
            item_type=rule.item_type,
            daily_rate=float(rule.daily_rate.as_yuan()),
            cap=float(rule.cap.as_yuan()),
            updated_at=rule.updated_at.isoformat() if rule.updated_at else None,
        )
        for rule in service.list_fine_rules(operator[1])
    ]


@router.put(
    "/borrow-rules",
    status_code=200,
    response_model=BorrowPolicyView,
    summary="维护借阅规则",
    description="仅系统管理员。按读者类别设置最大借阅册数与借阅天数。",
)
def save_borrow_policy(
    payload: SaveBorrowPolicyRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> BorrowPolicyView:
    operator_id, operator_role = operator
    service = PolicyService(session, clock)
    policy = service.save_borrow_policy(
        operator_id,
        operator_role,
        ReaderCategory(payload.category),
        payload.max_books,
        payload.loan_days,
    )
    return BorrowPolicyView(
        category=policy.category,
        max_books=policy.max_books,
        loan_days=policy.loan_days,
        updated_at=policy.updated_at.isoformat() if policy.updated_at else None,
    )


@router.put(
    "/fine-rules",
    status_code=200,
    response_model=FineRuleView,
    summary="维护罚款规则",
    description="仅系统管理员。按借出物类型设置日单价与封顶金额（请求以「元」为单位）。",
)
def save_fine_rule(
    payload: SaveFineRuleRequest,
    operator: tuple[int, Role] = Depends(require_role(Role.SYSTEM_ADMIN)),
    session: Session = Depends(get_session),
    clock: Clock = Depends(get_clock),
) -> FineRuleView:
    operator_id, operator_role = operator
    # 元→分转换仅在 Controller 层（金额以分存储、对外元；BR-017 / 14-api-spec §1.4）
    daily_rate_cents = Money.from_yuan(payload.daily_rate).cents
    cap_cents = Money.from_yuan(payload.cap).cents if payload.cap is not None else 5000
    service = PolicyService(session, clock)
    rule = service.save_fine_rule(
        operator_id,
        operator_role,
        ItemType(payload.item_type),
        daily_rate_cents,
        cap_cents,
    )
    return FineRuleView(
        item_type=rule.item_type,
        daily_rate=float(rule.daily_rate.as_yuan()),
        cap=float(rule.cap.as_yuan()),
        updated_at=rule.updated_at.isoformat() if rule.updated_at else None,
    )
