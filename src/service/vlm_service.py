import asyncio
import base64
import json
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple

import json_repair
from langchain_core.messages import HumanMessage, SystemMessage

from ..app.response.asr_models import KeyFrameAnalysisResult, KeyFrameActionDetails
from ..graph.llm.openrouter import create_llm_by_biz
from ..prompts.template import get_prompt_template_local

logger = logging.getLogger(__name__)


class TokenUsage:
    """Token使用信息"""

    def __init__(self, input_tokens: int = 0, output_tokens: int = 0, total_tokens: int = 0, model_name: str = ""):
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.total_tokens = total_tokens
        self.model_name = model_name


class VLMService:
    """视觉语言模型服务，基于业务名称调用模型"""

    def __init__(self, default_biz_name: str = "vlm_service"):
        self.default_biz_name = default_biz_name

    def _encode_image_to_base64(self, image_path: str) -> str:
        """将图片编码为base64字符串"""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def _get_image_mime_type(self, image_path: str) -> str:
        """根据文件扩展名获取MIME类型"""
        suffix = Path(image_path).suffix.lower()
        mime_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.webp': 'image/webp'
        }
        return mime_types.get(suffix, 'image/jpeg')

    def _create_multimodal_message(self, text: str, image_urls: List[str]) -> HumanMessage:
        """创建包含文本和图片的多模态消息"""
        content = [{"type": "text", "text": text}]

        for image_url in image_urls:
            if image_url.startswith('http'):
                # 网络图片URL
                content.append({
                    "type": "image_url",
                    "image_url": {"url": image_url}
                })
            else:
                # 本地图片文件
                if os.path.exists(image_url):
                    base64_image = self._encode_image_to_base64(image_url)
                    mime_type = self._get_image_mime_type(image_url)
                    content.append({
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{base64_image}"}
                    })
                else:
                    logger.warning(f"图片文件不存在: {image_url}")

        return HumanMessage(content=content)

    async def call_llm_with_messages(self, biz_name: str, messages: List[Dict],
                                     global_user_message: Optional[str] = None) -> Tuple[str, TokenUsage]:
        """使用业务名称调用LLM，支持显式传入全局用户消息

        Args:
            biz_name: 业务名称，用于获取对应的模型配置
            messages: 消息列表
            global_user_message: 可选的全局用户消息

        Returns:
            Tuple[str, TokenUsage]: (响应内容, token使用信息)
        """
        try:
            # 显式追加全局用户消息（若提供）
            if global_user_message:
                messages = list(messages) if not isinstance(messages, list) else messages
                messages.append(HumanMessage(content=str(global_user_message)))

            # 使用业务名称创建LLM实例
            llm = create_llm_by_biz(biz_name)
            response = await llm.ainvoke(messages)

            # 提取token使用信息
            token_usage = TokenUsage(model_name=biz_name)
            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                usage = response.usage_metadata
                token_usage.input_tokens = usage.get('input_tokens', 0)
                token_usage.output_tokens = usage.get('output_tokens', 0)
                token_usage.total_tokens = usage.get('total_tokens', 0)
                logger.info(
                    f"Token使用: biz={biz_name}, input={token_usage.input_tokens}, output={token_usage.output_tokens}, total={token_usage.total_tokens}")
            elif hasattr(response, 'response_metadata') and response.response_metadata:
                # 兼容其他格式
                usage = response.response_metadata.get('token_usage', {})
                token_usage.input_tokens = usage.get('prompt_tokens', 0)
                token_usage.output_tokens = usage.get('completion_tokens', 0)
                token_usage.total_tokens = usage.get('total_tokens', 0)

            return response.content, token_usage
        except Exception as e:
            logger.error(f"LLM调用失败: {str(e)}")
            raise

    async def score_xhs_post(self, biz_name: str, post_content: str, image_urls: List[str],
                             global_user_message: Optional[str] = None) -> Tuple[Dict[str, Any], TokenUsage]:
        """
        对小红书帖子进行VLM评分

        Args:
            biz_name: 业务名称，用于获取对应的模型配置
            post_content: 帖子文本内容
            image_urls: 图片URL列表
            global_user_message: 可选的全局用户消息

        Returns:
            Tuple[Dict, TokenUsage]: (评分结果, token使用信息)
        """
        try:
            # 获取评分提示词模板
            prompt_template = get_prompt_template_local("xhs_post_scoring")

            # 创建系统消息（包含提示词）
            system_message = SystemMessage(content=prompt_template)

            # 创建用户消息（包含帖子内容和图片）
            img_count = len(image_urls or [])
            user_text = (
                "【小红书帖子文案 (POST_CONTENT)】\n"
                f"{post_content}\n\n"
                "【帖子图片 (POST_IMAGES)】\n"
                f"本次评分共提供 {img_count} 张图片，已随消息附加，按发送顺序供你分析。"
            )
            user_message = self._create_multimodal_message(user_text, image_urls or [])

            # 调用LLM
            response_content, token_usage = await self.call_llm_with_messages(
                biz_name,
                [system_message, user_message],
                global_user_message=global_user_message
            )

            # 解析JSON响应
            try:
                result = json_repair.loads(response_content)
                logger.info(f"VLM评分完成，总分: {result.get('overall_score', 'N/A')}")
                return result, token_usage
            except json.JSONDecodeError as e:
                logger.error(f"解析VLM响应JSON失败: {str(e)}")
                return {"error": "JSON解析失败", "raw_response": response_content}, token_usage

        except Exception as e:
            logger.exception(f"VLM评分失败: {str(e)}")
            return {"error": str(e)}, TokenUsage()

    async def analyze_keyframe(self, biz_name: str, image_path: str, asr_text: str,
                               global_user_message: Optional[str] = None) -> Optional[
        KeyFrameAnalysisResult]:
        """
        分析关键帧图片
        
        Args:
            biz_name: 业务名称，用于获取对应的模型配置
            image_path: 关键帧图片路径
            asr_text: 音频转录文字
            global_user_message: 可选的全局用户消息
            
        Returns:
            KeyFrameAnalysisResult: 分析结果，失败返回None
        """
        try:
            # 检查图片文件是否存在
            if not os.path.exists(image_path):
                logger.error(f"图片文件不存在: {image_path}")
                return None

            # 获取提示词模板
            prompt_template = get_prompt_template_local("key_frame_check")

            # 创建系统消息（包含提示词）
            system_message = SystemMessage(content=prompt_template)

            # 创建用户消息（包含音频转录文字和图片）
            user_message = self._create_multimodal_message(
                f"**音频转录文字:** {asr_text}",
                [image_path]
            )

            logger.info(f"开始分析关键帧: {image_path}")

            # 调用LLM
            content, _ = await self.call_llm_with_messages(
                biz_name,
                [system_message, user_message],
                global_user_message=global_user_message
            )

            logger.info(f"VLM响应: {content}")

            # 解析JSON响应
            try:
                result_data = json_repair.loads(content)

                # 创建ActionDetails对象
                action_details = KeyFrameActionDetails(
                    remove_subtitles=result_data.get("action_details", {}).get("remove_subtitles",
                                                                               False),
                    remove_watermark=result_data.get("action_details", {}).get("remove_watermark",
                                                                               False),
                    search_and_replace_query=result_data.get("action_details", {}).get(
                        "search_and_replace_query")
                )

                # 创建分析结果对象
                analysis_result = KeyFrameAnalysisResult(
                    status=result_data.get("status", "DISCARD"),
                    attraction_name=result_data.get("attraction_name"),
                    reasoning=result_data.get("reasoning", ""),
                    action_details=action_details
                )

                logger.info(f"关键帧分析完成: {image_path} -> {analysis_result.status}")
                return analysis_result

            except json.JSONDecodeError as e:
                logger.error(f"解析VLM响应JSON失败: {str(e)}, 响应内容: {content}")
                return None

        except Exception as e:
            logger.error(f"关键帧分析失败: {image_path}, 错误: {str(e)}")
            return None

    async def analyze_keyframes_batch(self, biz_name: str, keyframes_data: list, asr_text: str,
                                      max_concurrent: int = 5,
                                      global_user_message: Optional[str] = None) -> Dict[str, KeyFrameAnalysisResult]:
        """
        批量分析关键帧
        
        Args:
            biz_name: 业务名称，用于获取对应的模型配置
            keyframes_data: 关键帧数据列表，每个元素包含图片路径等信息
            asr_text: 音频转录文字
            max_concurrent: 最大并发数
            global_user_message: 可选的全局用户消息
            
        Returns:
            Dict[str, KeyFrameAnalysisResult]: 分析结果字典，键为图片路径
        """
        results = {}

        # 创建信号量控制并发数
        semaphore = asyncio.Semaphore(max_concurrent)

        async def analyze_single(image_path: str) -> tuple:
            async with semaphore:
                result = await self.analyze_keyframe(biz_name, image_path, asr_text,
                                                     global_user_message=global_user_message)
                return image_path, result

        # 创建任务列表
        tasks = []
        for keyframe_data in keyframes_data:
            if isinstance(keyframe_data, dict):
                image_path = keyframe_data.get("file_path")
            else:
                image_path = keyframe_data.file_path

            if image_path:
                tasks.append(analyze_single(image_path))

        logger.info(f"开始批量分析 {len(tasks)} 个关键帧，最大并发数: {max_concurrent}")

        # 执行所有任务
        task_results = await asyncio.gather(*tasks, return_exceptions=True)

        # 处理结果
        for task_result in task_results:
            if isinstance(task_result, Exception):
                logger.error(f"批量分析任务异常: {str(task_result)}")
                continue

            image_path, result = task_result
            if result is not None:
                results[image_path] = result

        logger.info(f"批量分析完成，成功分析 {len(results)} 个关键帧")
        return results


# 创建全局VLM服务实例
vlm_service = VLMService(default_biz_name="vlm_service")
