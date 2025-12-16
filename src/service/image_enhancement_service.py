"""
图像增强服务
使用 OpenRouter 调用图像增强模型，保存到本地后上传到 OBS
"""
import asyncio
import base64
import logging
import os
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional

from src.graph.llm.openrouter import create_llm_by_biz
from src.prompts.template import get_prompt_template_local
from src.service.obs_service import obs_service

logger = logging.getLogger(__name__)


class ImageEnhancementService:
    """图像增强服务类，使用 OpenRouter 调用图像增强"""

    def __init__(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix='image_enhancement_'))
        self.temp_dir.mkdir(exist_ok=True)

    async def enhance_image_with_openrouter(self, image_url: str, prompt: str) -> Optional[str]:
        """
        使用 OpenRouter 增强图片
        
        Args:
            image_url: 外网图片URL
            prompt: 增强提示词
            
        Returns:
            str: 增强后的图片base64，失败返回None
        """
        try:
            # 创建LLM实例
            llm = create_llm_by_biz("image_enhancement")

            # 构建消息，直接使用外网图片URL
            from langchain_core.messages import HumanMessage, SystemMessage

            messages = [
                SystemMessage(content=prompt),
                HumanMessage(content=[
                    {
                        "type": "image_url",
                        "image_url": {"url": image_url}
                    }
                ])
            ]

            # 调用LLM
            response = await llm.ainvoke(messages)

            # 解析响应，提取图片数据
            # 注意：这里需要根据实际的OpenRouter图像增强模型响应格式来解析
            # 假设返回的是包含base64图片的JSON或直接是base64字符串
            return response.content


        except Exception as e:
            logger.error(f"OpenRouter图像增强失败: {image_url}, error: {str(e)}")
            return None

    async def save_base64_to_local(self, base64_data: str, output_path: str) -> bool:
        """
        将base64数据保存为本地文件
        
        Args:
            base64_data: base64编码的图片数据
            output_path: 输出文件路径
            
        Returns:
            bool: 保存是否成功
        """
        try:
            # 清理base64数据（移除可能的前缀）
            if ',' in base64_data:
                base64_data = base64_data.split(',', 1)[1]

            # 解码图片数据
            image_data = base64.b64decode(base64_data)

            # 使用内置的异步文件写入
            def _write_file():
                with open(output_path, 'wb') as f:
                    f.write(image_data)

            # 在线程池中执行文件写入操作 (兼容 Python 3.7+)
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, _write_file)

            logger.info(f"图片保存成功: {output_path}")
            return True

        except Exception as e:
            logger.error(f"保存图片失败: {output_path}, error: {str(e)}")
            return False

    async def enhance_image_and_upload(self, image_url: str, custom_prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        图像增强主流程：OpenRouter增强->保存->上传OBS
        
        Args:
            image_url: 原始图片URL（外网）
            aspect_ratio: 宽高比（暂时保留，兼容现有接口）
            custom_prompt: 自定义提示词，如果不提供则使用默认模板
            
        Returns:
            dict: 处理结果
        """
        try:
            logger.info(f"开始图像增强处理: {image_url}")

            # 1. 获取增强提示词
            if custom_prompt:
                prompt_template = custom_prompt
            else:
                prompt_template = get_prompt_template_local("image_enhancement")

            # 2. 使用OpenRouter增强图片（直接传递外网URL）
            enhanced_base64 = await self.enhance_image_with_openrouter(image_url, prompt_template)
            if not enhanced_base64:
                return {
                    "success": False,
                    "message": "图像增强失败",
                    "enhancement_result": {}
                }

            # 3. 保存增强后的图片到本地
            output_filename = f"enhanced_{os.urandom(8).hex()}.jpg"
            local_output_path = str(self.temp_dir / output_filename)

            save_success = await self.save_base64_to_local(enhanced_base64, local_output_path)
            if not save_success:
                return {
                    "success": False,
                    "message": "保存增强图片失败",
                    "enhancement_result": {}
                }

            # 4. 上传到OBS
            oss_url = await obs_service.upload_file(local_output_path)
            if not oss_url:
                return {
                    "success": False,
                    "message": "上传到OBS失败",
                    "enhancement_result": {}
                }

            # 5. 清理临时文件
            try:
                os.unlink(local_output_path)
            except:
                pass  # 忽略清理错误

            logger.info(f"图像增强成功: {image_url} -> {oss_url}")
            return {
                "success": True,
                "final_url": oss_url,
                "source_url": image_url,
                "oss_url": oss_url,
                "enhancement_result": {
                    "status": "SUCCESS",
                    "media_url": oss_url,
                    "local_path": local_output_path
                }
            }

        except Exception as e:
            logger.exception(f"图像增强处理异常: {image_url}")
            return {
                "success": False,
                "message": f"image_enhancement_error: {str(e)}",
                "enhancement_result": {}
            }

    def cleanup(self):
        """清理临时目录"""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except:
            pass


# 创建全局服务实例
image_enhancement_service = ImageEnhancementService()
