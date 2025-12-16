import logging
from typing import Dict, Any, Union, List, Optional

from langchain_core.messages import BaseMessage, AIMessage
from langchain_core.runnables import Runnable, RunnableConfig
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


class OpenRouterImageModel(Runnable):
    """简化的 OpenRouter 图像模型适配器"""

    def __init__(self, model: str, api_key: str, base_url: str, **kwargs):
        self.model = model
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)

        # 简化参数处理
        self.temperature = float(kwargs.get('temperature', 0.3))
        self.max_tokens = int(kwargs.get('max_tokens', 4096))

    def _to_openai_messages(self, input: Union[str, List[BaseMessage]]) -> List[Dict[str, Any]]:
        """简化的消息转换"""
        if isinstance(input, str):
            return [{"role": "user", "content": input}]

        messages = []
        for msg in input:
            if hasattr(msg, 'content'):
                role = "system" if "SystemMessage" in str(type(msg)) else "user"
                messages.append({"role": role, "content": msg.content})
        return messages

    def invoke(self, input: Union[str, List[BaseMessage]], config: Optional[RunnableConfig] = None,
               **kwargs) -> AIMessage:
        """同步调用（不推荐用于图像生成）"""
        return AIMessage(content="Error: 请使用 ainvoke 进行异步调用")

    async def ainvoke(self, input: Union[str, List[BaseMessage]], config: Optional[RunnableConfig] = None,
                      **kwargs) -> AIMessage | None:
        """异步调用 - 简化版本"""
        try:
            messages = self._to_openai_messages(input)

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

            # 直接从响应中提取图片数据，减少层级
            try:
                # 方式1: 尝试从 message.content 获取
                if response.choices and response.choices[0].message.content:
                    return AIMessage(content=response.choices[0].message.content)

                # 方式2: 尝试从 model_extra 获取（如果存在）
                if hasattr(response.choices[0].message, 'model_extra') and response.choices[0].message.model_extra:
                    extra = response.choices[0].message.model_extra
                    if 'images' in extra and extra['images']:
                        image_url = extra['images'][0].get('image_url', {}).get('url')
                        if image_url:
                            return AIMessage(content=image_url)

                # 方式3: 返回整个响应用于调试
                return None

            except Exception as extract_error:
                return None

        except Exception as e:

            return None
