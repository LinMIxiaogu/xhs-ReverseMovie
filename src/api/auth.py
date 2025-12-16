"""
认证相关API接口
"""
import logging
from typing import Dict, Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from src.database.models import UserRegister, UserLogin
from src.database.user_service import user_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])


class AuthResponse(BaseModel):
    """认证响应模型"""
    success: bool
    message: str
    data: Dict[str, Any] = None


class LoginResponse(BaseModel):
    """登录响应模型"""
    success: bool
    message: str
    data: Dict[str, Any] = None
    token: str = None  # 如果需要JWT token的话


@router.post("/register", response_model=AuthResponse)
async def register(user_data: UserRegister):
    """
    用户注册
    """
    try:
        # 注册用户
        user = await user_service.register_user(user_data)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="注册失败"
            )

        return AuthResponse(
            success=True,
            message="注册成功",
            data=user.to_safe_dict()
        )

    except ValueError as e:
        # 业务逻辑错误（如用户名已存在）
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"用户注册失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="注册失败，请稍后重试"
        )


@router.post("/login", response_model=LoginResponse)
async def login(login_data: UserLogin):
    """
    用户登录
    """
    try:
        # 用户登录
        user = await user_service.login_user(login_data)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误"
            )

        # 这里可以生成JWT token
        # token = generate_jwt_token(user.id)

        return LoginResponse(
            success=True,
            message="登录成功",
            data=user.to_safe_dict(),
            # token=token  # 如果使用JWT的话
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"用户登录失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="登录失败，请稍后重试"
        )


class ChangePasswordRequest(BaseModel):
    """修改密码请求模型"""
    old_password: str
    new_password: str


@router.post("/change-password", response_model=AuthResponse)
async def change_password(
        user_id: int,
        password_data: ChangePasswordRequest
):
    """
    修改密码
    
    注意：这里简化了用户身份验证，实际应用中应该从JWT token中获取用户ID
    """
    try:
        success = await user_service.change_password(
            user_id=user_id,
            old_password=password_data.old_password,
            new_password=password_data.new_password
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="修改密码失败"
            )

        return AuthResponse(
            success=True,
            message="密码修改成功"
        )

    except ValueError as e:
        # 业务逻辑错误（如旧密码错误）
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"修改密码失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="修改密码失败，请稍后重试"
        )


@router.get("/health")
async def auth_health_check():
    """
    认证服务健康检查
    """
    return {"status": "ok", "service": "auth"}
