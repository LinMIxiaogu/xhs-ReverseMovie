"""
ASR服务响应相关的数据模型
"""
from typing import Optional, List

from pydantic import BaseModel


class ASRSentence(BaseModel):
    """ASR识别的句子"""
    text: str
    begin_time: int
    end_time: int
    channel_id: int


class ASRFlashResult(BaseModel):
    """ASR快速识别结果"""
    duration: int
    completed: bool
    sentences: List[ASRSentence]
    latency: int


class ASROriMessage(BaseModel):
    """ASR原始消息"""
    task_id: str
    result: str
    status: int
    message: str
    flash_result: ASRFlashResult


class ASRResponseHeader(BaseModel):
    """ASR响应头部"""
    Code: int
    Message: str


class ASRResponsePayload(BaseModel):
    """ASR响应载荷"""
    Status: str
    FailCode: int
    FailMessage: str
    Text: str
    OriMessage: ASROriMessage


class ASRQInfo(BaseModel):
    """ASR计费信息"""
    Consume: float
    Balance: float
    BillingMetric: str
    OriginalConsumption: str


class ASRResponse(BaseModel):
    """完整的ASR响应"""
    Header: ASRResponseHeader
    Payload: ASRResponsePayload
    QInfo: ASRQInfo


class KeyFrameActionDetails(BaseModel):
    """关键帧处理行动详情"""
    remove_subtitles: bool = False
    remove_watermark: bool = False
    search_and_replace_query: Optional[str] = None


class KeyFrameAnalysisResult(BaseModel):
    """关键帧分析结果"""
    status: str  # USE_AS_IS, PROCESS_REQUIRED, REPLACE, DISCARD
    attraction_name: Optional[str] = None
    reasoning: str
    action_details: KeyFrameActionDetails


class KeyFrame(BaseModel):
    """关键帧信息"""
    file_path: str  # 关键帧文件的完整本地路径
    timestamp_ms: int  # 时间戳（毫秒）
    time_position: str  # 时间位置（HH:MM:SS.mmm格式）
    frame_number: int  # 帧编号
    obs_url: Optional[str] = None  # OBS上传后的图片链接
    analysis_result: Optional[KeyFrameAnalysisResult] = None  # AI分析结果


class KeyFrameExtractionResult(BaseModel):
    """关键帧提取结果"""
    success: bool
    message: str
    output_directory: Optional[str] = None  # 输出目录路径
    key_frames: List[KeyFrame] = []  # 关键帧列表
    total_frames: int = 0  # 提取的关键帧总数
    processing_time_seconds: float = 0.0  # 处理时间（秒）
    uploaded_count: int = 0  # 成功上传到OBS的图片数量
    analyzed_count: int = 0  # 成功分析的关键帧数量
    error: Optional[str] = None


class VideoProcessResponse(BaseModel):
    """视频处理响应"""
    success: bool
    message: str
    audio_path: Optional[str] = None
    asr_result: Optional[ASRResponse] = None
    key_frame_result: Optional[KeyFrameExtractionResult] = None  # 关键帧提取结果
    error: Optional[str] = None
