# QunarImageModel 使用说明

## 概述

`QunarImageModel` 是一个基于去哪儿图生图服务的 LangChain Runnable 适配器，用于将图片转换为另一种风格的图片。

## 文件结构

- `src/graph/llm/QunarImageModel.py` - 去哪儿图生图模型类
- `src/graph/llm/openrouter.py` - LLM 创建工厂（已添加 QUNAR_IMAGE 类型支持）
- `.env.qunar_image.example` - 环境变量配置示例

## 配置

### 1. 环境变量配置

在你的 `.env` 文件中添加以下配置：

```bash
# 去哪儿图生图服务配置
QUNAR_IMAGE_KEY=qunar-hr-hackathon2025-37-beta
QUNAR_IMAGE_PASSWORD=6pw85c
QUNAR_IMAGE_API_TYPE=BYTEDANCE
QUNAR_IMAGE_APP_CODE=pf_have_head
QUNAR_IMAGE_PROJECT=hackathon
QUNAR_IMAGE_API_VERSION=v1
QUNAR_IMAGE_USER_IDENTITY_INFO=linyang.zhong
QUNAR_IMAGE_MODEL=doubao-seedream-4-0-250828
QUNAR_IMAGE_SUBMIT_URL=http://llm.video.api.corp.qunar.com/Image/img2img/addtask
QUNAR_IMAGE_QUERY_URL=http://llm.video.api.corp.qunar.com/Image/taskstatus
```

### 2. 业务配置

如果你想通过 `create_llm_by_biz` 函数创建模型，需要配置：

```bash
# 例如，业务名称为 "img2img"
LLM_MODEL_CONFIG_MODEL_TYPE_IMG2IMG=QUNAR_IMAGE
LLM_MODEL_CONFIG_MODEL_NAME_IMG2IMG=doubao-seedream-4-0-250828
```

## 使用方法

### 方法 1: 直接实例化

```python
from src.graph.llm.QunarImageModel import QunarImageModel

# 创建模型实例（使用环境变量配置）
model = QunarImageModel()

# 或者手动指定配置
model = QunarImageModel(
    key="your-key",
    password="your-password",
    model="doubao-seedream-4-0-250828",
    aspect_ratio="16:9",
    seed=42,
    style_weight=0.8,
    size="4k",
    max_wait_time=120
)

# 调用模型
prompt = "一个美丽的风景画，充满阳光和绿色植物"
source_image = "https://example.com/image.jpg"
input_text = f"{prompt}|{source_image}"

result = await model.ainvoke(input_text)
print(result.content)  # 输出生成的图片URL
```

### 方法 2: 通过 create_llm_by_biz

```python
from src.graph.llm.openrouter import create_llm_by_biz

# 创建模型（需要先配置环境变量）
model = create_llm_by_biz(
    "img2img",  # 业务名称
    aspect_ratio="16:9",
    seed=42,
    style_weight=0.8,
    size="4k"
)

# 调用模型
prompt = "一个美丽的风景画，充满阳光和绿色植物"
source_image = "https://example.com/image.jpg"
input_text = f"{prompt}|{source_image}"

result = await model.ainvoke(input_text)
print(result.content)  # 输出生成的图片URL
```

## 输入格式

`ainvoke` 方法接受以下格式的输入：

1. **字符串格式**：`"prompt|source_image_url"`
   ```python
   input_text = "美丽的风景|https://example.com/image.jpg"
   ```

2. **BaseMessage 列表格式**：第一条消息的 content 为 `"prompt|source_image_url"`
   ```python
   from langchain_core.messages import HumanMessage
   messages = [HumanMessage(content="美丽的风景|https://example.com/image.jpg")]
   ```

## 参数说明

### 初始化参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `key` | str | 从环境变量读取 | API密钥 |
| `password` | str | 从环境变量读取 | API密码 |
| `api_type` | str | 从环境变量读取 | API类型 |
| `app_code` | str | 从环境变量读取 | 应用代码 |
| `project` | str | 从环境变量读取 | 项目名称 |
| `api_version` | str | 从环境变量读取 | API版本 |
| `user_identity_info` | str | 从环境变量读取 | 用户身份信息 |
| `model` | str | 从环境变量读取 | 模型名称 |
| `aspect_ratio` | str | "16:9" | 宽高比 |
| `seed` | int | 42 | 随机种子 |
| `style_weight` | float | 0.8 | 风格权重 |
| `size` | str | "4k" | 图片尺寸 |
| `max_wait_time` | int | 120 | 最大等待时间（秒） |

### ainvoke 参数

可以在调用时覆盖初始化参数：

```python
result = await model.ainvoke(
    input_text,
    aspect_ratio="4:3",
    seed=100,
    style_weight=0.9,
    size="1080p",
    max_wait_time=180
)
```

## 工作流程

1. **提交任务**：将 prompt 和 source_image 提交到去哪儿图生图服务
2. **轮询查询**：每 2 秒查询一次任务状态
3. **返回结果**：
   - 成功：返回生成的图片 URL
   - 失败：返回错误信息
   - 超时：超过 `max_wait_time` 后抛出异常

## 任务状态

- `COMMIT`: 任务已提交
- `PROCESSING`: 任务处理中
- `SUCCESS`: 任务成功
- `FAILED`: 任务失败

## 错误处理

```python
try:
    result = await model.ainvoke(input_text)
    if result.content.startswith("Error:"):
        print(f"处理失败: {result.content}")
    else:
        print(f"成功生成图片: {result.content}")
except Exception as e:
    print(f"异常: {str(e)}")
```

## 注意事项

1. **异步调用**：必须使用 `ainvoke`，不支持同步 `invoke`
2. **输入格式**：必须使用 `prompt|source_image_url` 格式
3. **超时设置**：根据图片大小和复杂度调整 `max_wait_time`
4. **环境变量**：确保 `.env` 文件中配置了所有必需的变量

## 完整示例

```python
import asyncio
from src.graph.llm.openrouter import create_llm_by_biz

async def main():
    # 创建模型
    model = create_llm_by_biz("img2img")
    
    # 准备输入
    prompt = "将这张图片转换为水彩画风格，色彩鲜艳，充满艺术感"
    source_image = "https://example.com/source.jpg"
    input_text = f"{prompt}|{source_image}"
    
    # 调用模型
    result = await model.ainvoke(input_text)
    
    # 处理结果
    if result.content.startswith("Error:"):
        print(f"处理失败: {result.content}")
    else:
        print(f"成功生成图片: {result.content}")

if __name__ == "__main__":
    asyncio.run(main())
```

