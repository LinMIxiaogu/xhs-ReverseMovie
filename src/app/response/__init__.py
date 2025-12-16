"""
响应模型模块
"""
from .asr_models import (
    ASRSentence, ASRFlashResult, ASROriMessage, ASRResponseHeader,
    ASRResponsePayload, ASRQInfo, ASRResponse, VideoProcessResponse
)

__all__ = [
    'ASRSentence',
    'ASRFlashResult',
    'ASROriMessage',
    'ASRResponseHeader',
    'ASRResponsePayload',
    'ASRQInfo',
    'ASRResponse',
    'VideoProcessResponse'
]
