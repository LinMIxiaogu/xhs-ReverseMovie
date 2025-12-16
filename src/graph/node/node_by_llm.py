"""
节点处理模块
"""
import logging
import traceback

from langchain_core.messages import AIMessage
from langgraph.graph import END
from langgraph.types import Command

from ..event.manager import event_manager
from ..llm.config import llm_factory
from ..state.types import State

# 使用prompt模板

logger = logging.getLogger(__name__)


async def llm_node(state: State):
    """LLM 节点 - OpenAI 真正的流式推送"""

    # 创建支持流式输出的 OpenAI 模型
    model = llm_factory.create_llm("azure/gpt-5-chat-2025-08-07", streaming=True)
    # 收集完整的响应内容
    full_response = ""

    try:
        # await event_manager.send_event(state = state, event = "token_start", data = {})
        # # 使用 astream 进行异步流式调用
        # async for chunk in model.astream(state["messages"]):
        #     if hasattr(chunk, 'content') and chunk.content:
        #         # 发送每个token
        #         await event_manager.send_event(
        #             state=state,
        #             event="token_stream",
        #             data={"content": chunk.content}
        #         )
        #         full_response += chunk.content

        # await event_manager.send_event(state = state, event = "token_end", data = {})
        # 选择图片
        # await event_manager.send_event(state = state, event = "vlm_choose_node_start", data = {"message": "🎨 开始内容图片选择...","frame_count": 49,"has_transcript": True})
        # for i in range(1, 13):
        #     await event_manager.send_event(state = state, event = "vlm_choose_node_stream", data = {
        #         "message": f"已选择图片{i}",
        #         "result": {
        #             "index": i,
        #             "description": "红砖墙外装饰着大量红色玫瑰花的创意打卡装置，一名男子正在观看",
        #             "reason": "体现无锡小众景点的创意园区特色，是视频开篇的重要视觉吸引点",
        #             "processing_operations": [
        #                 "watermark_removal",
        #                 "quality_enhancement",
        #                 "image_search"
        #             ],
        #         "search_keywords": "无锡红船厂创意园区玫瑰花墙",
        #         "original_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0001_frame_20_time_666.7_sharp_903.jpg",
        #         "frame_time": "666700"
        #     }})
        #     await asyncio.sleep(1)
        # selected_images = []
        # for i in range(1, 13):
        #     selected_images.append({
        #         "index": i,
        #         "description": "红砖墙上装饰着大量红色玫瑰花的创意装置",
        #         "reason": "视频开头的视觉亮点，吸引观众注意力并体现创意园区特色",
        #         "processing_operations": [
        #             "watermark_removal",
        #             "quality_enhancement"
        #         ],
        #         "search_keywords": "无锡红船厂玫瑰花墙",
        #         "original_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0001_frame_20_time_666.7_sharp_903.jpg",
        #         "frame_time": "666700"
        #     })
        # await event_manager.send_event(state = state, event = "vlm_choose_node_end", data = {
        #     "message": "✅ 已选择16张关键图片",
        #     "result": {
        #         "selected_images": selected_images,
        #         "story_flow": "视频从无锡火车站出发，乘地铁前往圣安市场品尝早餐，随后打卡红船厂创意园区，再到惠山古镇感受古建筑与美食。接着前往崇安寺及无锡县图书馆旧址，参观阿炳故居与东林书院。下午去南禅寺及周边小吃街，最后游览南长街、独库书店、大窑路窑址，结束一日游。",
        #         "content_tags": [
        #             "旅行",
        #             "美食",
        #             "文化",
        #             "探店",
        #             "历史建筑"
        #         ],
        #         "target_audience": "城市旅行爱好者、美食探店达人、文化历史爱好者",
        #         "tone": "轻松分享与活泼种草结合",
        #         "selling_points": [
        #             "全程免费景点",
        #             "地铁公交直达",
        #             "涵盖美食与文化",
        #             "小众打卡地",
        #             "适合一日游"
        #         ],
        #         "caption_suggestions": {
        #             "title_options": [
        #                 "无锡小众一日游全攻略",
        #                 "免费景点+美食打卡无锡",
        #                 "无锡地铁一日游路线推荐"
        #             ],
        #             "opening_hooks": [
        #                 "无锡一日游这样玩才过瘾！",
        #                 "免费景点+美食，带你玩转无锡",
        #                 "小众路线，避开人潮的无锡旅行"
        #         ],
        #         "hashtags": [
        #             "#无锡旅行",
        #             "#美食探店",
        #             "#一日游攻略",
        #             "#小众景点",
        #             "#文化之旅"
        #         ]
        #     }}})
        # # 撰写文本
        # await event_manager.send_event(state = state, event = "generate_node_start", data = {"message": "✍️ 正在生成小红书文案..."})
        # await event_manager.send_event(state = state, event = "generate_node_end", data = {
        #     "message": "✅ 小红书文案生成完成",
        #     "result": {
        #         "title": "人均0元逛遍无锡文艺美食地",
        #         "content": "姐妹们📣无锡这条小众一日游路线真的绝了！全程免费，地铁公交就能直达，还能一次集齐美食+文化+拍照打卡💡\n\n🚄从无锡火车站出发，先去网红菜场来一份酥香炸猪排🥢，开启元气满满的一天！\n\n🏭接着逛逛老船厂改造的创意园区，红砖墙配上艺术装饰，工业风拍照超出片📸。再走进惠山古镇，古色古香的牌楼带你穿越时光⏳。\n\n⛩崇安寺的金色屋檐闪闪发光，历史感满满；无锡县图书馆旧址的欧式外观优雅迷人；东林书院园林雅致，亭台楼阁如画卷般展开。\n\n🕌南禅寺高耸的宝塔庄严肃穆，南长街的烟火气和小吃让人停不下来😋。最后去大窑路的独库书店感受文艺气息，沿古运河欣赏砖瓦文化景观，为这趟旅程画上完美句号✨。\n\n💬收藏这份路线，下次来无锡就按这个玩！",
        #         "hashtags": [
        #             "#无锡旅行",
        #             "#小众景点",
        #             "#美食探店",
        #             "#一日游攻略",
        #             "#文艺打卡"
        #         ],
        #     "full_caption": "姐妹们📣无锡这条小众一日游路线真的绝了！全程免费，地铁公交就能直达，还能一次集齐美食+文化+拍照打卡💡\n\n🚄从无锡火车站出发，先去网红菜场来一份酥香炸猪排🥢，开启元气满满的一天！\n\n🏭接着逛逛老船厂改造的创意园区，红砖墙配上艺术装饰，工业风拍照超出片📸。再走进惠山古镇，古色古香的牌楼带你穿越时光⏳。\n\n⛩崇安寺的金色屋檐闪闪发光，历史感满满；无锡县图书馆旧址的欧式外观优雅迷人；东林书院园林雅致，亭台楼阁如画卷般展开。\n\n🕌南禅寺高耸的宝塔庄严肃穆，南长街的烟火气和小吃让人停不下来😋。最后去大窑路的独库书店感受文艺气息，沿古运河欣赏砖瓦文化景观，为这趟旅程画上完美句号✨。\n\n💬收藏这份路线，下次来无锡就按这个玩！\n\n#无锡旅行 #小众景点 #美食探店 #一日游攻略 #文艺打卡"
        # }})
        # 关键帧
        # await event_manager.send_event(state = state, event = "key_frame_detect_node_start", data = {
        #     "message": "开始关键帧检测~",
        #     "message_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef"
        # })
        # for i in range(1,101):
        #     oss_url = "https://hackathon.obs.cn-north-4.myhuaweicloud.com/uploads/20251107_102011_47af4562ff974b99b3e67dd55badee04.jpeg"
        #     if i % 2 == 0:
        #         oss_url = "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0001_frame_20_time_666.7_sharp_903.jpg"
        #     await event_manager.send_event(state = state, event = "key_frame_detect_node_stream", data = {
        #         "message": f"⚙️ 正在获取高质量关键帧 - {i}%",
        #         "progress": i,
        #         "current": i,
        #         "total": 100,
        #         "message_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
        #         "key_frame": {
        #             "local_path": "D:\...\1\scene_0001_frame_15_time_500.5_sharp_123.jpg",
        #             "oss_url": oss_url
        #         }
        #     })
        #     await asyncio.sleep(1)

        # await event_manager.send_event(state = state, event = "key_frame_detect_node_end", data = {
        #     "message": "🎉 关键帧提取完成，共提取 18 个高质量关键帧",
        #     "image_list": [
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0001_frame_20_time_666.7_sharp_903.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0001_frame_20_time_666.7_sharp_903.jpg"
        #     ],
        #     "message_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef"
        # })
        # 质量评分
        # await event_manager.send_event(state = state, event = "key_frame_filter_node_start", data = {
        #     "message": "开始关键帧评分~",
        #     "message_id": "9bfecfc9-8301-497a-a140-20337c881aea"
        #     })
        # for i in range(1,11):
        #     await event_manager.send_event(state = state, event = "key_frame_filter_node_stream", data = {
        #         "message": f"正在评分 - {i*10}% [Task {i*10}]",
        #         "progress": i*10,
        #         "current": i,
        #         "total": 10,
        #         "task_id": i*10,
        #         "message_id": "9bfecfc9-8301-497a-a140-20337c881aea"
        #     })
        #     await asyncio.sleep(1)

        # await event_manager.send_event(state = state, event = "key_frame_filter_node_end", data = {
        #     "message": "图片评分完成，共处理 39 张图片",
        #     "progress": 100,
        #     "current": 39,
        #     "total": 39,
        #     "normal_up_key_frames": [
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0009_frame_547_time_18233.3_sharp_498.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0035_frame_3226_time_107533.3_sharp_313.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0039_frame_3416_time_113866.7_sharp_485.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0024_frame_1763_time_58766.7_sharp_234.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0014_frame_895_time_29833.3_sharp_752.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0034_frame_3029_time_100966.7_sharp_870.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0037_frame_3312_time_110400.0_sharp_663.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0032_frame_2696_time_89866.7_sharp_824.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0031_frame_2507_time_83566.7_sharp_656.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0030_frame_2264_time_75466.7_sharp_638.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0029_frame_2213_time_73766.7_sharp_771.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0028_frame_2196_time_73200.0_sharp_937.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0027_frame_2154_time_71800.0_sharp_735.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0026_frame_1927_time_64233.3_sharp_225.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0008_frame_475_time_15833.3_sharp_172.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0023_frame_1435_time_47833.3_sharp_1061.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0022_frame_1350_time_45000.0_sharp_253.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0017_frame_1075_time_35833.3_sharp_792.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0020_frame_1308_time_43600.0_sharp_1061.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0019_frame_1218_time_40600.0_sharp_850.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0018_frame_1205_time_40166.7_sharp_1373.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0004_frame_346_time_11533.3_sharp_618.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0016_frame_1005_time_33500.0_sharp_624.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0015_frame_896_time_29866.7_sharp_604.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0001_frame_20_time_666.7_sharp_754.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0033_frame_2824_time_94133.3_sharp_663.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0012_frame_788_time_26266.7_sharp_1215.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0011_frame_760_time_25333.3_sharp_1109.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0010_frame_709_time_23633.3_sharp_884.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0007_frame_455_time_15166.7_sharp_225.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0021_frame_1328_time_44266.7_sharp_1140.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0006_frame_450_time_15000.0_sharp_502.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0025_frame_1913_time_63766.7_sharp_244.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0038_frame_3366_time_112200.0_sharp_527.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0013_frame_856_time_28533.3_sharp_860.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0002_frame_298_time_9933.3_sharp_219.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0036_frame_3279_time_109300.0_sharp_854.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0005_frame_415_time_13833.3_sharp_695.jpg",
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0003_frame_316_time_10533.3_sharp_191.jpg"
        #     ],
        #     "image_quality": {
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0009_frame_547_time_18233.3_sharp_498.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0035_frame_3226_time_107533.3_sharp_313.jpg": 2,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0039_frame_3416_time_113866.7_sharp_485.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0024_frame_1763_time_58766.7_sharp_234.jpg": 4,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0014_frame_895_time_29833.3_sharp_752.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0034_frame_3029_time_100966.7_sharp_870.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0037_frame_3312_time_110400.0_sharp_663.jpg": 2,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0032_frame_2696_time_89866.7_sharp_824.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0031_frame_2507_time_83566.7_sharp_656.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0030_frame_2264_time_75466.7_sharp_638.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0029_frame_2213_time_73766.7_sharp_771.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0028_frame_2196_time_73200.0_sharp_937.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0027_frame_2154_time_71800.0_sharp_735.jpg": 2,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0026_frame_1927_time_64233.3_sharp_225.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0008_frame_475_time_15833.3_sharp_172.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0023_frame_1435_time_47833.3_sharp_1061.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0022_frame_1350_time_45000.0_sharp_253.jpg": 4,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0017_frame_1075_time_35833.3_sharp_792.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0020_frame_1308_time_43600.0_sharp_1061.jpg": 2,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0019_frame_1218_time_40600.0_sharp_850.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0018_frame_1205_time_40166.7_sharp_1373.jpg": 4,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0004_frame_346_time_11533.3_sharp_618.jpg": 5,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0016_frame_1005_time_33500.0_sharp_624.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0015_frame_896_time_29866.7_sharp_604.jpg": 6,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0001_frame_20_time_666.7_sharp_754.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0033_frame_2824_time_94133.3_sharp_663.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0012_frame_788_time_26266.7_sharp_1215.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0011_frame_760_time_25333.3_sharp_1109.jpg": 4,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0010_frame_709_time_23633.3_sharp_884.jpg": 5,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0007_frame_455_time_15166.7_sharp_225.jpg": 6,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0021_frame_1328_time_44266.7_sharp_1140.jpg": 7,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0006_frame_450_time_15000.0_sharp_502.jpg": 8,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0025_frame_1913_time_63766.7_sharp_244.jpg": 9,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0038_frame_3366_time_112200.0_sharp_527.jpg": 2,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0013_frame_856_time_28533.3_sharp_860.jpg": 1,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0002_frame_298_time_9933.3_sharp_219.jpg": 2,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0036_frame_3279_time_109300.0_sharp_854.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0005_frame_415_time_13833.3_sharp_695.jpg": 3,
        #         "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0003_frame_316_time_10533.3_sharp_191.jpg": 1
        #     },
        #     "message_id": "9bfecfc9-8301-497a-a140-20337c881aea"
        #     })

        # 音频转文字
        # await event_manager.send_event(state = state, event = "asr_node_start", data = {
        #     "message": "🎤 开始进行语音识别~",
        #     "message_id": "bfe067a9-34ec-47ee-b64a-f9ab294b35e5"
        # })
        # await event_manager.send_event(state = state, event = "asr_node_stream", data = {
        #     "message": "📹 正在从视频提取音频~",
        #     "message_id": "bfe067a9-34ec-47ee-b64a-f9ab294b35e5"
        # })
        # await event_manager.send_event(state = state, event = "asr_node_stream", data = {
        #     "message": "📹 音频提取成功~",
        #     "message_id": "bfe067a9-34ec-47ee-b64a-f9ab294b35e5"
        # })
        # await event_manager.send_event(state = state, event = "asr_node_stream", data = {
        #     "message": "🎧 正在识别语音内容~",
        #     "message_id": "bfe067a9-34ec-47ee-b64a-f9ab294b35e5"
        # })
        # 图文合并
        # await event_manager.send_event(state = state, event = "text_and_image_combine_node_start", data = {
        #     "message": "开始图文合并~",
        #     "message_id": "f572f25b-6fdd-41d6-b422-f24126f43fbd"
        # })
        # for i in range(10):
        #     await event_manager.send_event(state = state, event = "text_and_image_combine_node_stream", data = {
        #         "message": f"正在合并图文 - {(i+1)*10}%",
        #         "progress": (i+1)*10,
        #         "current": (i+1)*10,
        #         "total": 10,
        #         "message_id": "f572f25b-6fdd-41d6-b422-f24126f43fbd"
        #     })
        #     await asyncio.sleep(1)

        # await event_manager.send_event(state = state, event = "text_and_image_combine_node_end", data = {
        #     "message": "🎉 图文合并完成，共生成 39 条叙事元素",
        #     "progress": 100,
        #     "current": 39,
        #     "total": 39,
        #     "combined_narrative": [
        #         {
        #             "frame_time": "666",
        #             "frame_text": "分享一个昆山小众景点一日游攻略，全程无门票，感兴趣的点赞收藏一下。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0001_frame_20_time_666.7_sharp_754.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9999065399169922",
        #             "emotion_score": "0.6280474662780762",
        #             "text_start_time": 150,
        #             "text_end_time": 5750
        #         },
        #         {
        #             "frame_time": "9933",
        #             "frame_text": "第一站正仪老街，这里的特色是泡泡馄饨跟青团子。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0002_frame_298_time_9933.3_sharp_219.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9999065399169922",
        #             "emotion_score": "0.6280474662780762",
        #             "text_start_time": 6030,
        #             "text_end_time": 10510
        #         },
        #         {
        #             "frame_time": "10533",
        #             "frame_text": "",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0003_frame_316_time_10533.3_sharp_191.jpg",
        #             "emotion": "",
        #             "emotion_degree": "",
        #             "emotion_degree_score": "",
        #             "emotion_score": "",
        #             "text_start_time": "",
        #             "text_end_time": ""
        #         },
        #         {
        #             "frame_time": "11533",
        #             "frame_text": "早餐可以选择育英泡泡馄饨，据说它是泡泡馄饨的鼻祖，很多网红店都师出于此。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0004_frame_346_time_11533.3_sharp_618.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995276927947998",
        #             "emotion_score": "0.8398053050041199",
        #             "text_start_time": 11020,
        #             "text_end_time": 17300
        #         },
        #         {
        #             "frame_time": "13833",
        #             "frame_text": "早餐可以选择育英泡泡馄饨，据说它是泡泡馄饨的鼻祖，很多网红店都师出于此。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0005_frame_415_time_13833.3_sharp_695.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995276927947998",
        #             "emotion_score": "0.8398053050041199",
        #             "text_start_time": 11020,
        #             "text_end_time": 17300
        #         },
        #         {
        #             "frame_time": "15000",
        #             "frame_text": "早餐可以选择育英泡泡馄饨，据说它是泡泡馄饨的鼻祖，很多网红店都师出于此。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0006_frame_450_time_15000.0_sharp_502.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995276927947998",
        #             "emotion_score": "0.8398053050041199",
        #             "text_start_time": 11020,
        #             "text_end_time": 17300
        #         },
        #         {
        #             "frame_time": "15166",
        #             "frame_text": "早餐可以选择育英泡泡馄饨，据说它是泡泡馄饨的鼻祖，很多网红店都师出于此。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0007_frame_455_time_15166.7_sharp_225.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995276927947998",
        #             "emotion_score": "0.8398053050041199",
        #             "text_start_time": 11020,
        #             "text_end_time": 17300
        #         },
        #         {
        #             "frame_time": "15833",
        #             "frame_text": "早餐可以选择育英泡泡馄饨，据说它是泡泡馄饨的鼻祖，很多网红店都师出于此。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0008_frame_475_time_15833.3_sharp_172.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995276927947998",
        #             "emotion_score": "0.8398053050041199",
        #             "text_start_time": 11020,
        #             "text_end_time": 17300
        #         },
        #         {
        #             "frame_time": "18233",
        #             "frame_text": "吃完后逛逛老街，别以为老街很小，要逛全老街。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0009_frame_547_time_18233.3_sharp_498.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995276927947998",
        #             "emotion_score": "0.8398053050041199",
        #             "text_start_time": 17660,
        #             "text_end_time": 21620
        #         },
        #         {
        #             "frame_time": "23633",
        #             "frame_text": "走到底会看到正仪火车站旧址，百年老火车站，到这里再折返。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0010_frame_709_time_23633.3_sharp_884.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995984435081482",
        #             "emotion_score": "0.9878937602043152",
        #             "text_start_time": 21980,
        #             "text_end_time": 27060
        #         },
        #         {
        #             "frame_time": "25333",
        #             "frame_text": "走到底会看到正仪火车站旧址，百年老火车站，到这里再折返。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0011_frame_760_time_25333.3_sharp_1109.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995984435081482",
        #             "emotion_score": "0.9878937602043152",
        #             "text_start_time": 21980,
        #             "text_end_time": 27060
        #         },
        #         {
        #             "frame_time": "26266",
        #             "frame_text": "走到底会看到正仪火车站旧址，百年老火车站，到这里再折返。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0012_frame_788_time_26266.7_sharp_1215.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995984435081482",
        #             "emotion_score": "0.9878937602043152",
        #             "text_start_time": 21980,
        #             "text_end_time": 27060
        #         },
        #         {
        #             "frame_time": "28533",
        #             "frame_text": "第二站，昆山戏曲百戏博物馆，就在正仪老街旁边，不用挪车。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0013_frame_856_time_28533.3_sharp_860.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995984435081482",
        #             "emotion_score": "0.9878937602043152",
        #             "text_start_time": 27420,
        #             "text_end_time": 32700
        #         },
        #         {
        #             "frame_time": "29833",
        #             "frame_text": "第二站，昆山戏曲百戏博物馆，就在正仪老街旁边，不用挪车。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0014_frame_895_time_29833.3_sharp_752.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995984435081482",
        #             "emotion_score": "0.9878937602043152",
        #             "text_start_time": 27420,
        #             "text_end_time": 32700
        #         },
        #         {
        #             "frame_time": "29866",
        #             "frame_text": "第二站，昆山戏曲百戏博物馆，就在正仪老街旁边，不用挪车。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0015_frame_896_time_29866.7_sharp_604.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9995984435081482",
        #             "emotion_score": "0.9878937602043152",
        #             "text_start_time": 27420,
        #             "text_end_time": 32700
        #         },
        #         {
        #             "frame_time": "33500",
        #             "frame_text": "博物馆设计精美，内部楼梯更是网红拍照打卡地。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0016_frame_1005_time_33500.0_sharp_624.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9994198083877563",
        #             "emotion_score": "0.5586280822753906",
        #             "text_start_time": 33070,
        #             "text_end_time": 37150
        #         },
        #         {
        #             "frame_time": "35833",
        #             "frame_text": "博物馆设计精美，内部楼梯更是网红拍照打卡地。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0017_frame_1075_time_35833.3_sharp_792.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9994198083877563",
        #             "emotion_score": "0.5586280822753906",
        #             "text_start_time": 33070,
        #             "text_end_time": 37150
        #         },
        #         {
        #             "frame_time": "40166",
        #             "frame_text": "运气好还能在馆内欣赏一曲戏曲。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0018_frame_1205_time_40166.7_sharp_1373.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9994198083877563",
        #             "emotion_score": "0.5586280822753906",
        #             "text_start_time": 37430,
        #             "text_end_time": 40230
        #         },
        #         {
        #             "frame_time": "40600",
        #             "frame_text": "第三站，废弃铁轨公园，导航169核心大院。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0019_frame_1218_time_40600.0_sharp_850.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9994198083877563",
        #             "emotion_score": "0.5586280822753906",
        #             "text_start_time": 40590,
        #             "text_end_time": 44790
        #         },
        #         {
        #             "frame_time": "43600",
        #             "frame_text": "第三站，废弃铁轨公园，导航169核心大院。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0020_frame_1308_time_43600.0_sharp_1061.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9994198083877563",
        #             "emotion_score": "0.5586280822753906",
        #             "text_start_time": 40590,
        #             "text_end_time": 44790
        #         },
        #         {
        #             "frame_time": "44266",
        #             "frame_text": "第三站，废弃铁轨公园，导航169核心大院。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0021_frame_1328_time_44266.7_sharp_1140.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9994198083877563",
        #             "emotion_score": "0.5586280822753906",
        #             "text_start_time": 40590,
        #             "text_end_time": 44790
        #         },
        #         {
        #             "frame_time": "45000",
        #             "frame_text": "",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0022_frame_1350_time_45000.0_sharp_253.jpg",
        #             "emotion": "",
        #             "emotion_degree": "",
        #             "emotion_degree_score": "",
        #             "emotion_score": "",
        #             "text_start_time": "",
        #             "text_end_time": ""
        #         },
        #         {
        #             "frame_time": "47833",
        #             "frame_text": "从高架下往里走，车可以停高架下面。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0023_frame_1435_time_47833.3_sharp_1061.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9996040463447571",
        #             "emotion_score": "0.9788330197334290",
        #             "text_start_time": 45150,
        #             "text_end_time": 48300
        #         },
        #         {
        #             "frame_time": "58766",
        #             "frame_text": "虽说是饭店，实则是网红面馆，停车超难，面的味道也就那样。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0024_frame_1763_time_58766.7_sharp_234.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9983451366424561",
        #             "emotion_score": "0.9452971816062927",
        #             "text_start_time": 57260,
        #             "text_end_time": 62740
        #         },
        #         {
        #             "frame_time": "63766",
        #             "frame_text": "面馆旁边有个米糕店，看看着像米饭饼，买上10块钱尝尝，味道不错。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0025_frame_1913_time_63766.7_sharp_244.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9996905326843262",
        #             "emotion_score": "0.6888396143913269",
        #             "text_start_time": 63020,
        #             "text_end_time": 68500
        #         },
        #         {
        #             "frame_time": "64233",
        #             "frame_text": "面馆旁边有个米糕店，看看着像米饭饼，买上10块钱尝尝，味道不错。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0026_frame_1927_time_64233.3_sharp_225.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9996905326843262",
        #             "emotion_score": "0.6888396143913269",
        #             "text_start_time": 63020,
        #             "text_end_time": 68500
        #         },
        #         {
        #             "frame_time": "71800",
        #             "frame_text": "下午先去汇聚寺，它是华东最大的妈祖庙，闽台建筑风格，中秋还有台湾布偶戏表演。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0027_frame_2154_time_71800.0_sharp_735.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9996905326843262",
        #             "emotion_score": "0.6888396143913269",
        #             "text_start_time": 68780,
        #             "text_end_time": 76500
        #         },
        #         {
        #             "frame_time": "73200",
        #             "frame_text": "下午先去汇聚寺，它是华东最大的妈祖庙，闽台建筑风格，中秋还有台湾布偶戏表演。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0028_frame_2196_time_73200.0_sharp_937.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9996905326843262",
        #             "emotion_score": "0.6888396143913269",
        #             "text_start_time": 68780,
        #             "text_end_time": 76500
        #         },
        #         {
        #             "frame_time": "73766",
        #             "frame_text": "下午先去汇聚寺，它是华东最大的妈祖庙，闽台建筑风格，中秋还有台湾布偶戏表演。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0029_frame_2213_time_73766.7_sharp_771.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9996905326843262",
        #             "emotion_score": "0.6888396143913269",
        #             "text_start_time": 68780,
        #             "text_end_time": 76500
        #         },
        #         {
        #             "frame_time": "75466",
        #             "frame_text": "下午先去汇聚寺，它是华东最大的妈祖庙，闽台建筑风格，中秋还有台湾布偶戏表演。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0030_frame_2264_time_75466.7_sharp_638.jpg",
        #             "emotion": "happy",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9996905326843262",
        #             "emotion_score": "0.6888396143913269",
        #             "text_start_time": 68780,
        #             "text_end_time": 76500
        #         },
        #         {
        #             "frame_time": "83566",
        #             "frame_text": "汇聚寺旁边就是宝岛又一村，充满台湾风情的文旅商业街，有众多拍照打卡点和美食。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0031_frame_2507_time_83566.7_sharp_656.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9993608593940735",
        #             "emotion_score": "0.9571980237960815",
        #             "text_start_time": 76890,
        #             "text_end_time": 84730
        #         },
        #         {
        #             "frame_time": "89866",
        #             "frame_text": "这里是苏南地区唯一的华侨村，曾被昆山人称为强盗村，如今还保留着28幢民国建筑，南洋小洋楼。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0032_frame_2696_time_89866.7_sharp_824.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9984225034713745",
        #             "emotion_score": "0.9929833412170410",
        #             "text_start_time": 87410,
        #             "text_end_time": 96890
        #         },
        #         {
        #             "frame_time": "94133",
        #             "frame_text": "这里是苏南地区唯一的华侨村，曾被昆山人称为强盗村，如今还保留着28幢民国建筑，南洋小洋楼。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0033_frame_2824_time_94133.3_sharp_663.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9984225034713745",
        #             "emotion_score": "0.9929833412170410",
        #             "text_start_time": 87410,
        #             "text_end_time": 96890
        #         },
        #         {
        #             "frame_time": "100966",
        #             "frame_text": "想了解历史的可以来逛逛。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0034_frame_3029_time_100966.7_sharp_870.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9993933439254761",
        #             "emotion_score": "0.8605791330337524",
        #             "text_start_time": 99330,
        #             "text_end_time": 101090
        #         },
        #         {
        #             "frame_time": "107533",
        #             "frame_text": "最后一站仙马桥古镇，古镇不大，有韩世忠纪念馆可以打卡，还有老茶馆。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0035_frame_3226_time_107533.3_sharp_313.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9993933439254761",
        #             "emotion_score": "0.8605791330337524",
        #             "text_start_time": 101450,
        #             "text_end_time": 107570
        #         },
        #         {
        #             "frame_time": "109300",
        #             "frame_text": "古镇的实际特色是开满了春咖，找个咖啡馆坐坐，结束一天的行程。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0036_frame_3279_time_109300.0_sharp_854.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9997388720512390",
        #             "emotion_score": "0.9791879057884216",
        #             "text_start_time": 108040,
        #             "text_end_time": 113920
        #         },
        #         {
        #             "frame_time": "110400",
        #             "frame_text": "古镇的实际特色是开满了春咖，找个咖啡馆坐坐，结束一天的行程。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0037_frame_3312_time_110400.0_sharp_663.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9997388720512390",
        #             "emotion_score": "0.9791879057884216",
        #             "text_start_time": 108040,
        #             "text_end_time": 113920
        #         },
        #         {
        #             "frame_time": "112200",
        #             "frame_text": "古镇的实际特色是开满了春咖，找个咖啡馆坐坐，结束一天的行程。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0038_frame_3366_time_112200.0_sharp_527.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9997388720512390",
        #             "emotion_score": "0.9791879057884216",
        #             "text_start_time": 108040,
        #             "text_end_time": 113920
        #         },
        #         {
        #             "frame_time": "113866",
        #             "frame_text": "古镇的实际特色是开满了春咖，找个咖啡馆坐坐，结束一天的行程。",
        #             "image_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/2/scene_0039_frame_3416_time_113866.7_sharp_485.jpg",
        #             "emotion": "neutral",
        #             "emotion_degree": "weak",
        #             "emotion_degree_score": "0.9997388720512390",
        #             "emotion_score": "0.9791879057884216",
        #             "text_start_time": 108040,
        #             "text_end_time": 113920
        #         }
        #     ],
        #     "message_id": "f572f25b-6fdd-41d6-b422-f24126f43fbd"
        # })

        # # 图片增强
        # await event_manager.send_event(state = state, event = "image_processing_node_start", data = {
        #     "message": "🎨 开始增强对应场景的图片~",
        #     "message_id": "c8951864-2474-4c25-b3cf-fff38fc7112a"
        # })
        # for i in range(3):
        #     await event_manager.send_event(state = state, event = "image_processing_node_stream", data = {
        #         "message": f"已处理第 {i+1}/10 张图片",
        #         "progress": (i+1) * 10,
        #         "current": i+1,
        #         "total": 10,
        #         "image_index": i+1,
        #         "original_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0001_frame_20_time_666.7_sharp_903.jpg",
        #         "frame_time": "666700",
        #         "processed_url": "http://pf-insighter-java.oss.corp.qunar.com/pf_insighter_java_0001/BYTEDANCE_IMAGE2IMAGE_05510880511c430e953695ee99b16805.jpeg",
        #         "processing_results": {
        #             "watermark_removal": {
        #                 "status": "success",
        #                 "result_url": "https://wxtechsz.oss-cn-shenzhen.aliyuncs.com/tasks/output/visual_external_watermark_remove/290b63e4-6fe4-458b-a323-b4cc340c2221.jpg?x-oss-credential=LTAI5tGjJnh66c1txANiRBQN/20251107/cn-shenzhen/oss/aliyun_v4_request&x-oss-date=20251107T035219Z&x-oss-expires=3600&x-oss-signature=99d11ba79d57b06ebf0b67c69f3cc3f16de5982ca53b832851617003d11ce6fc&x-oss-signature-version=OSS4-HMAC-SHA256",
        #                 "task_id": "290b63e4-6fe4-458b-a323-b4cc340c2221"
        #             },
        #             "quality_enhancement": {
        #                 "status": "success",
        #                 "result_url": "http://pf-insighter-java.oss.corp.qunar.com/pf_insighter_java_0001/BYTEDANCE_IMAGE2IMAGE_05510880511c430e953695ee99b16805.jpeg",
        #                 "task_id": "05510880511c430e953695ee99b16805",
        #                 "consume": 0.2,
        #                 "balance": 181.757065688888,
        #                 "billing_metric": "bypage"
        #             },
        #             "image_search": {
        #                 "status": "failed",
        #                 "error": "搜索失败",
        #                 "search_keywords": "无锡 红船厂 创意园区 红玫瑰花墙"
        #             }
        #         },
        #         "message_id": "c8951864-2474-4c25-b3cf-fff38fc7112a"
        #     })
        #     await asyncio.sleep(0.5)

        # await event_manager.send_event(state = state, event = "image_processing_node_end", data = {
        #     "message": "✅ 图片处理完成，共处理 3 张图片",
        #     "progress": 100,
        #     "processed_images": [
        #         {
        #             "index": 1,
        #             "description": "红砖墙前巨型红玫瑰花装置，游客正在拍照打卡",
        #             "reason": "体现无锡小众景点的创意打卡点，视觉冲击力强",
        #             "frame_time": "666700",
        #             "frame_time_ms": 666700,
        #             "original_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0001_frame_20_time_666.7_sharp_903.jpg",
        #             "processed_url": "http://pf-insighter-java.oss.corp.qunar.com/pf_insighter_java_0001/BYTEDANCE_IMAGE2IMAGE_9d967bd34cf845bc831cf3955ae31ba5.jpeg",
        #             "processing_operations": [
        #                 "watermark_removal",
        #                 "quality_enhancement",
        #                 "image_search"
        #             ],
        #             "search_keywords": "无锡 红船厂 创意园区 红玫瑰花墙",
        #             "processing_results": {
        #                 "watermark_removal": {
        #                     "status": "success",
        #                     "result_url": "https://wxtechsz.oss-cn-shenzhen.aliyuncs.com/tasks/output/visual_external_watermark_remove/b49c6dc4-e9a3-438f-8a1f-0d0d17bcef40.jpg?x-oss-credential=LTAI5tGjJnh66c1txANiRBQN/20251107/cn-shenzhen/oss/aliyun_v4_request&x-oss-date=20251107T034245Z&x-oss-expires=3600&x-oss-signature=18a6124ca064b6fc021c6a6838f9305f58d90155567171b4b4dce25e1be747fe&x-oss-signature-version=OSS4-HMAC-SHA256",
        #                     "task_id": "b49c6dc4-e9a3-438f-8a1f-0d0d17bcef40"
        #                 },
        #                 "quality_enhancement": {
        #                     "status": "success",
        #                     "result_url": "http://pf-insighter-java.oss.corp.qunar.com/pf_insighter_java_0001/BYTEDANCE_IMAGE2IMAGE_9d967bd34cf845bc831cf3955ae31ba5.jpeg",
        #                     "task_id": "9d967bd34cf845bc831cf3955ae31ba5",
        #                     "consume": 0.2,
        #                     "balance": 181.957065688888,
        #                     "billing_metric": "bypage"
        #                 },
        #                 "image_search": {
        #                     "status": "failed",
        #                     "error": "搜索失败",
        #                     "search_keywords": "无锡 红船厂 创意园区 红玫瑰花墙"
        #                 }
        #             }
        #         },
        #         {
        #             "index": 2,
        #             "description": "金色琉璃瓦的古典牌楼建筑，背景是现代高楼",
        #             "reason": "展示无锡城市融合古典与现代的地标建筑",
        #             "frame_time": "5766700",
        #             "frame_time_ms": 5766700,
        #             "original_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0002_frame_173_time_5766.7_sharp_971.jpg",
        #             "processed_url": "http://pf-insighter-java.oss.corp.qunar.com/pf_insighter_java_0001/BYTEDANCE_IMAGE2IMAGE_278920089a184d308e9e98b24b35c604.jpeg",
        #             "processing_operations": [
        #                 "watermark_removal",
        #                 "quality_enhancement",
        #                 "image_search"
        #             ],
        #             "search_keywords": "无锡 崇安阁",
        #             "processing_results": {
        #                 "watermark_removal": {
        #                     "status": "success",
        #                     "result_url": "https://wxtechsz.oss-cn-shenzhen.aliyuncs.com/tasks/output/visual_external_watermark_remove/9bc8b7df-906b-4d15-9909-5514c0e6be26.jpg?x-oss-credential=LTAI5tGjJnh66c1txANiRBQN/20251107/cn-shenzhen/oss/aliyun_v4_request&x-oss-date=20251107T035219Z&x-oss-expires=3600&x-oss-signature=98ed0f6f971a6efe29727460cc22041e8c2e79b5e98fad6671cc00d7d5312155&x-oss-signature-version=OSS4-HMAC-SHA256",
        #                     "task_id": "9bc8b7df-906b-4d15-9909-5514c0e6be26"
        #                 },
        #                 "quality_enhancement": {
        #                     "status": "success",
        #                     "result_url": "http://pf-insighter-java.oss.corp.qunar.com/pf_insighter_java_0001/BYTEDANCE_IMAGE2IMAGE_278920089a184d308e9e98b24b35c604.jpeg",
        #                     "task_id": "278920089a184d308e9e98b24b35c604",
        #                     "consume": 0.2,
        #                     "balance": 181.557065688888,
        #                     "billing_metric": "bypage"
        #                 },
        #                 "image_search": {
        #                     "status": "failed",
        #                     "error": "搜索失败",
        #                     "search_keywords": "无锡 崇安阁"
        #                 }
        #             }
        #         },
        #         {
        #             "index": 3,
        #             "description": "地铁车厢内无锡火车站线路图与电子显示屏",
        #             "reason": "交代旅行起点和交通方式，帮助观众理解路线",
        #             "frame_time": "8666700",
        #             "frame_time_ms": 8666700,
        #             "original_url": "https://hackathon.obs.cn-north-4.myhuaweicloud.com/keyframe/1/scene_0003_frame_260_time_8666.7_sharp_213.jpg",
        #             "processed_url": "http://pf-insighter-java.oss.corp.qunar.com/pf_insighter_java_0001/BYTEDANCE_IMAGE2IMAGE_d7a039b26ef64c5e9893393b6b0e02c5.jpeg",
        #             "processing_operations": [
        #                 "watermark_removal",
        #                 "quality_enhancement"
        #             ],
        #             "search_keywords": "",
        #             "processing_results": {
        #                 "watermark_removal": {
        #                     "status": "success",
        #                     "result_url": "https://wxtechsz.oss-cn-shenzhen.aliyuncs.com/tasks/output/visual_external_watermark_remove/1b41b5cf-fb14-4b8c-8d85-550a23eed088.jpg?x-oss-credential=LTAI5tGjJnh66c1txANiRBQN/20251107/cn-shenzhen/oss/aliyun_v4_request&x-oss-date=20251107T035414Z&x-oss-expires=3600&x-oss-signature=702901520b60b355f7e9bacb290b282c129ec28ae573d3ec9d7ae256dc9359da&x-oss-signature-version=OSS4-HMAC-SHA256",
        #                     "task_id": "1b41b5cf-fb14-4b8c-8d85-550a23eed088"
        #                 },
        #                 "quality_enhancement": {
        #                     "status": "success",
        #                     "result_url": "http://pf-insighter-java.oss.corp.qunar.com/pf_insighter_java_0001/BYTEDANCE_IMAGE2IMAGE_d7a039b26ef64c5e9893393b6b0e02c5.jpeg",
        #                     "task_id": "d7a039b26ef64c5e9893393b6b0e02c5",
        #                     "consume": 0.2,
        #                     "balance": 181.157065688888,
        #                     "billing_metric": "bypage"
        #                 }
        #             }
        #         }
        #     ],
        #     "processed_count": 3,
        #     "total_count": 3,
        #     "processing_log": [
        #         "图片 1: 去水印处理成功",
        #         "图片 1: 图像质量增强成功",
        #         "图片 1: 图像搜索替换失败 - 搜索失败",
        #         "图片 2: 去水印处理成功",
        #         "图片 2: 图像质量增强成功",
        #         "图片 2: 图像搜索替换失败 - 搜索失败",
        #         "图片 3: 去水印处理成功",
        #         "图片 3: 图像质量增强成功"
        #     ],
        #     "message_id": "26d11280-109e-4d75-a3c6-c8fa52f998f8"
        # })
        # 景点搜索
        # for i in range(10):
        #     if i % 2:
        #         await event_manager.send_event(state = state, event = "poi_extract_node_stream", data = {
        #             "message": f"正在搜索景点信息 ({i+1}/10)...",
        #             "progress": i,
        #             "message_id": "e6b7d2eb-67f7-4d1f-983d-5915f40474b9",
        #             "current_poi": {
        #                 "name": "惠山国家森林公园",
        #                 "detail": "地址：江苏省无锡市滨湖区钱荣路115号。营业时间：全年全天开放。游玩时长：约1-3小时。交通方式：可乘公交或自驾至惠山古镇附近步行进入。特色亮点：山峰秀美，三茅峰海拔328.98米，相传舜帝曾躬耕于此。适合人群：登山、徒步及自然爱好者。最佳时间：春秋季气候宜人。拍照打卡点：三茅峰顶及九龙山景区入口。踩坑提醒：山路较陡，注意穿防滑鞋并备水。其他信息：联系电话0510-85513414。"
        #             }
        #         })
        #     else:
        #         await event_manager.send_event(state = state, event = "poi_extract_node_stream", data = {
        #             "message": f"正在搜索景点信息 ({i+1}/10)...",
        #             "progress": i,
        #             "message_id": "e6b7d2eb-67f7-4d1f-983d-5915f40474b9",
        #             "current_poi": {
        #                 "name": "香山顶寺",
        #                 "detail": "地址：无锡市锡山区东港镇山联村顾山山前西侧。营业时间：具体开放时间需咨询景区。交通方式：建议自驾或乘坐当地公交至顾山附近再步行上山。特色亮点：山顶寺庙环境清幽，可俯瞰周边景色。适合人群：喜好宗教文化、登山及摄影的游客。最佳时间：春秋季天气凉爽、景色宜人。拍照打卡点：寺庙门前及山顶观景处。踩坑提醒：因开放时间不固定，出行前务必确认，并注意山路安全。"
        #             }
        #         })
        #     await asyncio.sleep(1)

        # await event_manager.send_event(state = state, event = "poi_extract_node_end", data = {
        #     "message": "✅ 景点信息提取完成，共识别 10 个景点",
        #     "poi_list": [
        #         {
        #             "name": "惠山国家森林公园",
        #             "detail": "地址：江苏省无锡市滨湖区钱荣路115号。营业时间：全年全天开放。游玩时长：约1-3小时。交通方式：可乘公交或自驾至惠山古镇附近步行进入。特色亮点：山峰秀美，三茅峰海拔328.98米，相传舜帝曾躬耕于此。适合人群：登山、徒步及自然爱好者。最佳时间：春秋季气候宜人。拍照打卡点：三茅峰顶及九龙山景区入口。踩坑提醒：山路较陡，注意穿防滑鞋并备水。其他信息：联系电话0510-85513414。"
        #         },
        #         {
        #             "name": "香山顶寺",
        #             "detail": "地址：无锡市锡山区东港镇山联村顾山山前西侧。营业时间：具体开放时间需咨询景区。交通方式：建议自驾或乘坐当地公交至顾山附近再步行上山。特色亮点：山顶寺庙环境清幽，可俯瞰周边景色。适合人群：喜好宗教文化、登山及摄影的游客。最佳时间：春秋季天气凉爽、景色宜人。拍照打卡点：寺庙门前及山顶观景处。踩坑提醒：因开放时间不固定，出行前务必确认，并注意山路安全。"
        #         },
        #         {
        #             "name": "长春桥",
        #             "detail": "地址：无锡市滨湖区鼋渚路1号太湖鼋头渚风景区内。营业时间：全年全天开放。游玩时长：约1小时。交通方式：位于鼋头渚景区内，可乘公交或自驾至景区门口后步行。特色亮点：1936年建拱形桥，日本樱花环绕，春季花景如云。适合人群：摄影爱好者、赏花游客。最佳时间：每年4月樱花盛开期。拍照打卡点：桥拱倒影与樱花相映处。踩坑提醒：樱花季人流密集，建议早到避开高峰。"
        #         },
        #         {
        #             "name": "东坡阁",
        #             "detail": "地址：江苏省无锡市宜兴市阳羡湖。营业时间：具体开放时间需咨询景区。特色亮点：纪念苏东坡而建，建筑与山水石林相融，展现宋代建筑风骨。适合人群：历史文化爱好者、摄影爱好者。拍照打卡点：阁楼与湖景、石林相映处。踩坑提醒：出行前务必确认开放时间，节假日人流较多。"
        #         },
        #         {
        #             "name": "香山顶寺",
        #             "detail": "地址：无锡市锡山区东港镇山联村顾山山前西侧。营业时间：具体开放时间需咨询景区。交通方式：建议自驾或乘车至东港镇后转乘当地交通。特色亮点：位于顾山西侧，环境清幽，适合静心参访。适合人群：喜爱宗教文化与山林景观的游客。踩坑提醒：出发前确认开放情况，山路较多注意安全。"
        #         },
        #         {
        #             "name": "丁山小长城",
        #             "detail": "地址：江苏省无锡市宜兴市丁山小长城。营业时间：全年07:00-17:00。游玩时长：1-2小时。特色亮点：青砖城墙与花岗岩步道，四座休息亭，造型似迷你长城。适合人群：徒步爱好者、摄影爱好者。拍照打卡点：城墙垛口与亭子全景。踩坑提醒：当前显示未开园，出行前确认开放状态。其他信息：可致电139****4485咨询。"
        #         },
        #         {
        #             "name": "拜高男女装工厂店",
        #             "detail": "地址：江苏省无锡市梁溪区中山路343号无锡商业大厦(复兴路店)大东方百货F4。营业时间：一般商场营业时间约10:00-22:00。游玩时长：约0.5-1小时。交通方式：位于市中心，可乘公交或地铁至中山路附近步行到达。特色亮点：品牌男女装折扣销售，款式多样。适合人群：购物爱好者。踩坑提醒：节假日人流量大，试衣需排队。"
        #         },
        #         {
        #             "name": "观光长城",
        #             "detail": "地址：江苏省无锡市江阴市澄鹿路与环村东路交叉口东北300米。营业时间：具体开放时间需提前咨询景区。游玩时长：建议1-2小时。交通方式：可自驾或乘坐公交至附近路口步行前往。特色亮点：仿长城景观，适合休闲漫步及拍照。适合人群：家庭游客、摄影爱好者。踩坑提醒：出发前确认开放情况，以免白跑。"
        #         },
        #         {
        #             "name": "惠山国家森林公园",
        #             "detail": "地址：江苏省无锡市滨湖区钱荣路115号。营业时间：全年全天开放。游玩时长：1-3小时。交通方式：可乘公交或自驾至园区入口。特色亮点：九峰景观，三茅峰海拔328.98米，相传舜帝曾耕读于此。适合人群：登山、徒步、亲近自然爱好者。最佳时间：春秋季气候宜人。拍照打卡点：三茅峰顶及山间溪谷。踩坑提醒：山路较多，注意穿防滑鞋并备水。其他信息：咨询电话0510-85513414。"
        #         },
        #         {
        #             "name": "蠡园",
        #             "detail": "地址：江苏省无锡市滨湖区环湖路18号。营业时间：全年07:00-17:30，17:30停止入园。游玩时长：约2-3小时。特色亮点：范蠡西施主题水上园林，春赏桃花柳景，夏观荷花，千步长廊与凝春塔拍照佳。适合人群：喜爱江南园林及摄影的游客。最佳时间：3-4月桃花季、6-9月荷花季。踩坑提醒：园区较大，建议穿舒适鞋，假山区如迷宫注意安全。其他信息：可与鼋头渚一并安排同日游览。"
        #         }
        #     ],
        #     "progress": 100,
        #     "message_id": "e6b7d2eb-67f7-4d1f-983d-5915f40474b9"
        #     })

        # 帖子评分
        # await event_manager.send_event(state=state, event="xhs_note_scoring_start", data={
        #     "message": "🎯 开始对生成的小红书帖子进行评分分析...（文案 307 字符，5 张图片）",
        #     "message_id": "2a016889-1985-46e0-8514-b979281653a8",
        #     "session_id": "1"
        # })
        # for i in range(1,11):
        #     await event_manager.send_event(state=state, event="xhs_note_scoring_stream", data={
        #         "message": "正在分析帖子内容...",
        #         "progress": i * 10,
        #         "message_id": "2a016889-1985-46e0-8514-b979281653a8",
        #         "session_id": "1"
        #     })
        #     await asyncio.sleep(1)

        # await event_manager.send_event(state=state, event="xhs_note_scoring_end", data={
        #     "message": "✅ 帖子评分完成！综合得分: 87.0/100 (等级: A)",
        #     "progress": 100,
        #     "scoring_details": {
        #         "overall_score": 87.0,
        #         "grade": "A",
        #         "image_quality": {
        #             "total_score": 65.5,
        #             "max_score": 75,
        #             "analysis": "图片整体质量较高，封面和内页均为高清，且色调统一，呈现出江南水乡的古镇氛围。封面地图直观展示路线，信息传达明确，但视觉冲击力稍弱于高创意拼贴类封面。内页图片与文案高度匹配，逻辑顺序清晰，基本按路线和古镇介绍展开。美观度方面，画面清晰、主体突出、色彩一致，细节表现良好。",
        #             "sub_scores": {
        #                 "cover_appeal": {
        #                     "score": 38.0,
        #                     "max_score": 45,
        #                     "analysis": "封面为单张地图图，路线清晰，信息传达效率高，但缺乏多图拼贴或创意构图，导致视觉冲击力一般。色彩偏淡，抓眼程度略低。"
        #                 },
        #                 "relevance": {
        #                     "score": 13.0,
        #                     "max_score": 15,
        #                     "analysis": "图文匹配度高，每个古镇的图片都与文案描述对应，地图图也与路线内容契合。图片顺序遵循路线顺序，逻辑性强，仅部分重复地图图可稍优化减少冗余。"
        #                 },
        #                 "aesthetics": {
        #                     "score": 14.5,
        #                     "max_score": 15,
        #                     "analysis": "图片清晰度高，无明显水印，色调统一在江南古镇的清新古朴风格，构图美观，主体突出。部分图片的天空或水面可以增加色彩饱和度以提升观感。"
        #                 }
        #             }
        #         },
        #         "copywriting_quality": {
        #             "total_score": 21.5,
        #             "max_score": 25,
        #             "analysis": "文案提供了丰富的实用信息，包括路线、古镇特色、活动类型，且结构清晰，易于阅读。语言风格活泼，包含emoji，符合小红书调性。但缺少具体价格信息和避坑建议，导致实用性略有不足。",
        #             "sub_scores": {
        #                 "content_value": {
        #                     "score": 15.0,
        #                     "max_score": 17,
        #                     "analysis": "文案信息密度较高，涵盖路线规划、古镇特色和适合的玩法，但缺乏人均消费价格和住宿/餐饮推荐，也没有避坑提醒，略影响实用性。"
        #                 },
        #                 "style": {
        #                     "score": 6.5,
        #                     "max_score": 8,
        #                     "analysis": "语言活泼，使用了emoji增加亲和力，符合小红书调性。排版分段清晰，易读性好。若在结尾增加互动提问和更多生动描述可进一步提升吸引力。"
        #                 }
        #             }
        #         },
        #         "summary": {
        #             "key_strengths": [
        #                 "图片高清且色调统一，江南古镇氛围浓厚。",
        #                 "文案结构清晰，提供了路线和古镇特色，信息价值高。",
        #                 "图文匹配度高，顺序逻辑明确，与路线规划一致。"
        #             ],
        #             "key_weaknesses": [
        #                 "封面缺乏创意拼贴，视觉冲击力较弱。",
        #                 "文案缺少价格信息和避坑建议，实用性未达满分。",
        #                 "部分图片元素重复（地图图），可优化减少冗余。"
        #             ],
        #             "optimization_suggestions": [
        #                 "【封面设计】增加多图拼贴或在地图上叠加古镇代表性照片，提升视觉冲击力。",
        #                 "【内容丰富度】补充人均消费价格、餐饮/住宿推荐，以及避坑提醒，提高信息完整度。",
        #                 "【图片优化】减少重复地图图，可替换为古镇特色景点的高清大图增强吸引力。"
        #             ]
        #         }
        #     },
        #     "message_id": "2a016889-1985-46e0-8514-b979281653a8",
        #     "session_id": "1",
        #     "state": {},
        #     "button_list":{
        #         "重新生成":"vlm_choose_node",
        #         "一键发布":"xhs_note_publish_node"
        #     }
        # })
        # 小红书最终图文
        # await event_manager.send_event(state=state, event="xhs_final_text_node_start", data={
        #     "message": "🧾 正在汇总文案与图片~",
        #     "message_id": "3795a129-dc1d-4e39-a8e1-0b930b055050",
        #     "session_id": "123"
        # })
        # await event_manager.send_event(state=state, event="xhs_final_text_node_end", data={
        #     "message": "✅ 汇总完成，图片 8 张",
        #     "final_note": {
        #         "title": "免门票！昆山三大古镇一日打卡",
        #         "full_caption": "周末不知道去哪？来一场说走就走的江南古镇一日游吧！🚗💨\n\n这条路线超适合短途自驾，全程免门票，三大古镇一次打卡——歇马桥、千灯、锦溪。一路都是小桥流水、古色民居，还有超多拍照打卡点，摄影爱好者必爱！\n\n第一站歇马桥古镇，幽静的石板小巷、河畔咖啡馆，坐在阳台看船慢慢划过，水面倒映着古建筑，美到不想走。\n\n第二站千灯古镇，航拍视角下古桥与秦峰塔同框，仿佛穿越回明清时代。石板街上挂满红灯笼，边走边吃边拍，美食与历史氛围并存。\n\n最后一站锦溪古镇，乘摇橹船穿行湖面，两岸绿树成荫，古桥悠悠，收尾的航拍画面简直是江南水乡的教科书级美景。\n\n📍打卡攻略\n🏯歇马桥古镇：昆山市周市镇歇马桥村 | 全天开放 | 清幽小镇，咖啡香伴水声\n🏯千灯古镇：昆山市千灯镇南市街 | 全天开放 | 古桥与秦峰塔必拍，红灯笼街超有氛围\n🏯锦溪古镇：昆山市锦溪镇锦溪路 | 全天开放 | 摇橹船体验，水乡慢生活首选\n\n三站相距不远，30公里自驾即可串联，既能拍美照又能享受慢生活。江南的温柔等你来感受～\n\n你最想先去哪个古镇？留言告诉我吧💬\n\n#昆山古镇 #江南水乡 #周末自驾游 #旅行攻略 #古镇打卡",
        #         "hashtags": [
        #             "#昆山古镇",
        #             "#江南水乡",
        #             "#周末自驾游",
        #             "#旅行攻略",
        #             "#古镇打卡"
        #         ],
        #         "images": [
        #             "https://hackathon.obs.cn-north-4.myhuaweicloud.com/collage/d4eb6714/collage_1_create_collage_9_images.jpg",
        #             "https://hackathon.obs.cn-north-4.myhuaweicloud.com/collage/d4eb6714/collage_2_create_collage_1_images.jpg",
        #             "https://hackathon.obs.cn-north-4.myhuaweicloud.com/collage/d4eb6714/collage_3_create_collage_2_images.jpg",
        #             "https://hackathon.obs.cn-north-4.myhuaweicloud.com/collage/d4eb6714/collage_4_create_collage_3_images.jpg",
        #             "https://hackathon.obs.cn-north-4.myhuaweicloud.com/collage/d4eb6714/collage_5_create_collage_4_images.jpg",
        #             "https://hackathon.obs.cn-north-4.myhuaweicloud.com/collage/d4eb6714/collage_6_create_collage_1_images.jpg",
        #             "https://hackathon.obs.cn-north-4.myhuaweicloud.com/collage/d4eb6714/collage_7_create_collage_2_images.jpg",
        #             "https://hackathon.obs.cn-north-4.myhuaweicloud.com/collage/d4eb6714/collage_9_create_collage_1_images.jpg"
        #         ],
        #         "image_count": 8,
        #         "uploaded_count": 8,
        #         "image_tips": [
        #             "九宫格概览，将情感高潮(摇橹船水巷景 index 1)置于中心英雄位置，体现江南水乡的核心意境。",
        #             "单图展示歇马桥古镇入口牌坊(index 3)，突出古镇的文化标识。",
        #             "展示路线概览，将总路线图(index 2)置于顶部，局部路线图(index 6)置于底部，符合由宏观到微观的逻辑。",
        #             "展示千灯古镇的水乡风貌，将远景水巷(index 5)设为左侧主图，近景红灯笼民居(index 7)与古桥(index 8)放右侧，形成层次感。",
        #             "展示古镇街巷氛围，四图分别呈现商业街(index 9)、彩伞街(index 10)、古镇地图(index 11)、水巷摇橹船(index 12)，形成完整的游览体验。",
        #             "单图展示锦溪古镇标志性古桥与游客(index 13)，突出人文与景观的结合。",
        #             "展示锦溪古镇的水上交通，将摇橹船近景(index 14)置于顶部，古桥远景(index 16)置于底部，形成动静结合的画面。",
        #             "单图展示江南水乡的标志性摇橹船水巷景(index 4)，强化视频的核心意境。"
        #         ]
        #     },
        #     "message_id": "3795a129-dc1d-4e39-a8e1-0b930b055050",
        #     "session_id": "123"
        # })
        # 风格选择
        await event_manager.send_event(state=state, event="xhs_style_result", data={
            "message": "✅ 视频文案风格分析完成~",
            "message_id": "18caec0d-72cc-4dad-a59e-836431ec681d",
            "xhs_style_result": {
                "原有视频风格": [
                    "这是一段轻松亲切的城市探索类文案，整体风格以口语化、信息密集、路线清晰为核心。文案用词通俗直白，像朋友带路般娓娓道来，细致描述每一站的交通方式、美食体验和打卡亮点，节奏紧凑但不急促，兼顾实用性与生活趣味。情感基调积极，带有分享与推荐的热情，容易激发读者的出行兴趣和互动欲望。非常适合改编为小红书的城市一日游攻略或生活记录类内容，面向喜欢旅行、美食和拍照打卡的年轻用户群体。建议保留其亲切的叙述语气、详细的路线与美食细节，并在小红书版本中加入图片/视频配合、emoji和互动提问，以增强平台的沉浸感与评论收藏潜力。"
                ],
                "🪄智能风格": [
                    "智能风格"
                ],
                "时尚潮流": [
                    "✨今季必入！这条牛仔裤我反复试了好几款，最后定下这条【品牌X】的街头感高腰直筒裤——版型超  OK，无论搭配小白鞋还是靴子都很 酷。今天出街全身照也拍给你们看了👇 \n\n👖版型：高腰＋直筒／长度刚好露脚踝 \n👟搭配：白TEE＋黑皮夹克＋链条包，瞬间街头风 \n💡小Tip：裤腿微宽能拉长腿部比例，150-160 cm 小姐妹也可尝试尺码S，脚踝露出＋高腰能显高很多~\n\n#今日穿搭 #街头风 #牛仔裤推荐",
                    "🔥这个秋冬最想推荐给你们的一款大衣——【品牌Y】的羊毛混纺翻领长大衣！我试穿了在冷气房＋户外4 小时，保暖＋版型完全没让人失望❤️ \n\n🧥面料：羊毛70%＋聚酯30%，手感厚实但不臃肿 \n📏版型：A 字型收腰＋直落，不挑身材 \n🎨颜色：驼色＋暗卡其两色，我选了暗卡其，更显气质＋低调 \n\n出门4小时，冷风也没让我打寒战～强烈推荐给怕冷＋想显气场的你。 \n\n#秋冬必备 #大衣穿搭 #显高显瘦"
                ],
                "清新文艺": [
                    "🍃午后·阳光刚好·在咖啡馆角落翻书 📖 \n\n这几天走心地整理了几本想读却一直被放置在书架角落的书。决定给自己一个慢下来、静下心来的下午。搭配今天的穿搭：米白色针织衫＋浅蓝牛仔＋白帆布鞋，干净、温柔、治愈感满满。 \n\n生活不一定要轰轰烈烈，有时候安静一页、一杯咖啡、一段文字，就足够。 \n\n#慢生活 #读书分享 #治愈系穿搭",
                    "☁️天空灰蓝、水泥灰、木质浅棕——这是我喜欢的调色盘。今天在家里小角落安排了一个迷你拍摄，借着窗外自然光，拍了几张植物＋笔记本＋手写的心情日记📔 \n\n手账里写着：‘当下最真实的自己，才是最值得托付的心。’ \n\n🌿小Tip：你也可以找一个周末的下午，关掉手机通知，只听窗外声响、喝杯茶、写几句心情，慢下来更能看到生活的美好。 \n\n#文艺日常 #手账控 #家居拍照分享"
                ]
            },
            "state": "{\"messages\": [], \"message_id\": \"18caec0d-72cc-4dad-a59e-836431ec681d\", \"session_id\": \"123\", \"debug\": true, \"jump_node\": \"xhs_style_node\"}",
            "jump_node": "vlm_choose"
        })
    except Exception as e:
        logger.exception(f"llm_node_error")
        await event_manager.send_event(
            state=state,
            event="error",
            data={"error": str(e), "traceback": traceback.format_exc()}
        )
        full_response = "抱歉，AI 回复时出现错误。"

    return Command(
        update={
            "messages": [AIMessage(content=full_response)],
        },
        goto=END,
    )
