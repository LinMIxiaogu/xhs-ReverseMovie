"""
用户相关API接口
"""
import logging
from typing import List, Dict, Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from src.database.models import UserUpdate, UserQuery
from src.database.user_service import user_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/user", tags=["user"])


class UserResponse(BaseModel):
    """用户响应模型"""
    success: bool
    message: str
    data: Dict[str, Any] = None


class UsersListResponse(BaseModel):
    """用户列表响应模型"""
    success: bool
    message: str
    data: List[Dict[str, Any]] = None
    total: int = 0
    page: int = 1
    page_size: int = 10


@router.get("/info/{username}", response_model=UserResponse)
async def get_user_info_by_username(username: str):
    """
    根据用户名获取用户信息（外露给前端使用）
    """
    try:
        user = await user_service.get_user_by_username(username)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )

        return UserResponse(
            success=True,
            message="获取用户信息成功",
            data=user.to_safe_dict()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取用户信息失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取用户信息失败"
        )


@router.get("/info/id/{user_id}", response_model=UserResponse)
async def get_user_info_by_id(user_id: int):
    """
    根据用户ID获取用户信息
    """
    try:
        user = await user_service.get_user_by_id(user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )

        return UserResponse(
            success=True,
            message="获取用户信息成功",
            data=user.to_safe_dict()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取用户信息失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取用户信息失败"
        )


@router.get("/list", response_model=UsersListResponse)
async def get_users_list(
        username: str = Query(None, description="用户名过滤"),
        email: str = Query(None, description="邮箱过滤"),
        is_active: bool = Query(None, description="是否激活过滤"),
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(10, ge=1, le=100, description="每页大小")
):
    """
    获取用户列表（支持分页和过滤）
    """
    try:
        query_params = UserQuery(
            username=username,
            email=email,
            is_active=is_active,
            limit=page_size,
            offset=(page - 1) * page_size
        )

        users, total = await user_service.query_users(query_params)

        users_data = [user.to_safe_dict() for user in users]

        return UsersListResponse(
            success=True,
            message="获取用户列表成功",
            data=users_data,
            total=total,
            page=page,
            page_size=page_size
        )

    except Exception as e:
        logger.error(f"获取用户列表失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取用户列表失败"
        )


@router.put("/update/{user_id}", response_model=UserResponse)
async def update_user_info(user_id: int, update_data: UserUpdate):
    """
    更新用户信息
    
    注意：实际应用中应该验证用户权限，只允许用户更新自己的信息
    """
    try:
        user = await user_service.update_user(user_id, update_data)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )

        return UserResponse(
            success=True,
            message="更新用户信息成功",
            data=user.to_safe_dict()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新用户信息失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新用户信息失败"
        )


@router.get("/search", response_model=UsersListResponse)
async def search_users(
        keyword: str = Query(..., description="搜索关键词（用户名或邮箱）"),
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(10, ge=1, le=100, description="每页大小")
):
    """
    搜索用户（根据用户名或邮箱模糊搜索）
    """
    try:
        query_params = UserQuery(
            username=keyword,
            email=keyword,
            limit=page_size,
            offset=(page - 1) * page_size
        )

        users, total = await user_service.query_users(query_params)

        users_data = [user.to_safe_dict() for user in users]

        return UsersListResponse(
            success=True,
            message="搜索用户成功",
            data=users_data,
            total=total,
            page=page,
            page_size=page_size
        )

    except Exception as e:
        logger.error(f"搜索用户失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="搜索用户失败"
        )


@router.get("/health")
async def user_health_check():
    """
    用户服务健康检查
    """
    return {"status": "ok", "service": "user"}
