"""
简单的请求模型
"""
from typing import Optional

from pydantic import BaseModel


class VideoHandleRequest(BaseModel):
    """简单的视频请求模型"""
    # 空参数，可以根据需要添加字段
    pass


class VideoResponse(BaseModel):
    """简单的视频响应模型"""
    success: bool
    message: str
    file_name: Optional[str] = None
    file_size: Optional[int] = None
