"""
Authing 认证服务
"""
import requests
from typing import Tuple, Dict

# 全局变量配置
AUTHING_DOMAIN = "https://gpwwb0i5orrh-demo.authing.cn"
CLIENT_ID = "693964819fc7105b85df53bb"
CLIENT_SECRET = "635a09d7118b4271947f9f47cd604c2a"
GRANT_TYPE = "authorization_code"


def login_with_code(code: str) -> Tuple[bool, str]:
    """
    基于授权码进行登录验证
    
    参数:
        code: 授权码
        
    返回:
        (是否登录成功, access_token)
        - 如果登录失败，access_token 为空字符串
    """
    # 步骤1: 基于 code 获取 access_token
    token_url = f"{AUTHING_DOMAIN}/oidc/token"
    token_data = {
        'code': code,
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'grant_type': GRANT_TYPE
    }
    
    try:
        token_response = requests.post(
            token_url,
            data=token_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        token_response.raise_for_status()
        token_result = token_response.json()
        
        access_token = token_result.get('access_token', '')
        
        # 只有 access_token 不为空字符的时候才继续验证
        if not access_token:
            return False, ''
        
        # 步骤2: 基于 access_token 判断是否登录成功
        introspection_url = f"{AUTHING_DOMAIN}/oidc/token/introspection"
        introspection_data = {
            'client_id': CLIENT_ID,
            'client_secret': CLIENT_SECRET,
            'token': access_token,
            'strict': 'false'
        }
        
        introspection_response = requests.post(
            introspection_url,
            data=introspection_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        introspection_response.raise_for_status()
        introspection_result = introspection_response.json()
        
        # 只有当 active 为 true 的时候才算登录成功
        is_active = introspection_result.get('active', False)
        
        if is_active:
            return True, access_token
        else:
            return False, ''
            
    except Exception as e:
        # 发生任何异常都视为登录失败
        print(f"登录失败: {str(e)}")
        return False, ''


def get_user_info(access_token: str) -> Tuple[bool, Dict]:
    """
    基于 access_token 获取用户信息
    
    参数:
        access_token: 访问令牌
        
    返回:
        (是否成功, 用户信息字典)
        - 如果失败，返回空字典
        - 只有当 sub 不为空的时候才算成功
    """
    try:
        user_info_url = f"{AUTHING_DOMAIN}/oidc/me"
        params = {'access_token': access_token}
        
        response = requests.get(user_info_url, params=params)
        response.raise_for_status()
        raw_user_info = response.json()
        
        # 只有当 sub 不为空的时候才算成功
        sub = raw_user_info.get('sub', '')
        
        if sub:
            # 手动提取需要的字段
            user_info = {
                'sub': sub,  # 用户唯一标识ID
                'name': raw_user_info.get('name'),  # 用户姓名
                'nickname': raw_user_info.get('nickname'),  # 昵称
                'picture': raw_user_info.get('picture'),  # 头像URL
                'email': raw_user_info.get('email'),  # 邮箱地址
                'email_verified': raw_user_info.get('email_verified'),  # 邮箱是否已验证
                'phone_number': raw_user_info.get('phone_number'),  # 手机号码
                'phone_number_verified': raw_user_info.get('phone_number_verified'),  # 手机号是否已验证
                'gender': raw_user_info.get('gender'),  # 性别 (M/F/U)
                'updated_at': raw_user_info.get('updated_at'),  # 用户信息更新时间
            }
            return True, user_info
        else:
            return False, {}
            
    except Exception as e:
        # 发生任何异常都视为获取失败
        print(f"获取用户信息失败: {str(e)}")
        return False, {}

