import asyncio
import json
import logging
import uuid

import aiohttp

logger = logging.getLogger(__name__)


class WatermarkRemoveService:
    """水印去除服务类"""

    def __init__(self, api_key="wxng4uovxhylifbq1"):
        self.api_key = api_key
        self.submit_url = "https://techsz.aoscdn.com/api/tasks/visual/external/watermark-remove"
        self.query_url_template = "https://techsz.aoscdn.com/api/tasks/visual/external/watermark-remove/{task_id}"

    def _generate_trace_id(self):
        """生成追踪ID"""
        return str(uuid.uuid4())

    def _build_headers(self, trace_id=None):
        """构建请求头"""
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json"
        }
        if trace_id:
            headers["X-Trace-Id"] = trace_id
        return headers

    async def submit_task(self, image_url):
        """提交水印去除任务"""
        trace_id = self._generate_trace_id()
        headers = self._build_headers(trace_id)

        # 构建请求数据
        data = {
            'sync': '0',
            'url': image_url
        }

        logger.info(f'Submit watermark remove task for image: {image_url}')

        async with aiohttp.ClientSession() as session:
            # 使用form data格式提交
            form_data = aiohttp.FormData()
            form_data.add_field('sync', '0')
            form_data.add_field('url', image_url)

            async with session.post(self.submit_url, data=form_data, headers={"X-API-KEY": self.api_key}) as response:
                response_data = await response.json()

                if response_data.get('status') == 200:
                    if 'data' in response_data and 'task_id' in response_data['data']:
                        task_id = response_data['data']['task_id']
                        logger.info(f'Submit task success, task_id: {task_id}')
                        return task_id, trace_id
                    else:
                        logger.error(f'Submit task failed: no task_id in response - {response_data}')
                        raise Exception(f'Submit task failed: no task_id in response - {response_data}')
                else:
                    logger.error(f'Submit task failed: {response_data}')
                    raise Exception(f'Submit task failed: {response_data}')

    async def query_task(self, task_id, trace_id=None):
        """查询水印去除任务状态"""
        query_url = self.query_url_template.format(task_id=task_id)
        headers = self._build_headers(trace_id)

        async with aiohttp.ClientSession() as session:
            async with session.get(query_url, headers={"X-API-KEY": self.api_key}) as response:
                response_data = await response.json()

                if response_data.get('status') != 200:
                    logger.error(f'Query task failed: {response_data}')
                    raise Exception(f'Query task failed: {response_data}')

                return response_data

    def transform_watermark_response(self, response_data):
        """将水印去除响应数据转换为简洁格式"""
        result = {
            "task_id": None,
            "status": "UNKNOWN",
            "result_url": None,
            "error_message": None
        }

        if 'data' in response_data:
            data = response_data['data']
            result["task_id"] = data.get('task_id')

            # 解析任务状态
            state = data.get('state', 0)

            if state == 1:
                result["status"] = "SUCCESS"
                # 根据实际API响应，结果文件在 'file' 字段中
                result["result_url"] = (data.get('file') or
                                        data.get('result_url') or
                                        data.get('output_url') or
                                        data.get('url') or
                                        data.get('image_url') or
                                        data.get('processed_url'))
            elif state < 0:
                result["status"] = "FAILED"
                result["error_message"] = data.get('error_msg', 'Unknown error')
            else:
                result["status"] = "PROCESSING"

        return result

    async def process_image(self, image_url, max_wait_time=300):
        """
        处理图片水印去除，返回转换后的简洁格式数据
        
        Args:
            image_url: 图片文件URL
            max_wait_time: 最大等待时间（秒）
            
        Returns:
            dict: 转换后的简洁格式数据
        """
        try:
            # 提交任务
            task_id, trace_id = await self.submit_task(image_url)

            # 轮询查询结果
            start_time = asyncio.get_event_loop().time()
            while asyncio.get_event_loop().time() - start_time < max_wait_time:
                query_response = await self.query_task(task_id, trace_id)
                transformed_data = self.transform_watermark_response(query_response)

                if transformed_data["status"] == "SUCCESS":
                    logger.info(f'Watermark removal completed for task: {task_id}')
                    return transformed_data
                elif transformed_data["status"] == "FAILED":
                    logger.error(
                        f'Watermark removal failed for task: {task_id}, error: {transformed_data["error_message"]}')
                    raise Exception(f'Watermark removal failed: {transformed_data["error_message"]}')

                await asyncio.sleep(1)

            # 超时
            logger.error(f'Watermark removal task timeout after {max_wait_time} seconds')
            raise Exception(f'Watermark removal task timeout after {max_wait_time} seconds')

        except Exception as e:
            logger.error(f'Watermark removal processing error: {str(e)}')
            raise


# 全局服务实例
watermark_remove_service = WatermarkRemoveService()


async def main():
    """测试水印去除服务"""
    try:
        # 测试图片URL
        test_image_url = "https://hackathon.obs.cn-north-4.myhuaweicloud.com/uploads/20251027_095924_frame_003_004033.jpg"

        # 使用新的WatermarkRemoveService类
        result = await watermark_remove_service.process_image(test_image_url)

        print("水印去除结果:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("SUCCESS!")

    except Exception as e:
        print(f"FAILED: {str(e)}")
        exit(1)


if __name__ == '__main__':
    asyncio.run(main())
