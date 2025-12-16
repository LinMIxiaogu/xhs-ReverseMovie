"""请求模型模块"""
from .asr_models import (
    ASRHeader, ASRAudio, ASRRequest, ASRPayload,
    ASRRequestBody, VideoProcessRequest
)
from .request import VideoHandleRequest, VideoResponse

"""
请求模型包
"""
__all__ = [
    'VideoHandleRequest',
    'VideoResponse',
    'ASRHeader',
    'ASRAudio',
    'ASRRequest',
    'ASRPayload',
    'ASRRequestBody',
    'VideoProcessRequest'
]
