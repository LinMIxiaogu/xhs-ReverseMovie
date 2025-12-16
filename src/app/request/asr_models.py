"""
ASR服务请求相关的数据模型
"""
from typing import Optional

from pydantic import BaseModel


class ASRHeader(BaseModel):
    """ASR请求头部信息"""
    key: str = "qunar-hr-hackathon2025-37-beta"
    apiType: str = "ALIYUN"
    appCode: str = "pf_have_head"
    project: str = "hackathon"
    traceID: str = "pf_have_head_1"
    password: str = "6pw85c"
    apiVersion: str = "v1"
    userIdentityInfo: str = "linyang.zhong"
    externalUserIdentityInfo: str = ""


class ASRAudio(BaseModel):
    """音频信息"""
    format: str = "mp3"
    url: str


class ASRRequest(BaseModel):
    """ASR请求参数"""
    model_name: str = "bigmodel"
    rate: int = 16000
    enable_itn: bool = True
    enable_channel_split: bool = True


class ASRPayload(BaseModel):
    """ASR请求载荷"""
    audio: ASRAudio
    request: ASRRequest


class ASRRequestBody(BaseModel):
    """完整的ASR请求体"""
    Header: ASRHeader
    Payload: ASRPayload


class VideoProcessRequest(BaseModel):
    """视频处理请求"""
    video_path: str
    output_audio_path: Optional[str] = None
