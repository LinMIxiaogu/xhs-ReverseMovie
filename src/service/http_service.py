"""
HTTP服务类，专门处理网络请求
"""
import logging
from typing import Optional

import httpx

from ..app.request.asr_models import (
    ASRRequestBody, ASRHeader, ASRPayload, ASRAudio, ASRRequest
)
from ..app.response.asr_models import ASRResponse

# 配置日志
logger = logging.getLogger(__name__)


class HttpService:
    """HTTP服务类，专门处理网络请求"""

    def __init__(self):
        """初始化HTTP服务"""
        self.asr_url = "http://llm.video.api.corp.qunar.com/Audio/asr/textgenerate"
        self.default_timeout = 60.0
        self.default_headers = {"Content-Type": "application/json"}

    async def call_asr_api(self, audio_url: str) -> Optional[ASRResponse]:
        """
        调用ASR接口进行语音识别
        
        Args:
            audio_url: 音频文件URL
            
        Returns:
            ASRResponse: ASR识别结果，失败返回None
        """
        try:
            # 构建请求体
            request_body = ASRRequestBody(
                Header=ASRHeader(),
                Payload=ASRPayload(
                    audio=ASRAudio(
                        format="mp3",
                        url=audio_url
                    ),
                    request=ASRRequest()
                )
            )

            # 发送HTTP请求
            async with httpx.AsyncClient(timeout=self.default_timeout) as client:
                logger.info(f"调用ASR接口: {self.asr_url}")
                logger.info(f"音频URL: {audio_url}")

                response = await client.post(
                    self.asr_url,
                    json=request_body.model_dump(),
                    headers=self.default_headers
                )

                if response.status_code == 200:
                    response_data = response.json()

                    # 检查响应格式是否正确
                    if "Header" in response_data:
                        # 检查是否是错误响应
                        header = response_data.get("Header", {})
                        if header.get("Code", 0) != 0:
                            logger.error(
                                f"ASR API返回错误: Code={header.get('Code')}, Message={header.get('Message')}")
                            return None

                        # 检查是否包含必要字段
                        if "Payload" not in response_data or "QInfo" not in response_data:
                            logger.error(f"ASR API响应格式不完整，缺少必要字段: {response_data}")
                            return None

                        try:
                            asr_response = ASRResponse(**response_data)
                            logger.info("ASR识别成功")
                            logger.info(f"识别文本: {asr_response.Payload.Text}")
                            logger.info(
                                f"识别文本分段: {asr_response.Payload.OriMessage.flash_result.sentences}")
                            return asr_response
                        except Exception as e:
                            logger.error(f"解析ASR响应时发生错误: {str(e)}")
                            logger.error(f"响应数据: {response_data}")
                            return None
                    else:
                        logger.error(f"ASR API响应格式错误，缺少Header字段: {response_data}")
                        return None
                else:
                    logger.error(f"ASR接口调用失败: {response.status_code} - {response.text}")
                    return None

        except httpx.TimeoutException:
            logger.error("ASR接口调用超时")
            return None
        except Exception as e:
            logger.error(f"调用ASR接口时发生错误: {str(e)}")
            return None

    async def call_asr_api_with_custom_config(
            self,
            audio_url: str,
            asr_header: Optional[ASRHeader] = None,
            asr_request: Optional[ASRRequest] = None,
            timeout: Optional[float] = None
    ) -> Optional[ASRResponse]:
        """
        使用自定义配置调用ASR接口
        
        Args:
            audio_url: 音频文件URL
            asr_header: 自定义ASR请求头
            asr_request: 自定义ASR请求参数
            timeout: 自定义超时时间
            
        Returns:
            ASRResponse: ASR识别结果，失败返回None
        """
        try:
            # 使用默认值或自定义值
            header = asr_header or ASRHeader()
            request = asr_request or ASRRequest()
            request_timeout = timeout or self.default_timeout

            # 构建请求体
            request_body = ASRRequestBody(
                Header=header,
                Payload=ASRPayload(
                    audio=ASRAudio(
                        format="mp3",
                        url=audio_url
                    ),
                    request=request
                )
            )

            # 发送HTTP请求
            async with httpx.AsyncClient(timeout=request_timeout) as client:
                logger.info(f"调用ASR接口（自定义配置）: {self.asr_url}")
                logger.info(f"音频URL: {audio_url}")

                response = await client.post(
                    self.asr_url,
                    json=request_body.model_dump(),
                    headers=self.default_headers
                )

                if response.status_code == 200:
                    response_data = response.json()

                    # 检查响应格式是否正确
                    if "Header" in response_data:
                        # 检查是否是错误响应
                        header = response_data.get("Header", {})
                        if header.get("Code", 0) != 0:
                            logger.error(
                                f"ASR API返回错误: Code={header.get('Code')}, Message={header.get('Message')}")
                            return None

                        # 检查是否包含必要字段
                        if "Payload" not in response_data or "QInfo" not in response_data:
                            logger.error(f"ASR API响应格式不完整，缺少必要字段: {response_data}")
                            return None

                        try:
                            asr_response = ASRResponse(**response_data)
                            logger.info("ASR识别成功（自定义配置）")
                            logger.info(f"识别文本: {asr_response.Payload.Text}")
                            return asr_response
                        except Exception as e:
                            logger.error(f"解析ASR响应时发生错误: {str(e)}")
                            logger.error(f"响应数据: {response_data}")
                            return None
                    else:
                        logger.error(f"ASR API响应格式错误，缺少Header字段: {response_data}")
                        return None
                else:
                    logger.error(f"ASR接口调用失败: {response.status_code} - {response.text}")
                    return None

        except httpx.TimeoutException:
            logger.error("ASR接口调用超时")
            return None
        except Exception as e:
            logger.error(f"调用ASR接口时发生错误: {str(e)}")
            return None

    def set_asr_url(self, url: str) -> None:
        """
        设置ASR接口URL
        
        Args:
            url: 新的ASR接口URL
        """
        self.asr_url = url
        logger.info(f"ASR接口URL已更新: {url}")

    def set_default_timeout(self, timeout: float) -> None:
        """
        设置默认超时时间
        
        Args:
            timeout: 超时时间（秒）
        """
        self.default_timeout = timeout
        logger.info(f"默认超时时间已更新: {timeout}秒")

    def set_default_headers(self, headers: dict) -> None:
        """
        设置默认请求头
        
        Args:
            headers: 请求头字典
        """
        self.default_headers = headers
        logger.info(f"默认请求头已更新: {headers}")


# 创建HTTP服务实例
http_service = HttpService()
