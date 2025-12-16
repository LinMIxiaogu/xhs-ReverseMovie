"""
用户服务层
提供事务支持和业务逻辑封装
"""
import logging
from datetime import datetime
from typing import Optional, List, Tuple

from .connection import db_manager
from .models import (
    User,
    UserRegister,
    UserLogin,
    UserUpdate,
    UserQuery
)
from .user_dao import user_dao

logger = logging.getLogger(__name__)


class UserService:
    """用户服务类"""

    def __init__(self):
        self.dao = user_dao

    async def initialize(self) -> None:
        """初始化服务（初始化数据库连接池）"""
        await db_manager.initialize()
        logger.info("用户服务初始化完成")

    def _hash_password(self, password: str) -> str:
        """密码哈希"""
        import bcrypt
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def _verify_password(self, password: str, password_hash: str) -> bool:
        """验证密码"""
        import bcrypt
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

    async def _generate_unique_username(self, length: int = 10) -> str:
        import string, secrets
        alphabet = string.ascii_letters + string.digits
        for _ in range(100):
            candidate = ''.join(secrets.choice(alphabet) for _ in range(length))
            if not await self.dao.check_username_exists(candidate):
                return candidate
        raise ValueError("无法生成唯一用户名")

    async def register_user(self, user_data: UserRegister) -> Optional[User]:
        """
        用户注册
        
        Args:
            user_data: 用户注册数据
            
        Returns:
            创建的用户对象
        """
        try:
            username = await self._generate_unique_username(10)

            # 检查邮箱是否已存在
            if await self.dao.check_email_exists(user_data.email):
                raise ValueError(f"邮箱 '{user_data.email}' 已存在")

            # 哈希密码
            password_hash = self._hash_password(user_data.password)

            # 创建用户
            user = await self.dao.create_user(user_data, password_hash, username)
            logger.info(f"成功注册用户: {user.username}")
            return user

        except Exception as e:
            logger.error(f"用户注册失败: {e}")
            raise

    async def login_user(self, login_data: UserLogin) -> Optional[User]:
        """
        用户登录
        
        Args:
            login_data: 登录数据
            
        Returns:
            用户对象，登录失败返回None
        """
        try:
            # 根据用户名或邮箱查找用户
            user = await self.dao.get_user_by_username_or_email(login_data.username)

            if not user:
                logger.warning(f"用户不存在: {login_data.username}")
                return None

            # 检查用户是否激活
            if not user.is_active:
                logger.warning(f"用户已被禁用: {login_data.username}")
                return None

            # 验证密码
            if not self._verify_password(login_data.password, user.password):
                logger.warning(f"密码错误: {login_data.username}")
                return None

            # 更新最后登录时间
            await self.dao.update_last_login_time(user.id)

            logger.info(f"用户登录成功: {user.username}")
            return user

        except Exception as e:
            logger.error(f"用户登录失败: {e}")
            raise

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        根据ID获取用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            用户对象
        """
        try:
            return await self.dao.get_user_by_id(user_id)
        except Exception as e:
            logger.error(f"根据ID获取用户失败: {e}")
            raise

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """
        根据用户名获取用户
        
        Args:
            username: 用户名
            
        Returns:
            用户对象
        """
        try:
            return await self.dao.get_user_by_username(username)
        except Exception as e:
            logger.error(f"根据用户名获取用户失败: {e}")
            raise

    async def update_user(self, user_id: int, update_data: UserUpdate) -> Optional[User]:
        """
        更新用户信息
        
        Args:
            user_id: 用户ID
            update_data: 更新数据
            
        Returns:
            更新后的用户对象
        """
        try:
            return await self.dao.update_user(user_id, update_data)
        except Exception as e:
            logger.error(f"更新用户信息失败: {e}")
            raise

    async def query_users(self, query_params: UserQuery) -> Tuple[List[User], int]:
        """
        查询用户列表
        
        Args:
            query_params: 查询参数
            
        Returns:
            (用户列表, 总数量)
        """
        try:
            return await self.dao.query_users(query_params)
        except Exception as e:
            logger.error(f"查询用户列表失败: {e}")
            raise

    async def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        """
        修改密码
        
        Args:
            user_id: 用户ID
            old_password: 旧密码
            new_password: 新密码
            
        Returns:
            修改成功返回True
        """
        try:
            # 获取用户
            user = await self.dao.get_user_by_id(user_id)
            if not user:
                raise ValueError("用户不存在")

            # 验证旧密码
            if not self._verify_password(old_password, user.password):
                raise ValueError("旧密码错误")

            # 哈希新密码
            new_password_hash = self._hash_password(new_password)

            # 更新密码（这里需要添加一个更新密码的DAO方法）
            sql = "UPDATE user SET password = %s, update_time = %s WHERE id = %s"
            params = (new_password_hash, datetime.now(), user_id)

            async with db_manager.transaction() as conn:
                rows_affected = await db_manager.execute_with_retry(sql, params, connection=conn)

            if rows_affected > 0:
                logger.info(f"成功修改用户密码，ID: {user_id}")
                return True
            else:
                logger.warning(f"修改密码失败，ID: {user_id}")
                return False

        except Exception as e:
            logger.error(f"修改密码失败: {e}")
            raise

    async def close(self) -> None:
        """关闭服务"""
        await db_manager.close()
        logger.info("用户服务已关闭")


# 全局服务实例
user_service = UserService()
