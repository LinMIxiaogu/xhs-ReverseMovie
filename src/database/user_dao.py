"""
用户数据访问对象(DAO)
提供user表的CRUD操作
"""
import logging
from datetime import datetime
from typing import Optional, List, Tuple

from .connection import db_manager
from .models import (
    User,
    UserRegister,
    UserUpdate,
    UserQuery
)

logger = logging.getLogger(__name__)


class UserDAO:
    """用户数据访问对象"""

    def __init__(self):
        self.table_name = "user"
        self.columns = [
            "id", "username", "email", "password", "nickname",
            "phone", "avatar_url", "is_active", "last_login_time",
            "create_time", "update_time"
        ]

    async def create_user(self, user_data: UserRegister, password_hash: str, username: str) -> Optional[User]:
        """
        创建新用户
        
        Args:
            user_data: 用户注册数据
            password_hash: 密码哈希
            
        Returns:
            创建成功的用户对象，失败返回None
        """
        try:
            now = datetime.now()
            sql = f"""
            INSERT INTO {self.table_name} 
            (username, email, password, nickname, is_active, create_time, update_time)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """

            params = (
                username,
                user_data.email,
                password_hash,
                user_data.nickname,
                True,  # 默认激活
                now,
                now
            )

            async with db_manager.transaction() as conn:
                async with db_manager.get_cursor(conn) as cursor:
                    await cursor.execute(sql, params)
                    user_id = cursor.lastrowid

            logger.info(f"成功创建用户，ID: {user_id}")
            return await self.get_user_by_id(user_id)

        except Exception as e:
            logger.error(f"创建用户失败: {e}")
            raise

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据ID查询用户"""
        try:
            sql = f"""
            SELECT {', '.join(self.columns)}
            FROM {self.table_name}
            WHERE id = %s
            """

            row = await db_manager.execute_with_retry(sql, (user_id,), fetch_type="one")

            if row:
                user = User.from_db_row(row)
                logger.info(f"成功获取用户，ID: {user_id}")
                return user
            else:
                logger.warning(f"用户不存在，ID: {user_id}")
                return None

        except Exception as e:
            logger.error(f"根据ID查询用户失败: {e}")
            raise

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """根据用户名查询用户"""
        try:
            sql = f"""
            SELECT {', '.join(self.columns)}
            FROM {self.table_name}
            WHERE username = %s
            """

            row = await db_manager.execute_with_retry(sql, (username,), fetch_type="one")

            if row:
                user = User.from_db_row(row)
                logger.info(f"成功获取用户，用户名: {username}")
                return user
            else:
                logger.warning(f"用户不存在，用户名: {username}")
                return None

        except Exception as e:
            logger.error(f"根据用户名查询用户失败: {e}")
            raise

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """根据邮箱查询用户"""
        try:
            sql = f"""
            SELECT {', '.join(self.columns)}
            FROM {self.table_name}
            WHERE email = %s
            """

            row = await db_manager.execute_with_retry(sql, (email,), fetch_type="one")

            if row:
                user = User.from_db_row(row)
                logger.info(f"成功获取用户，邮箱: {email}")
                return user
            else:
                logger.warning(f"用户不存在，邮箱: {email}")
                return None

        except Exception as e:
            logger.error(f"根据邮箱查询用户失败: {e}")
            raise

    async def get_user_by_username_or_email(self, username_or_email: str) -> Optional[User]:
        """根据用户名或邮箱查询用户"""
        try:
            sql = f"""
            SELECT {', '.join(self.columns)}
            FROM {self.table_name}
            WHERE username = %s OR email = %s
            """

            row = await db_manager.execute_with_retry(sql, (username_or_email, username_or_email), fetch_type="one")

            if row:
                user = User.from_db_row(row)
                logger.info(f"成功获取用户，用户名或邮箱: {username_or_email}")
                return user
            else:
                logger.warning(f"用户不存在，用户名或邮箱: {username_or_email}")
                return None

        except Exception as e:
            logger.error(f"根据用户名或邮箱查询用户失败: {e}")
            raise

    async def update_user(self, user_id: int, update_data: UserUpdate) -> Optional[User]:
        """更新用户信息"""
        try:
            update_fields = []
            params = []

            update_dict = update_data.dict(exclude_unset=True)

            for field, value in update_dict.items():
                update_fields.append(f"{field} = %s")
                params.append(value)

            if not update_fields:
                logger.warning("没有需要更新的字段")
                return await self.get_user_by_id(user_id)

            # 添加更新时间
            update_fields.append("update_time = %s")
            params.append(datetime.now())

            # 添加WHERE条件
            params.append(user_id)

            sql = f"""
            UPDATE {self.table_name} 
            SET {', '.join(update_fields)}
            WHERE id = %s
            """

            async with db_manager.transaction() as conn:
                rows_affected = await db_manager.execute_with_retry(sql, tuple(params), connection=conn)

            if rows_affected > 0:
                logger.info(f"成功更新用户，ID: {user_id}")
                return await self.get_user_by_id(user_id)
            else:
                logger.warning(f"用户不存在或未更新，ID: {user_id}")
                return None

        except Exception as e:
            logger.error(f"更新用户失败: {e}")
            raise

    async def update_last_login_time(self, user_id: int) -> bool:
        """更新最后登录时间"""
        try:
            sql = f"""
            UPDATE {self.table_name} 
            SET last_login_time = %s, update_time = %s
            WHERE id = %s
            """

            now = datetime.now()
            params = (now, now, user_id)

            async with db_manager.transaction() as conn:
                rows_affected = await db_manager.execute_with_retry(sql, params, connection=conn)

            if rows_affected > 0:
                logger.info(f"成功更新用户最后登录时间，ID: {user_id}")
                return True
            else:
                logger.warning(f"用户不存在或未更新，ID: {user_id}")
                return False

        except Exception as e:
            logger.error(f"更新用户最后登录时间失败: {e}")
            raise

    async def query_users(self, query_params: UserQuery) -> Tuple[List[User], int]:
        """条件查询用户"""
        try:
            where_conditions = []
            params = []

            if query_params.username:
                where_conditions.append("username LIKE %s")
                params.append(f"%{query_params.username}%")

            if query_params.email:
                where_conditions.append("email LIKE %s")
                params.append(f"%{query_params.email}%")

            if query_params.is_active is not None:
                where_conditions.append("is_active = %s")
                params.append(query_params.is_active)

            where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""

            # 查询总数
            count_sql = f"SELECT COUNT(*) as total FROM {self.table_name}{where_clause}"
            count_result = await db_manager.execute_with_retry(count_sql, tuple(params), fetch_type="one")
            total_count = count_result.get('total', 0) if count_result else 0

            # 查询记录
            sql = f"""
            SELECT {', '.join(self.columns)}
            FROM {self.table_name}{where_clause}
            ORDER BY create_time DESC 
            LIMIT %s OFFSET %s
            """

            query_params_tuple = tuple(params) + (query_params.limit, query_params.offset)
            rows = await db_manager.execute_with_retry(sql, query_params_tuple, fetch_type="all")

            users = [User.from_db_row(row) for row in rows] if rows else []

            logger.info(f"条件查询返回 {len(users)} 个用户，总数: {total_count}")
            return users, total_count

        except Exception as e:
            logger.error(f"条件查询用户失败: {e}")
            raise

    async def check_username_exists(self, username: str) -> bool:
        """检查用户名是否存在"""
        try:
            sql = f"SELECT COUNT(*) as count FROM {self.table_name} WHERE username = %s"
            result = await db_manager.execute_with_retry(sql, (username,), fetch_type="one")
            return result.get('count', 0) > 0 if result else False
        except Exception as e:
            logger.error(f"检查用户名是否存在失败: {e}")
            raise

    async def check_email_exists(self, email: str) -> bool:
        """检查邮箱是否存在"""
        try:
            sql = f"SELECT COUNT(*) as count FROM {self.table_name} WHERE email = %s"
            result = await db_manager.execute_with_retry(sql, (email,), fetch_type="one")
            return result.get('count', 0) > 0 if result else False
        except Exception as e:
            logger.error(f"检查邮箱是否存在失败: {e}")
            raise


# 全局DAO实例
user_dao = UserDAO()
