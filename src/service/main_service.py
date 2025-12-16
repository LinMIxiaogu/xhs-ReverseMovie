"""
主要服务类，提供视频音频提取和ASR识别功能
"""
import logging
import os
import subprocess
import time
from pathlib import Path
from typing import Optional

import cv2
from PIL import Image
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector

from .http_service import http_service
from .obs_service import obs_service
from .vlm_service import vlm_service
from ..app.response.asr_models import VideoProcessResponse, KeyFrame, KeyFrameExtractionResult
from ..utils.storage_config import storage_config

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MainService:
    """主要服务类"""

    def __init__(self):
        pass

    async def process_video(self, video_path: str,
                            output_audio_path: Optional[str] = None) -> VideoProcessResponse:
        """
        处理视频文件：提取音频并进行ASR识别，然后提取关键帧
        
        Args:
            video_path: 视频文件路径
            output_audio_path: 输出音频文件路径（可选，如果指定则忽略新的存储结构）
            
        Returns:
            VideoProcessResponse: 处理结果
        """
        try:
            # 0. 设置当前处理目录（基于视频文件名和时间戳）
            video_filename = Path(video_path).name
            current_processing_dir = storage_config.get_video_processing_dir(video_filename)
            logger.info(f"创建视频处理目录: {current_processing_dir}")

            # 1. 提取音频
            audio_path = await self.extract_audio(video_path, output_audio_path,
                                                  current_processing_dir)
            if not audio_path:
                return VideoProcessResponse(
                    success=False,
                    message="音频提取失败",
                    error="Failed to extract audio from video"
                )

            # 2. 上传音频文件并获取URL
            audio_url = await self.upload_audio_file(audio_path)
            if not audio_url:
                return VideoProcessResponse(
                    success=False,
                    message="音频文件上传失败",
                    error="Failed to upload audio file"
                )

            # 3. 调用ASR接口
            asr_result = await http_service.call_asr_api(audio_url)
            if not asr_result:
                return VideoProcessResponse(
                    success=False,
                    message="ASR识别失败",
                    error="Failed to call ASR API"
                )

            # 4. 提取关键帧
            logger.info("开始提取视频关键帧...")
            key_frame_result = await self.extract_key_frames(video_path, current_processing_dir)
            if not key_frame_result.success:
                return VideoProcessResponse(
                    success=False,
                    message="关键帧提取失败",
                    error="Failed to extract key frames"
                )

            # 5. 分析关键帧内容
            logger.info("开始分析关键帧内容...")
            analyzed_count = await self.analyze_keyframes(key_frame_result.key_frames, asr_result)
            key_frame_result.analyzed_count = analyzed_count

            logger.info(f"关键帧分析完成: 成功分析 {analyzed_count}/{key_frame_result.total_frames} 个关键帧")

            return VideoProcessResponse(
                success=True,
                message="视频处理成功",
                audio_path=audio_path,
                asr_result=asr_result,
                key_frame_result=key_frame_result
            )

        except Exception as e:
            logger.error(f"处理视频时发生错误: {str(e)}")
            return VideoProcessResponse(
                success=False,
                message="视频处理失败",
                error=str(e)
            )

    async def extract_audio(self, video_path: str, output_path: Optional[str] = None,
                            current_processing_dir: Optional[Path] = None) -> Optional[str]:
        """
        从视频文件中提取音频
        
        Args:
            video_path: 视频文件路径
            output_path: 输出音频文件路径（如果指定则使用指定路径，否则使用新的存储结构）
            current_processing_dir: 当前处理目录
            
        Returns:
            str: 音频文件路径，失败返回None
        """
        try:
            if not os.path.exists(video_path):
                logger.error(f"视频文件不存在: {video_path}")
                return None

            # 生成输出路径
            if not output_path:
                if current_processing_dir:
                    # 使用新的存储结构
                    video_filename = Path(video_path).name
                    output_path = str(
                        storage_config.get_audio_file_path(current_processing_dir, video_filename))
                else:
                    # 如果没有处理目录，抛出错误
                    raise ValueError("必须提供output_path或current_processing_dir")

            # 使用ffmpeg提取音频
            cmd = [
                "ffmpeg",
                "-i", video_path,
                "-vn",  # 不处理视频流
                "-acodec", "mp3",  # 音频编码为mp3
                "-ar", "16000",  # 采样率16kHz
                "-ac", "1",  # 单声道
                "-y",  # 覆盖输出文件
                output_path
            ]

            logger.info(f"开始提取音频: {video_path} -> {output_path}")

            # 执行ffmpeg命令
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,  # 5分钟超时
                encoding='utf-8',  # 指定编码
                errors='ignore'  # 忽略编码错误
            )

            if result.returncode == 0:
                logger.info(f"音频提取成功: {output_path}")
                return output_path
            else:
                logger.error(f"ffmpeg执行失败: {result.stderr}")
                return None

        except subprocess.TimeoutExpired:
            logger.error("音频提取超时")
            return None
        except Exception as e:
            logger.error(f"提取音频时发生错误: {str(e)}")
            return None

    async def upload_audio_file(self, audio_path: str) -> Optional[str]:
        """
        上传音频文件并返回URL
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            str: 音频文件的URL，失败返回None
        """
        try:
            # 使用OBS服务上传音频文件
            audio_url = await obs_service.upload_file(audio_path)

            if audio_url:
                logger.info(f"音频文件上传成功: {audio_path} -> {audio_url}")
                return audio_url
            else:
                logger.error(f"音频文件上传失败: {audio_path}")
                return None

        except Exception as e:
            logger.error(f"上传音频文件时发生错误: {str(e)}")
            return None

    def cleanup_temp_files(self, file_path: str) -> bool:
        """
        清理临时文件
        
        Args:
            file_path: 要删除的文件路径
            
        Returns:
            bool: 删除成功返回True
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"临时文件已删除: {file_path}")
                return True
            return True
        except Exception as e:
            logger.error(f"删除临时文件失败: {str(e)}")
            return False

    async def extract_key_frames(self, video_path: str, current_processing_dir: Optional[
        Path] = None) -> KeyFrameExtractionResult:
        """
        提取视频关键帧
        
        Args:
            video_path: 视频文件路径
            current_processing_dir: 当前处理目录
            
        Returns:
            KeyFrameExtractionResult: 关键帧提取结果
        """
        start_time = time.time()

        try:
            # 验证视频文件
            if not os.path.exists(video_path):
                return KeyFrameExtractionResult(
                    success=False,
                    message="视频文件不存在",
                    error=f"文件路径不存在: {video_path}"
                )

            # 使用新的存储结构创建输出目录
            if current_processing_dir:
                output_dir = storage_config.get_keyframes_dir(current_processing_dir)
            else:
                # 如果没有处理目录，抛出错误
                raise ValueError("必须提供current_processing_dir")

            os.makedirs(output_dir, exist_ok=True)

            logger.info(f"开始提取关键帧: {video_path}")
            logger.info(f"输出目录: {output_dir}")

            # 使用PySceneDetect进行场景检测
            video_manager = VideoManager([video_path])
            scene_manager = SceneManager()

            # 添加内容检测器，阈值可以调整以控制关键帧数量
            scene_manager.add_detector(ContentDetector(threshold=30.0))

            # 开始检测
            video_manager.set_duration()
            video_manager.start()
            scene_manager.detect_scenes(frame_source=video_manager)

            # 获取场景列表
            scene_list = scene_manager.get_scene_list()

            if not scene_list:
                logger.warning("未检测到场景变化，将提取第一帧作为关键帧")
                # 如果没有检测到场景变化，提取第一帧
                scene_list = [
                    (video_manager.get_base_timecode(), video_manager.get_base_timecode() + 1)]

            key_frames = []

            # 打开视频文件进行帧提取
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return KeyFrameExtractionResult(
                    success=False,
                    message="无法打开视频文件",
                    error=f"OpenCV无法打开视频: {video_path}"
                )

            fps = cap.get(cv2.CAP_PROP_FPS)

            try:
                for i, scene in enumerate(scene_list):
                    # 获取场景开始时间
                    start_frame = scene[0].get_frames()
                    timestamp_seconds = start_frame / fps
                    timestamp_ms = int(timestamp_seconds * 1000)

                    # 格式化时间位置 HH:MM:SS.mmm
                    hours = int(timestamp_seconds // 3600)
                    minutes = int((timestamp_seconds % 3600) // 60)
                    seconds = int(timestamp_seconds % 60)
                    milliseconds = int((timestamp_seconds % 1) * 1000)
                    time_position = f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"

                    # 设置视频位置到关键帧
                    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
                    ret, frame = cap.read()

                    if ret:
                        # 生成文件名
                        frame_filename = f"frame_{i + 1:03d}_{timestamp_ms:06d}.jpg"
                        frame_path = os.path.join(output_dir, frame_filename)

                        # 转换BGR到RGB（OpenCV使用BGR，PIL使用RGB）
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                        # 使用PIL保存为JPG，质量90%
                        pil_image = Image.fromarray(frame_rgb)
                        pil_image.save(frame_path, "JPEG", quality=90, optimize=True)

                        # 创建关键帧信息
                        key_frame = KeyFrame(
                            file_path=frame_path,
                            timestamp_ms=timestamp_ms,
                            time_position=time_position,
                            frame_number=i + 1
                        )
                        key_frames.append(key_frame)

                        logger.info(f"提取关键帧 {i + 1}: {time_position} -> {frame_filename}")
            finally:
                cap.release()

            video_manager.release()

            # 验证关键帧数量
            total_frames = len(key_frames)
            if total_frames < 3 or total_frames > 30:
                processing_time = time.time() - start_time
                error_msg = f"关键帧数量不符合要求: {total_frames} 个（要求3-30个）"
                logger.error(error_msg)
                return KeyFrameExtractionResult(
                    success=False,
                    message="关键帧提取失败",
                    total_frames=total_frames,
                    processing_time_seconds=processing_time,
                    error=error_msg
                )

            # 上传关键帧到OBS
            uploaded_count = 0
            logger.info(f"开始上传 {total_frames} 个关键帧到OBS")

            for key_frame in key_frames:
                try:
                    # 上传文件到OBS
                    obs_url = await obs_service.upload_file(key_frame.file_path)
                    if obs_url:
                        key_frame.obs_url = obs_url
                        uploaded_count += 1
                        logger.info(f"关键帧上传成功: {key_frame.file_path} -> {obs_url}")
                    else:
                        logger.error(f"关键帧上传失败: {key_frame.file_path}")
                except Exception as e:
                    logger.error(f"关键帧上传异常: {key_frame.file_path}, 错误: {str(e)}")

            processing_time = time.time() - start_time

            logger.info(
                f"关键帧提取完成: 共提取 {total_frames} 帧，成功上传 {uploaded_count} 帧，耗时 {processing_time:.2f} 秒")

            return KeyFrameExtractionResult(
                success=True,
                message=f"成功提取 {total_frames} 个关键帧，上传 {uploaded_count} 个到OBS",
                output_directory=str(output_dir),
                key_frames=key_frames,
                total_frames=total_frames,
                uploaded_count=uploaded_count,
                processing_time_seconds=processing_time
            )

        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"关键帧提取失败: {str(e)}"
            logger.error(error_msg)

            return KeyFrameExtractionResult(
                success=False,
                message="关键帧提取失败",
                processing_time_seconds=processing_time,
                error=error_msg
            )

    async def analyze_keyframes(self, key_frames: list, asr_text: str) -> int:
        """
        分析关键帧内容
        
        Args:
            key_frames: 关键帧列表
            asr_text: 音频转录文字
            
        Returns:
            int: 成功分析的关键帧数量
        """
        if not key_frames:
            logger.warning("没有关键帧需要分析")
            return 0

        try:
            logger.info(f"开始分析 {len(key_frames)} 个关键帧")

            # 准备关键帧数据
            keyframes_data = []
            for key_frame in key_frames:
                keyframes_data.append({
                    "file_path": key_frame.file_path,
                    "timestamp": key_frame.timestamp_ms
                })

            # 批量分析关键帧
            analysis_results = await vlm_service.analyze_keyframes_batch(
                "keyframe_analysis",  # 业务名称
                keyframes_data, asr_text, max_concurrent=1
            )

            # 更新关键帧对象的分析结果
            analyzed_count = 0
            for key_frame in key_frames:
                if key_frame.file_path in analysis_results:
                    key_frame.analysis_result = analysis_results[key_frame.file_path]
                    analyzed_count += 1
                    logger.info(f"关键帧分析完成: {key_frame.file_path} -> {key_frame.analysis_result.status}")

            logger.info(f"关键帧分析完成: 成功分析 {analyzed_count}/{len(key_frames)} 个关键帧")
            return analyzed_count

        except Exception as e:
            logger.error(f"关键帧分析失败: {str(e)}")
            return 0


# 创建服务实例
main_service = MainService()
