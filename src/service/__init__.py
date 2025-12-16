"""服务模块，提供各种业务服务"""

from .http_service import HttpService, http_service
from .image_score import ImageScoreService, image_score_service
from .main_service import MainService, main_service
from .obs_service import OBSService, obs_service, ProgressCallback
# 导入模型类
from ..app.request.asr_models import (
    ASRHeader, ASRAudio, ASRRequest, ASRPayload, ASRRequestBody,
    VideoProcessRequest
)
from ..app.response.asr_models import (
    ASRSentence, ASRFlashResult, ASROriMessage, ASRResponseHeader,
    ASRResponsePayload, ASRQInfo, ASRResponse, VideoProcessResponse
)

__all__ = [
    # 服务类
    "MainService", "main_service",
    "HttpService", "http_service",
    "OBSService", "obs_service", "ProgressCallback",
    "ImageScoreService", "image_score_service",
    # 请求模型
    "ASRHeader", "ASRAudio", "ASRRequest", "ASRPayload", "ASRRequestBody",
    "VideoProcessRequest",
    # 响应模型
    "ASRSentence", "ASRFlashResult", "ASROriMessage", "ASRResponseHeader",
    "ASRResponsePayload", "ASRQInfo", "ASRResponse", "VideoProcessResponse"
]
