"""认证 Controller（T11）。

依据：`docs/api/T10-接口契约-v1.md` §2；specs/14-api-spec.md §1.2。

- POST /auth/login：账号 + 口令 → JWT，失败统一 401（不区分账号不存在/口令错误）；
- GET  /auth/me：按 Bearer token 返回当前身份（读者带 reader_id/card_*，供 /me 页）；
- POST /auth/logout：无服务端会话，返回 204（前端清 token 即可）。
Controller 不含业务判断：校验与签发在 ``AuthService``。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from src.api.dependencies import get_current_claims, get_session
from src.api.schemas.auth import LoginRequest, LoginView, MeView
from src.application.auth_service import AuthService
from src.infrastructure.security import TokenClaims

router = APIRouter(prefix="/api/v1/auth", tags=["认证"])


@router.post(
    "/login",
    status_code=200,
    response_model=LoginView,
    summary="登录",
    description="证号/工号 + 口令登录，成功返回 JWT（HS256，8 小时）。失败统一 401 UNAUTHORIZED。",
)
def login(
    payload: LoginRequest,
    session: Session = Depends(get_session),
) -> LoginView:
    result = AuthService(session).login(payload.account, payload.password)
    return LoginView(
        token=result.token,
        role=result.role,
        id=result.account_id,
        name=result.name,
    )


@router.get(
    "/me",
    response_model=MeView,
    summary="当前登录身份",
    description="按 Bearer token 返回身份；读者额外返回 reader_id、借阅证号与状态。",
)
def me(
    claims: TokenClaims = Depends(get_current_claims),
    session: Session = Depends(get_session),
) -> MeView:
    result = AuthService(session).me(claims)
    return MeView(
        id=result.account_id,
        role=result.role,
        name=result.name,
        account=result.account,
        staff_no=result.staff_no,
        reader_id=result.reader_id,
        reader_no=result.reader_no,
        reader_category=result.reader_category,
        card_no=result.card_no,
        card_status=result.card_status,
    )


@router.post(
    "/logout",
    status_code=204,
    response_model=None,
    summary="退出登录",
    description="JWT 无服务端会话，直接返回 204；前端清除本地 token 即可。",
)
def logout(claims: TokenClaims = Depends(get_current_claims)) -> Response:
    return Response(status_code=204)
