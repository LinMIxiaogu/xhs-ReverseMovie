import asyncio
import json  # <-- 新增：用于本地缓存
import logging
import os
import shutil
import sys
import uuid
from typing import List, Dict, Any, Tuple, Optional

# --- 核心依赖 ---
from PIL import Image, ImageDraw, ImageFont

from src.utils import collage_util

# --- 假设的外部服务 (来自您的代码) ---
# 您需要确保这些导入在您的项目中是有效的
try:
    from src.graph.event.manager import event_manager
    from src.service import obs_service
    from src.service.grid_image_service import GridImageService
except ImportError:
    print("警告: 无法导入项目特定的服务 (event_manager, obs_service, GridImageService)。")
    print("将使用模拟对象 (Mock) 进行演示。")

from src.service import obs_service

grid_service = GridImageService()  # 这是一个类，所以我们模拟它
State = Any
# --- 模拟结束 ---


logger = logging.getLogger(__name__)
# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 统一路径：项目根目录 + data/templates
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")
TEMPLATES_DIR = os.path.join(DATA_DIR, "templates")

# =============================================================================
# 1. 拼图参数映射 (保持不变)
# =============================================================================

COLLAGE_PARAM_MAPPING = {
    "create_collage_1_images": ["path_main"],
    "create_collage_2_images": ["path_top", "path_bottom"],
    "create_collage_3_images": ["path_top_hero", "path_bottom_left", "path_bottom_right"],
    "create_collage_4_images": ["path_tl", "path_tr", "path_bl", "path_br"],
    "create_collage_5_images": ["path_hero", "path_thumb1", "path_thumb2", "path_thumb3", "path_thumb4"],
    "create_collage_6_images": ["path_r1c1", "path_r1c2", "path_r2c1", "path_r2c2", "path_r3c1", "path_r3c2"],
    "create_collage_7_images": ["path_hero", "path_t1", "path_t2", "path_t3", "path_b1", "path_b2", "path_b3"],
    "create_collage_8_images": ["path_t1", "path_t2", "path_t3", "path_m1", "path_m2", "path_b1", "path_b2", "path_b3"],
    "create_collage_9_images": ["path_hero", "path_g1", "path_g2", "path_g3", "path_g4", "path_g5", "path_g6",
                                "path_g7", "path_g8"],
    "create_collage_9_images_3x3": [
        "path_r1c1", "path_r1c2", "path_r1c3",
        "path_r2c1", "path_r2c2", "path_r2c3",
        "path_r3c1", "path_r3c2", "path_r3c3",
    ],
}

# =============================================================================
# 2. (新增) 拼图模板元数据 (Request 2)
# =============================================================================

# (新增) 模板元数据
TEMPLATE_METADATA = [
    {
        "key": "create_collage_1_images",
        "title": "1 图 - 单图全屏",
        "num": 1,
        "template_function": "generate_template_1_images",
        "img": None
    },
    {
        "key": "create_collage_2_images",
        "title": "2 图 - 上下布局",
        "num": 2,
        "template_function": "generate_template_2_images",
        "img": None  # 将在初始化时填充
    },
    {
        "key": "create_collage_3_images",
        "title": "3 图 - 顶部主图+底部两图",
        "num": 3,
        "template_function": "generate_template_3_images",
        "img": None
    },
    {
        "key": "create_collage_4_images",
        "title": "4 图 - 2x2 网格",
        "num": 4,
        "template_function": "generate_template_4_images",
        "img": None
    },
    {
        "key": "create_collage_5_images",
        "title": "5 图 - 顶部主图",
        "num": 5,
        "template_function": "generate_template_5_images",
        "img": None
    },
    {
        "key": "create_collage_6_images",
        "title": "6 图 - 2x3 网格",
        "num": 6,
        "template_function": "generate_template_6_images",
        "img": None
    },
    {
        "key": "create_collage_7_images",
        "title": "7 图 - 中间主图",
        "num": 7,
        "template_function": "generate_template_7_images",
        "img": None
    },
    {
        "key": "create_collage_8_images",
        "title": "8 图 - 3-2-3 布局",
        "num": 8,
        "template_function": "generate_template_8_images",
        "img": None
    },
    {
        "key": "create_collage_9_images",
        "title": "9 图 - 顶部主图+网格",
        "num": 9,
        "template_function": "generate_template_9_images",
        "img": None
    },
    {
        "key": "create_collage_9_images_3x3",
        "title": "9 图 - 3x3 九宫格",
        "num": 9,
        "template_function": "generate_template_9_images_3x3",
        "img": None
    }
]

# (新增) 用于缓存模板数据的全局变量
_COLLAGE_TEMPLATE_CACHE: Optional[List[Dict[str, Any]]] = None
# 统一将模板缓存 JSON 存储到项目根目录下的 data/templates
_COLLAGE_CACHE_FILE = os.path.join(TEMPLATES_DIR, "collage_templates.json")


# =============================================================================
# 3. 辅助函数 (保持不变)
# =============================================================================

def resize_and_crop_to_fill(img, target_size):
    # ... (您的代码保持不变) ...
    target_width, target_height = int(target_size[0]), int(target_size[1])
    if target_width <= 0 or target_height <= 0:
        logger.warning(f"警告：目标尺寸无效 ({target_width}x{target_height})。使用默认 100x100。")
        target_width, target_height = 100, 100
    img_ratio = img.width / img.height
    target_ratio = target_width / target_height
    try:
        if img_ratio > target_ratio:
            new_height = target_height
            new_width = int(new_height * img_ratio)
            img = img.resize((new_width, new_height), Image.LANCZOS)
            left = (new_width - target_width) / 2
            img = img.crop((left, 0, left + target_width, target_height))
        else:
            new_width = target_width
            new_height = int(new_width / img_ratio)
            if new_height == 0: new_height = 1
            img = img.resize((new_width, new_height), Image.LANCZOS)
            top = (new_height - target_height) / 2
            img = img.crop((0, top, target_width, top + target_height))
    except (ValueError, OSError) as e:
        logger.error(f"错误：调整图片大小时出错 (img_size={img.size}, target={target_size}): {e}")
        img = Image.new('RGB', (target_width, target_height), (200, 200, 200))
    return img


def _load_images(paths):
    # ... (您的代码保持不变) ...
    images = []
    all_loaded = True
    for path in paths:
        if not path or not os.path.exists(path):
            logger.error(f"错误：找不到图片路径 {path}。")
            all_loaded = False
            continue
        try:
            img = Image.open(path).convert('RGB')
            images.append(img)
        except Exception as e:
            logger.warning(f"警告：加载图片 {path} 失败: {e}")
            all_loaded = False
    return images, all_loaded


def _save_canvas(canvas, output_path):
    # ... (您的代码保持不变) ...
    try:
        canvas.save(output_path, quality=95)
        logger.info(f"拼图成功！已保存至: {output_path}")
    except Exception as e:
        logger.error(f"错误：保存拼图失败: {e}")


# =============================================================================
# 4. 核心拼图函数 (1-9) (保持不变)
# (签名保持 'path_hero', 'path_tl' 等, 以兼容现有逻辑)
# =============================================================================

def create_collage_1_images(path_main, output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    paths = [path_main]
    images, loaded = _load_images(paths)
    if not loaded or len(images) != 1:
        logger.error("错误：单图布局需要1张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    target_size = (CANVAS_WIDTH, CANVAS_HEIGHT)
    img_main = resize_and_crop_to_fill(images[0], target_size)
    canvas.paste(img_main, (0, 0))
    _save_canvas(canvas, output_path)


def create_collage_2_images(path_top, path_bottom, output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    images, loaded = _load_images([path_top, path_bottom])
    if not loaded or len(images) != 2:
        logger.error("错误：2图拼图需要2张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    cell_w = CANVAS_WIDTH
    cell_h = (CANVAS_HEIGHT - MARGIN) // 2
    img_top = resize_and_crop_to_fill(images[0], (cell_w, cell_h))
    canvas.paste(img_top, (0, 0))
    img_bottom = resize_and_crop_to_fill(images[1], (cell_w, cell_h))
    canvas.paste(img_bottom, (0, cell_h + MARGIN))
    _save_canvas(canvas, output_path)


def create_collage_3_images(path_top_hero, path_bottom_left, path_bottom_right, output_path, bg_color=(255, 255, 255)):
    """
    新布局：顶部主图 + 底部两图并排；仅保留图片之间的间距。

    参数映射:
    - path_top_hero: 顶部主图（横向）
    - path_bottom_left: 底部左图
    - path_bottom_right: 底部右图
    """
    images, loaded = _load_images([path_top_hero, path_bottom_left, path_bottom_right])
    if not loaded or len(images) != 3:
        logger.error("错误：3图拼图需要3张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 3
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)

    # 顶部主图占 60% 高度
    hero_h = int(CANVAS_HEIGHT * 0.60)
    hero_w = CANVAS_WIDTH
    img_hero = resize_and_crop_to_fill(images[0], (hero_w, hero_h))
    canvas.paste(img_hero, (0, 0))

    # 底部两图并排（仅中间与与主图之间留间距）
    cell_w = (CANVAS_WIDTH - MARGIN) // 2
    cell_h = CANVAS_HEIGHT - hero_h - MARGIN
    bottom_y = hero_h + MARGIN

    img_bl = resize_and_crop_to_fill(images[1], (cell_w, cell_h))
    canvas.paste(img_bl, (0, bottom_y))

    img_br = resize_and_crop_to_fill(images[2], (cell_w, cell_h))
    canvas.paste(img_br, (cell_w + MARGIN, bottom_y))
    _save_canvas(canvas, output_path)


def create_collage_4_images(path_tl, path_tr, path_bl, path_br, output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    images, loaded = _load_images([path_tl, path_tr, path_bl, path_br])
    if not loaded or len(images) != 4:
        logger.error("错误：4图拼图需要4张有效的图片。")
        return
    CANVAS_WIDTH = 1000
    CANVAS_HEIGHT = 1000
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    cell_w = (CANVAS_WIDTH - MARGIN) // 2
    cell_h = (CANVAS_HEIGHT - MARGIN) // 2
    x1 = 0
    x2 = cell_w + MARGIN
    y1 = 0
    y2 = cell_h + MARGIN
    img_tl = resize_and_crop_to_fill(images[0], (cell_w, cell_h))
    canvas.paste(img_tl, (x1, y1))
    img_tr = resize_and_crop_to_fill(images[1], (cell_w, cell_h))
    canvas.paste(img_tr, (x2, y1))
    img_bl = resize_and_crop_to_fill(images[2], (cell_w, cell_h))
    canvas.paste(img_bl, (x1, y2))
    img_br = resize_and_crop_to_fill(images[3], (cell_w, cell_h))
    canvas.paste(img_br, (x2, y2))
    _save_canvas(canvas, output_path)


def create_collage_5_images(path_hero, path_thumb1, path_thumb2, path_thumb3, path_thumb4, output_path,
                            bg_color=(255, 255, 255)):
    # 顶部主图 + 下方 2x2 网格
    paths = [path_hero, path_thumb1, path_thumb2, path_thumb3, path_thumb4]
    images, loaded = _load_images(paths)
    if not loaded or len(images) != 5:
        logger.error("错误：5图拼图需要5张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)

    # 顶部主图
    hero_w = CANVAS_WIDTH
    hero_h = 1200
    img_hero = resize_and_crop_to_fill(images[0], (hero_w, hero_h))
    canvas.paste(img_hero, (0, 0))

    # 下方 2x2 网格
    grid_y = hero_h + MARGIN
    grid_h = CANVAS_HEIGHT - hero_h - MARGIN
    cell_w = (CANVAS_WIDTH - MARGIN) // 2
    cell_h = (grid_h - MARGIN) // 2

    # 左上
    img_tl = resize_and_crop_to_fill(images[1], (cell_w, cell_h))
    canvas.paste(img_tl, (0, grid_y))
    # 右上
    img_tr = resize_and_crop_to_fill(images[2], (cell_w, cell_h))
    canvas.paste(img_tr, (cell_w + MARGIN, grid_y))
    # 左下
    img_bl = resize_and_crop_to_fill(images[3], (cell_w, cell_h))
    canvas.paste(img_bl, (0, grid_y + cell_h + MARGIN))
    # 右下
    img_br = resize_and_crop_to_fill(images[4], (cell_w, cell_h))
    canvas.paste(img_br, (cell_w + MARGIN, grid_y + cell_h + MARGIN))

    _save_canvas(canvas, output_path)


def create_collage_6_images(path_r1c1, path_r1c2,
                            path_r2c1, path_r2c2,
                            path_r3c1, path_r3c2,
                            output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    paths = [path_r1c1, path_r1c2, path_r2c1, path_r2c2, path_r3c1, path_r3c2]
    images, loaded = _load_images(paths)
    if not loaded or len(images) != 6:
        logger.error("错误：6图拼图需要6张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    cell_w = (CANVAS_WIDTH - MARGIN) // 2
    cell_h = (CANVAS_HEIGHT - 2 * MARGIN) // 3
    img_index = 0
    for r in range(3):  # 3 行
        for c in range(2):  # 2 列
            x = c * (cell_w + MARGIN)
            y = r * (cell_h + MARGIN)
            img_cell = resize_and_crop_to_fill(images[img_index], (cell_w, cell_h))
            canvas.paste(img_cell, (x, y))
            img_index += 1
    _save_canvas(canvas, output_path)


def create_collage_7_images(path_hero, path_t1, path_t2, path_t3, path_b1, path_b2, path_b3, output_path,
                            bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    paths = [path_hero, path_t1, path_t2, path_t3, path_b1, path_b2, path_b3]
    images, loaded = _load_images(paths)
    if not loaded or len(images) != 7:
        logger.error("错误：7图拼图需要7张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    hero_h = 1000
    thumb_h = (CANVAS_HEIGHT - 2 * MARGIN - hero_h) // 2
    thumb_w = (CANVAS_WIDTH - 2 * MARGIN) // 3
    y_top = 0
    for i in range(3):
        x = i * (thumb_w + MARGIN)
        img_cell = resize_and_crop_to_fill(images[i + 1], (thumb_w, thumb_h))
        canvas.paste(img_cell, (x, y_top))
    y_hero = thumb_h + MARGIN
    hero_w = CANVAS_WIDTH
    img_hero = resize_and_crop_to_fill(images[0], (hero_w, hero_h))
    canvas.paste(img_hero, (0, y_hero))
    y_bottom = y_hero + hero_h + MARGIN
    for i in range(3):
        x = i * (thumb_w + MARGIN)
        img_cell = resize_and_crop_to_fill(images[i + 4], (thumb_w, thumb_h))
        canvas.paste(img_cell, (x, y_bottom))
    _save_canvas(canvas, output_path)


def create_collage_8_images(path_t1, path_t2, path_t3,
                            path_m1, path_m2,
                            path_b1, path_b2, path_b3,
                            output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    paths = [path_t1, path_t2, path_t3, path_m1, path_m2, path_b1, path_b2, path_b3]
    images, loaded = _load_images(paths)
    if not loaded or len(images) != 8:
        logger.error("错误：8图拼图需要8张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    h_mid = 800
    h_side = (CANVAS_HEIGHT - h_mid - 2 * MARGIN) // 2
    w_3_cell = (CANVAS_WIDTH - 2 * MARGIN) // 3
    w_2_cell = (CANVAS_WIDTH - MARGIN) // 2
    y_top = 0
    img_index = 0
    for c in range(3):
        x = c * (w_3_cell + MARGIN)
        img_cell = resize_and_crop_to_fill(images[img_index], (w_3_cell, h_side))
        canvas.paste(img_cell, (x, y_top))
        img_index += 1
    y_mid = h_side + MARGIN
    for c in range(2):
        x = c * (w_2_cell + MARGIN)
        img_cell = resize_and_crop_to_fill(images[img_index], (w_2_cell, h_mid))
        canvas.paste(img_cell, (x, y_mid))
        img_index += 1
    y_bottom = y_mid + h_mid + MARGIN
    for c in range(3):
        x = c * (w_3_cell + MARGIN)
        img_cell = resize_and_crop_to_fill(images[img_index], (w_3_cell, h_side))
        canvas.paste(img_cell, (x, y_bottom))
        img_index += 1
    _save_canvas(canvas, output_path)


def create_collage_9_images(path_hero, path_g1, path_g2, path_g3, path_g4, path_g5, path_g6, path_g7, path_g8,
                            output_path, bg_color=(255, 255, 255)):
    """原布局：顶部主图 + 底部 4x2 网格。"""
    paths = [path_hero, path_g1, path_g2, path_g3, path_g4,
             path_g5, path_g6, path_g7, path_g8]
    images, loaded = _load_images(paths)
    if not loaded or len(images) != 9:
        logger.error("错误：9图拼图需要9张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)

    # 顶部主图
    hero_w = CANVAS_WIDTH
    hero_h = 1100
    hero_img = resize_and_crop_to_fill(images[0], (hero_w, hero_h))
    canvas.paste(hero_img, (0, 0))

    # 底部 4x2 网格
    grid_top_y = hero_h
    grid_height = CANVAS_HEIGHT - grid_top_y
    cols, rows = 4, 2
    # 仅内部间距：横向为 (cols-1) 个，纵向为 与主图之间1个 + 行间 (rows-1) 个
    cell_w = (CANVAS_WIDTH - (cols - 1) * MARGIN) // cols
    cell_h = (CANVAS_HEIGHT - hero_h - rows * MARGIN) // rows

    img_index = 1
    for r in range(rows):
        for c in range(cols):
            x = c * (cell_w + MARGIN)
            y = grid_top_y + MARGIN + r * (cell_h + MARGIN)
            img_cell = resize_and_crop_to_fill(images[img_index], (cell_w, cell_h))
            canvas.paste(img_cell, (x, y))
            img_index += 1
    _save_canvas(canvas, output_path)


def create_collage_9_images_3x3(path_r1c1, path_r1c2, path_r1c3,
                                path_r2c1, path_r2c2, path_r2c3,
                                path_r3c1, path_r3c2, path_r3c3,
                                output_path, bg_color=(255, 255, 255)):
    """新增：标准 3x3 九宫格。"""
    paths = [
        path_r1c1, path_r1c2, path_r1c3,
        path_r2c1, path_r2c2, path_r2c3,
        path_r3c1, path_r3c2, path_r3c3,
    ]
    images, loaded = _load_images(paths)
    if not loaded or len(images) != 9:
        logger.error("错误：9图拼图需要9张有效的图片。")
        return
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)

    # 仅内部间距：3列有2个间距，3行有2个间距
    cell_w = (CANVAS_WIDTH - 2 * MARGIN) // 3
    cell_h = (CANVAS_HEIGHT - 2 * MARGIN) // 3

    img_index = 0
    for r in range(3):
        for c in range(3):
            x = c * (cell_w + MARGIN)
            y = r * (cell_h + MARGIN)
            img_cell = resize_and_crop_to_fill(images[img_index], (cell_w, cell_h))
            canvas.paste(img_cell, (x, y))
            img_index += 1
    _save_canvas(canvas, output_path)


# =============================================================================
# 6.1 (新增) 统一的 List 入参拼图函数包装器 (满足 Request 1)
# =============================================================================

def create_collage_1_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 1:
        logger.error("错误：单图布局需要1张有效的图片。")
        return
    return create_collage_1_images(image_paths[0], output_path, bg_color)


def create_collage_2_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 2:
        logger.error("错误：2图拼图需要2张有效的图片。")
        return
    return create_collage_2_images(image_paths[0], image_paths[1], output_path, bg_color)


def create_collage_3_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 3:
        logger.error("错误：3图拼图需要3张有效的图片。")
        return
    return create_collage_3_images(image_paths[0], image_paths[1], image_paths[2], output_path, bg_color)


def create_collage_4_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 4:
        logger.error("错误：4图拼图需要4张有效的图片。")
        return
    return create_collage_4_images(image_paths[0], image_paths[1], image_paths[2], image_paths[3], output_path,
                                   bg_color)


def create_collage_5_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 5:
        logger.error("错误：5图拼图需要5张有效的图片。")
        return
    return create_collage_5_images(image_paths[0], image_paths[1], image_paths[2], image_paths[3], image_paths[4],
                                   output_path, bg_color)


def create_collage_6_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 6:
        logger.error("错误：6图拼图需要6张有效的图片。")
        return
    return create_collage_6_images(image_paths[0], image_paths[1], image_paths[2], image_paths[3], image_paths[4],
                                   image_paths[5], output_path, bg_color)


def create_collage_7_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 7:
        logger.error("错误：7图拼图需要7张有效的图片。")
        return
    return create_collage_7_images(image_paths[0], image_paths[1], image_paths[2], image_paths[3], image_paths[4],
                                   image_paths[5], image_paths[6], output_path, bg_color)


def create_collage_8_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 8:
        logger.error("错误：8图拼图需要8张有效的图片。")
        return
    return create_collage_8_images(image_paths[0], image_paths[1], image_paths[2], image_paths[3], image_paths[4],
                                   image_paths[5], image_paths[6], image_paths[7], output_path, bg_color)


def create_collage_9_images_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 9:
        logger.error("错误：9图拼图需要9张有效的图片。")
        return
    return create_collage_9_images(image_paths[0], image_paths[1], image_paths[2], image_paths[3], image_paths[4],
                                   image_paths[5], image_paths[6], image_paths[7], image_paths[8], output_path,
                                   bg_color)


def create_collage_9_images_3x3_list(image_paths: List[str], output_path: str, bg_color=(255, 255, 255)):
    if len(image_paths) < 9:
        logger.error("错误：9图拼图需要9张有效的图片。")
        return
    return create_collage_9_images_3x3(
        image_paths[0], image_paths[1], image_paths[2],
        image_paths[3], image_paths[4], image_paths[5],
        image_paths[6], image_paths[7], image_paths[8],
        output_path, bg_color
    )


# 统一映射：key -> List入参版本的拼图函数
COLLAGE_FUNCTIONS_LIST = {
    "create_collage_1_images": create_collage_1_images_list,
    "create_collage_2_images": create_collage_2_images_list,
    "create_collage_3_images": create_collage_3_images_list,
    "create_collage_4_images": create_collage_4_images_list,
    "create_collage_5_images": create_collage_5_images_list,
    "create_collage_6_images": create_collage_6_images_list,
    "create_collage_7_images": create_collage_7_images_list,
    "create_collage_8_images": create_collage_8_images_list,
    "create_collage_9_images": create_collage_9_images_list,
    "create_collage_9_images_3x3": create_collage_9_images_3x3_list,
}


def _is_url(s: str) -> bool:
    return isinstance(s, str) and (s.startswith("http://") or s.startswith("https://"))


async def _normalize_image_inputs(image_list: List[str], unique_id: str) -> List[str]:
    """
    将混合输入 (本地路径/URL) 统一转换为本地路径列表。
    URL 会通过 GridImageService 下载到本地，已存在的本地路径直接使用。
    """
    local_dir = os.path.join("..", "data", "collage_img", unique_id, "inputs")
    os.makedirs(local_dir, exist_ok=True)

    grid_service = GridImageService()
    normalized: List[str] = []
    download_tasks: List[asyncio.Future] = []
    download_indices: List[int] = []

    for i, src in enumerate(image_list):
        if _is_url(src):
            base_name = os.path.basename(src.split('?')[0]) or f"image_{i}.jpg"
            safe_base_name = "".join(c for c in base_name if c.isalnum() or c in ('.', '_', '-'))
            filename = f"input_{i:03d}_{safe_base_name}"
            if not os.path.splitext(filename)[1]:
                filename += ".jpg"
            download_tasks.append(grid_service.download_image_from_url(src, filename))
            download_indices.append(i)
            normalized.append("")  # 占位，稍后填充
        else:
            if not os.path.exists(src):
                logger.error(f"本地图片路径不存在: {src}")
                normalized.append("")
            else:
                normalized.append(src)

    if download_tasks:
        try:
            results = await asyncio.gather(*download_tasks)
            for idx, local_path in zip(download_indices, results):
                normalized[idx] = local_path
        except Exception as e:
            logger.error(f"下载图片时发生错误: {e}")

    # 过滤掉失败的项
    final_paths = [p for p in normalized if p]
    return final_paths


async def create_collage_by_key(
        image_list: List[str],
        key: str,
        state: 'State' = None,
        message_id: str = None
) -> Dict[str, Any]:
    """
    (新) 统一API：传入图片列表(List)和key，执行对应拼图并上传到OSS，返回OSS链接。
    兼容本地路径和URL混合输入。
    """
    if not message_id:
        message_id = str(uuid.uuid4())

    if key not in COLLAGE_FUNCTIONS_LIST:
        logger.error(f"[{message_id}] 未知的拼图key: {key}")
        return {"success": False, "error": "Unknown collage key", "obs_url": None}

    # 校验数量要求
    expected_item = next((m for m in TEMPLATE_METADATA if m["key"] == key), None)
    required_num = expected_item["num"] if expected_item else len(image_list)

    unique_id = str(uuid.uuid4())[:8]
    output_dir = os.path.join(DATA_DIR, "collage_img", unique_id, "output")
    os.makedirs(output_dir, exist_ok=True)

    # 归一化输入到本地路径
    local_paths = await _normalize_image_inputs(image_list, unique_id)
    if len(local_paths) < required_num:
        logger.error(f"[{message_id}] 图片数量不足: 需要 {required_num}，实际 {len(local_paths)}")
        return {"success": False, "error": "Insufficient images", "obs_url": None}

    # 截取到指定数量
    local_paths = local_paths[:required_num]

    output_filename = f"collage_final_{key}_{unique_id}.jpg"
    output_path = os.path.join(output_dir, output_filename)

    try:
        func = COLLAGE_FUNCTIONS_LIST[key]
        await asyncio.to_thread(func, local_paths, output_path)
        if not os.path.exists(output_path):
            raise RuntimeError("拼图函数执行完毕，但未生成输出文件。")
    except Exception as e:
        logger.error(f"[{message_id}] 生成拼图失败: {e}", exc_info=True)
        return {"success": False, "error": f"Collage generation failed: {e}", "obs_url": None}

    # 上传到OSS
    if state and event_manager:
        await event_manager.send_event(state, "collage_node_stream",
                                       {"message": "正在上传拼图...", "progress": 80, "message_id": message_id})
    obs_url = await obs_service.upload_file(output_path)
    if not obs_url:
        logger.error(f"[{message_id}] OBS 上传失败。")
        return {"success": False, "error": "OBS upload failed", "obs_url": None, "local_path": output_path}

    if state and event_manager:
        await event_manager.send_event(state, "collage_node_stream",
                                       {"message": f"拼图完成: {key}", "progress": 100, "message_id": message_id,
                                        "collage_info": {"key": key, "obs_url": obs_url}})

    return {"success": True, "obs_url": obs_url, "local_path": output_path}


# =============================================================================
# 5. 模板生成函数 (保持不变)
# (这些函数现在被 'initialize_collage_templates' 内部调用)
# =============================================================================

def _get_font(size: int = 150) -> ImageFont.FreeTypeFont:
    # ... (您的代码保持不变) ...
    try:
        font_path = "arial.ttf"
        if not os.path.exists(font_path):
            font_path = "/System/Library/Fonts/Helvetica.ttc"
        if not os.path.exists(font_path):
            font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        return ImageFont.truetype(font_path, size)
    except Exception:
        logger.warning(f"无法加载系统字体，回退到默认字体。")
        try:
            return ImageFont.load_default(size)
        except AttributeError:
            return ImageFont.load_default()


def _draw_template_cell(draw: ImageDraw.ImageDraw, rect: Tuple[int, int, int, int], text: str,
                        font: ImageFont.FreeTypeFont, **kwargs):
    # ... (您的代码保持不变) ...
    fill_color = kwargs.get("fill_color", (230, 230, 230))
    outline_color = kwargs.get("outline_color", (255, 255, 255))
    text_color = kwargs.get("text_color", (150, 150, 150))
    draw.rectangle(rect, fill=fill_color, outline=outline_color, width=2)
    x, y, x2, y2 = rect
    w, h = x2 - x, y2 - y
    try:
        bbox = font.getbbox(text)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
    except AttributeError:
        text_w, text_h = font.getsize(text)
    text_x = x + (w - text_w) / 2
    text_y = y + (h - text_h) / 2
    draw.text((text_x, text_y), text, fill=text_color, font=font)


def generate_template_1_images(output_path, bg_color=(255, 255, 255)):
    """单图模板：整幅画布为一个占位格，标注“1”。"""
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font = _get_font(300)
    _draw_template_cell(draw, (0, 0, CANVAS_WIDTH, CANVAS_HEIGHT), "1", font)
    _save_canvas(canvas, output_path)


def generate_template_2_images(output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font = _get_font(200)
    cell_w = CANVAS_WIDTH
    cell_h = (CANVAS_HEIGHT - MARGIN) // 2
    _draw_template_cell(draw, (0, 0, cell_w, cell_h), "1", font)
    _draw_template_cell(draw, (0, cell_h + MARGIN, cell_w, cell_h + MARGIN + cell_h), "2", font)
    _save_canvas(canvas, output_path)


def generate_template_3_images(output_path, bg_color=(255, 255, 255)):
    """模板：顶部主图 + 底部两图并排；仅内部间距。"""
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 3
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font_hero = _get_font(250)
    font_bottom = _get_font(180)

    # 顶部主图占位
    hero_h = int(CANVAS_HEIGHT * 0.60)
    hero_w = CANVAS_WIDTH
    _draw_template_cell(draw, (0, 0, hero_w, hero_h), "1", font_hero)

    # 底部两图占位
    cell_w = (CANVAS_WIDTH - MARGIN) // 2
    cell_h = CANVAS_HEIGHT - hero_h - MARGIN
    bottom_y = hero_h + MARGIN
    _draw_template_cell(draw, (0, bottom_y, cell_w, bottom_y + cell_h), "2", font_bottom)
    _draw_template_cell(draw, (cell_w + MARGIN, bottom_y, cell_w + MARGIN + cell_w, bottom_y + cell_h), "3",
                        font_bottom)
    _save_canvas(canvas, output_path)


def generate_template_4_images(output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    CANVAS_WIDTH = 1000
    CANVAS_HEIGHT = 1000
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font = _get_font(150)
    cell_w = (CANVAS_WIDTH - MARGIN) // 2
    cell_h = (CANVAS_HEIGHT - MARGIN) // 2
    x1, y1 = 0, 0
    x2, y2 = cell_w + MARGIN, cell_h + MARGIN
    _draw_template_cell(draw, (x1, y1, x1 + cell_w, y1 + cell_h), "1", font)
    _draw_template_cell(draw, (x2, y1, x2 + cell_w, y1 + cell_h), "2", font)
    _draw_template_cell(draw, (x1, y2, x1 + cell_w, y2 + cell_h), "3", font)
    _draw_template_cell(draw, (x2, y2, x2 + cell_w, y2 + cell_h), "4", font)
    _save_canvas(canvas, output_path)


def generate_template_5_images(output_path, bg_color=(255, 255, 255)):
    # 顶部主图 + 下方 2x2 网格 模板
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font_large = _get_font(250)
    font_small = _get_font(100)

    # 顶部主图
    hero_w = CANVAS_WIDTH
    hero_h = 1200
    _draw_template_cell(draw, (0, 0, hero_w, hero_h), "1", font_large)

    # 下方 2x2 网格
    grid_y = hero_h + MARGIN
    grid_h = CANVAS_HEIGHT - hero_h - MARGIN
    cell_w = (CANVAS_WIDTH - MARGIN) // 2
    cell_h = (grid_h - MARGIN) // 2

    # 左上(2)
    _draw_template_cell(draw, (0, grid_y, cell_w, grid_y + cell_h), "2", font_small)
    # 右上(3)
    _draw_template_cell(draw, (cell_w + MARGIN, grid_y, CANVAS_WIDTH, grid_y + cell_h), "3", font_small)
    # 左下(4)
    _draw_template_cell(draw, (0, grid_y + cell_h + MARGIN, cell_w, grid_y + 2 * cell_h + MARGIN), "4", font_small)
    # 右下(5)
    _draw_template_cell(draw, (cell_w + MARGIN, grid_y + cell_h + MARGIN, CANVAS_WIDTH, grid_y + 2 * cell_h + MARGIN),
                        "5", font_small)

    _save_canvas(canvas, output_path)


def generate_template_6_images(output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font = _get_font(150)
    cell_w = (CANVAS_WIDTH - MARGIN) // 2
    cell_h = (CANVAS_HEIGHT - 2 * MARGIN) // 3
    img_index = 0
    for r in range(3):
        for c in range(2):
            x = c * (cell_w + MARGIN)
            y = r * (cell_h + MARGIN)
            _draw_template_cell(draw, (x, y, x + cell_w, y + cell_h), str(img_index + 1), font)
            img_index += 1
    _save_canvas(canvas, output_path)


def generate_template_7_images(output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font_large = _get_font(200)
    font_small = _get_font(100)
    hero_h = 1000
    thumb_h = (CANVAS_HEIGHT - 2 * MARGIN - hero_h) // 2
    thumb_w = (CANVAS_WIDTH - 2 * MARGIN) // 3
    img_index = 2
    y_top = 0
    for i in range(3):
        x = i * (thumb_w + MARGIN)
        _draw_template_cell(draw, (x, y_top, x + thumb_w, y_top + thumb_h), str(img_index), font_small)
        img_index += 1
    y_hero = thumb_h + MARGIN
    hero_w = CANVAS_WIDTH
    _draw_template_cell(draw, (0, y_hero, hero_w, y_hero + hero_h), "1", font_large)
    y_bottom = y_hero + hero_h + MARGIN
    for i in range(3):
        x = i * (thumb_w + MARGIN)
        _draw_template_cell(draw, (x, y_bottom, x + thumb_w, y_bottom + thumb_h), str(img_index), font_small)
        img_index += 1
    _save_canvas(canvas, output_path)


def generate_template_8_images(output_path, bg_color=(255, 255, 255)):
    # ... (您的代码保持不变) ...
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font_small = _get_font(100)
    font_mid = _get_font(150)
    h_mid = 800
    h_side = (CANVAS_HEIGHT - h_mid - 2 * MARGIN) // 2
    w_3_cell = (CANVAS_WIDTH - 2 * MARGIN) // 3
    w_2_cell = (CANVAS_WIDTH - MARGIN) // 2
    y_top = 0
    img_index = 1
    for c in range(3):
        x = c * (w_3_cell + MARGIN)
        _draw_template_cell(draw, (x, y_top, x + w_3_cell, y_top + h_side), str(img_index), font_small)
        img_index += 1
    y_mid = h_side + MARGIN
    for c in range(2):
        x = c * (w_2_cell + MARGIN)
        _draw_template_cell(draw, (x, y_mid, x + w_2_cell, y_mid + h_mid), str(img_index), font_mid)
        img_index += 1
    y_bottom = y_mid + h_mid + MARGIN
    for c in range(3):
        x = c * (w_3_cell + MARGIN)
        _draw_template_cell(draw, (x, y_bottom, x + w_3_cell, y_bottom + h_side), str(img_index), font_small)
        img_index += 1
    _save_canvas(canvas, output_path)


def generate_template_9_images(output_path, bg_color=(255, 255, 255)):
    """模板：顶部主图 + 底部 4x2 网格。"""
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)

    font_hero = _get_font(160)
    font_grid = _get_font(120)

    # 顶部主图占位
    hero_w = CANVAS_WIDTH
    hero_h = 1100
    _draw_template_cell(draw, (0, 0, hero_w, hero_h), "1", font_hero)

    # 底部 4x2 网格占位
    grid_top_y = hero_h
    grid_height = CANVAS_HEIGHT - grid_top_y
    cols, rows = 4, 2
    cell_w = (CANVAS_WIDTH - (cols - 1) * MARGIN) // cols
    cell_h = (CANVAS_HEIGHT - hero_h - rows * MARGIN) // rows

    idx = 2
    for r in range(rows):
        for c in range(cols):
            x = c * (cell_w + MARGIN)
            y = grid_top_y + MARGIN + r * (cell_h + MARGIN)
            _draw_template_cell(draw, (x, y, x + cell_w, y + cell_h), str(idx), font_grid)
            idx += 1
    _save_canvas(canvas, output_path)


def generate_template_9_images_3x3(output_path, bg_color=(255, 255, 255)):
    """模板：标准 3x3 九宫格。"""
    CANVAS_WIDTH = 1800
    CANVAS_HEIGHT = 2400
    MARGIN = 0
    canvas = Image.new('RGB', (CANVAS_WIDTH, CANVAS_HEIGHT), bg_color)
    draw = ImageDraw.Draw(canvas)
    font_mid = _get_font(160)

    cell_w = (CANVAS_WIDTH - 2 * MARGIN) // 3
    cell_h = (CANVAS_HEIGHT - 2 * MARGIN) // 3

    idx = 1
    for r in range(3):
        for c in range(3):
            x = c * (cell_w + MARGIN)
            y = r * (cell_h + MARGIN)
            _draw_template_cell(draw, (x, y, x + cell_w, y + cell_h), str(idx), font_mid)
            idx += 1
    _save_canvas(canvas, output_path)


# =============================================================================
# 6. (新增) 模板初始化与获取 (Request 2)
# =============================================================================

async def initialize_collage_templates(
        # 统一将模板图片存储到项目根目录下的 data/templates
        output_dir: str = TEMPLATES_DIR,
        cache_file: str = _COLLAGE_CACHE_FILE,
        force_regenerate: bool = False
) -> List[Dict[str, Any]]:
    """
    (新) 初始化所有拼图模板。
    会生成模板图片, 上传到OSS, 并将元数据 (含OSS URL) 缓存到本地JSON文件。
    在项目启动时调用一次。
    """
    global _COLLAGE_TEMPLATE_CACHE

    # 1. 检查本地 JSON 缓存
    if not force_regenerate and os.path.exists(cache_file):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                _COLLAGE_TEMPLATE_CACHE = json.load(f)
            # 校验缓存是否包含所有模板键（避免旧缓存缺少新增的1图模板等）
            cached_keys = {item.get("key") for item in (_COLLAGE_TEMPLATE_CACHE or [])}
            expected_keys = {item.get("key") for item in TEMPLATE_METADATA}
            if expected_keys.issubset(cached_keys):
                logger.info(f"--- 从缓存文件加载模板数据: {cache_file} ---")
                return _COLLAGE_TEMPLATE_CACHE
            else:
                logger.info("缓存模板集合与期望不一致，触发重新生成。")
        except Exception as e:
            logger.warning(f"无法读取缓存文件 {cache_file}: {e}。将重新生成。")

    # 2. 如果缓存不存在或强制刷新，则重新生成
    logger.info(f"--- 正在 (重新) 生成所有拼图模板... ---")
    os.makedirs(output_dir, exist_ok=True)

    # 复制元数据以进行修改
    updated_metadata = [item.copy() for item in TEMPLATE_METADATA]

    current_module = sys.modules[__name__]

    for item in updated_metadata:
        key = item["key"]
        template_func_name = item["template_function"]

        if not hasattr(current_module, template_func_name):
            logger.error(f"模板生成失败: 找不到函数 {template_func_name} for key {key}")
            continue

        try:
            template_func = getattr(current_module, template_func_name)
            local_path = os.path.join(output_dir, f"{key}_template.jpg")

            # 在线程中运行Pillow代码
            await asyncio.to_thread(template_func, local_path)

            # 上传到OSS
            obs_url = await obs_service.upload_file(local_path)
            if obs_url:
                item["img"] = obs_url  # 填充OSS URL
                logger.info(f"模板 {key} 已生成并上传: {obs_url}")
            else:
                logger.error(f"模板 {key} 上传失败。")

        except Exception as e:
            logger.error(f"生成模板 {key} 时出错: {e}", exc_info=True)

    # 3. 保存到本地 JSON 缓存
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(updated_metadata, f, indent=2, ensure_ascii=False)
        logger.info(f"--- 模板数据已缓存到: {cache_file} ---")
    except Exception as e:
        logger.error(f"无法写入缓存文件 {cache_file}: {e}")

    # 4. 更新内存缓存并返回
    _COLLAGE_TEMPLATE_CACHE = updated_metadata
    return _COLLAGE_TEMPLATE_CACHE


async def get_collage_templates() -> List[Dict[str, Any]]:
    """
    (新) 获取所有拼图模板的元数据 (title, key, img, num)。
    如果模板未初始化，将自动运行初始化。
    """
    if _COLLAGE_TEMPLATE_CACHE is None:
        logger.info("模板缓存未命中，正在执行首次初始化...")
        await initialize_collage_templates()

    return _COLLAGE_TEMPLATE_CACHE


# =============================================================================
# 7. 核心API函数 (Request 3 / 保持不变)
# (此函数 'create_collage_from_urls' 已满足 Request 3 的所有要求)
# =============================================================================

async def _download_urls_to_local(
        image_urls: List[str],
        unique_id: str
) -> List[str]:
    """
    (新) 辅助函数：将一个简单的 URL 列表下载到本地。
    返回的本地路径列表与输入的 URL 列表一一对应。
    """
    local_dir = os.path.join("..", "data", "collage_img", unique_id, "inputs")
    os.makedirs(local_dir, exist_ok=True)

    # 使用 GridImageService（OBS）与通用HTTP下载（非OBS）
    grid_service = GridImageService()

    async def _download_and_place(index: int, url: str) -> str | None:
        """统一下载与落盘，返回最终本地路径（在 local_dir 下）。"""
        base_name = os.path.basename(url.split('?')[0])
        safe_base_name = "".join(c for c in base_name if c.isalnum() or c in ('.', '_', '-'))
        if not safe_base_name:
            safe_base_name = f"image_{index}.jpg"

        filename = f"input_{index:03d}_{safe_base_name}"
        if not os.path.splitext(filename)[1]:
            filename += ".jpg"

        target_path = os.path.join(local_dir, filename)

        # OBS 链接使用 GridImageService 下载到临时路径，再移动到目标目录
        if collage_util._is_oss_url(url):
            try:
                temp_path = await grid_service.download_image_from_url(url, filename)
            except Exception as e:
                logger.error(f"OBS 下载失败 (index={index}): {e}")
                return None
            if temp_path and os.path.exists(temp_path):
                try:
                    shutil.move(temp_path, target_path)
                    logger.info(f"图片 {index + 1} 已下载并移动到: {target_path}")
                    return target_path
                except Exception as e:
                    logger.error(f"移动文件失败: {temp_path} -> {target_path}, error: {e}")
                    return None
            else:
                logger.error(f"OBS 下载返回无效路径 (index={index}, url={url})")
                return None
        # 非 OBS 链接使用通用 HTTP 下载直接保存到目标目录
        else:
            try:
                success = await collage_util._download_http_image(url, target_path)
            except Exception as e:
                logger.error(f"HTTP 下载异常 (index={index}): {e}")
                return None
            if success and os.path.exists(target_path):
                logger.info(f"图片 {index + 1} 已下载到: {target_path}")
                return target_path
            else:
                logger.error(f"HTTP 下载失败 (index={index}, url={url})")
                return None

    # 并发下载
    tasks = [
        _download_and_place(i, url)
        for i, url in enumerate(image_urls)
    ]
    try:
        download_results = await asyncio.gather(*tasks)
    except Exception as e:
        logger.error(f"下载图片时发生错误: {e}")
        return []

    # 过滤成功的最终路径（已在 local_dir 下）
    successful_paths = [p for p in download_results if p and os.path.exists(p)]
    # 记录失败项
    for i, p in enumerate(download_results):
        if not p:
            logger.error(f"图片 {i + 1} 下载失败 (URL: {image_urls[i]})")

    return successful_paths


async def create_collage_from_urls(
        image_urls: List[str],
        function_name: str,
        state: 'State',
        message_id: str = None
) -> Dict[str, Any]:
    """
    (此函数满足 Request 3 的 API 要求)
    接收一个OSS URL列表 (List) 和一个函数名 (key)，执行完整的拼图流程。

    Args:
        image_urls (List[str]): 用户提供的OSS图片URL列表。
                               **列表顺序必须与函数参数顺序一致。**
        function_name (str): (key) 要调用的拼图函数名 (例如 "create_collage_5_images")。
        state (State): 状态对象。
        message_id (str): 消息ID。

    Returns:
        Dict[str, Any]: 包含 success, obs_url, 和 error (如果失败) 的字典。
    """
    if not message_id:
        message_id = str(uuid.uuid4())

    logger.info(f"[{message_id}] 收到拼图请求: {function_name}，包含 {len(image_urls)} 张图片。")

    # --- 1. 验证输入 ---
    if function_name not in COLLAGE_PARAM_MAPPING:
        logger.error(f"[{message_id}] 验证失败：未知的函数名 (key): {function_name}")
        return {"success": False, "error": "Unknown function name", "obs_url": None}

    expected_params = COLLAGE_PARAM_MAPPING[function_name]
    if len(image_urls) != len(expected_params):
        logger.error(f"[{message_id}] 验证失败：图片数量不匹配。")
        logger.error(f"    {function_name} 需要 {len(expected_params)} 张图片, 但收到了 {len(image_urls)} 张。")
        return {"success": False, "error": "Image count mismatch", "obs_url": None}

    # --- 2. 准备环境 ---
    unique_id = str(uuid.uuid4())[:8]
    output_dir = os.path.join(DATA_DIR, "collage_img", unique_id, "output")
    os.makedirs(output_dir, exist_ok=True)

    # --- 3. 下载图片 (Request 4) ---
    logger.info(f"[{message_id}] 正在下载 {len(image_urls)} 张图片...")
    if state and event_manager:  # 检查是否存在
        await event_manager.send_event(
            state, "collage_node_stream",
            {"message": "正在下载拼图所需图片...", "progress": 10, "message_id": message_id}
        )

    local_paths = await _download_urls_to_local(image_urls, unique_id)

    if len(local_paths) != len(image_urls):
        logger.error(f"[{message_id}] 下载失败：预期 {len(image_urls)} 张, 实际下载 {len(local_paths)} 张。")
        return {"success": False, "error": "Image download failed", "obs_url": None}

    # --- 4. 准备参数并执行 ---
    logger.info(f"[{message_id}] 下载完成。准备执行拼图...")
    if state and event_manager:
        await event_manager.send_event(
            state, "collage_node_stream",
            {"message": "正在生成拼图...", "progress": 50, "message_id": message_id}
        )

    # (Request 1 - 修正)
    # 将 local_paths 列表映射到函数所需的命名参数
    mapped_params = {}
    for i, param_name in enumerate(expected_params):
        mapped_params[param_name] = local_paths[i]

    output_filename = f"collage_final_{function_name}_{unique_id}.jpg"
    output_path = os.path.join(output_dir, output_filename)
    mapped_params["output_path"] = output_path

    try:
        current_module = sys.modules[__name__]
        collage_function = getattr(current_module, function_name)
        await asyncio.to_thread(collage_function, **mapped_params)

        if not os.path.exists(output_path):
            raise RuntimeError("拼图函数执行完毕，但未在预期路径生成输出文件。")

    except Exception as e:
        logger.error(f"[{message_id}] 拼图生成失败: {e}", exc_info=True)
        return {"success": False, "error": f"Collage generation failed: {e}", "obs_url": None}

    # --- 5. 上传结果 (Request 4) ---
    logger.info(f"[{message_id}] 拼图生成成功。正在上传到 OBS: {output_path}")
    if state and event_manager:
        await event_manager.send_event(
            state, "collage_node_stream",
            {"message": "正在上传拼图...", "progress": 80, "message_id": message_id}
        )

    # (Request 4) 使用 obs_service
    obs_url = await obs_service.upload_file(output_path)
    if not obs_url:
        logger.error(f"[{message_id}] OBS 上传失败。")
        return {"success": False, "error": "OBS upload failed", "obs_url": None, "local_path": output_path}

    # --- 6. 完成 (Request 3 - 返回 OSS 链接) ---
    logger.info(f"[{message_id}] 流程完毕！最终 OSS URL: {obs_url}")
    if state and event_manager:
        await event_manager.send_event(
            state, "collage_node_stream",
            {
                "message": f"拼图已生成: {function_name}",
                "progress": 100,
                "collage_info": {
                    "function_name": function_name,
                    "obs_url": obs_url,
                },
                "message_id": message_id
            }
        )

    # 返回包含 OSS 链接的字典
    return {"success": True, "obs_url": obs_url, "local_path": output_path}


# =============================================================================
# 8. 旧版 (LLM) 接口 (保持不变)
# (此函数 'process_collage_results' 依赖于命名参数，因此保持不变)
# =============================================================================

async def download_oss_images_to_local(video_frame_list, unique_id):
    """
    (您原有的函数)
    下载OSS图片到本地存储 (基于 video_frame_list 和 index)
    ...
    """
    logger.info(f"开始下载OSS图片到本地 (基于 video_frame_list)，唯一标识: {unique_id}")
    local_dir = os.path.join("..", "data", "collage_img", unique_id, "inputs")
    os.makedirs(local_dir, exist_ok=True)
    grid_service = GridImageService()  # (Request 4)
    index_to_path = {}

    tasks = []
    frames_to_process = []

    for frame in video_frame_list:
        index = frame.get("index")
        image_url = frame.get("image_url")
        if not image_url or index is None:
            logger.warning(f"帧 {index} 没有image_url或index")
            continue

        filename = f"frame_{index:03d}.jpg"
        tasks.append(grid_service.download_image_from_url(image_url, filename))
        frames_to_process.append(frame)

    try:
        download_results = await asyncio.gather(*tasks)
    except Exception as e:
        logger.error(f"下载时发生错误: {e}")
        return {}

    for frame, temp_path in zip(frames_to_process, download_results):
        index = frame.get("index")
        if temp_path and os.path.exists(temp_path):
            try:
                filename = os.path.basename(temp_path)
                target_path = os.path.join(local_dir, filename)
                shutil.move(temp_path, target_path)
                index_to_path[index] = target_path
                logger.info(f"帧 {index} 下载成功: {frame.get('image_url')} -> {target_path}")
            except Exception as e:
                logger.error(f"移动文件 {temp_path} 失败: {e}")
        else:
            logger.error(f"帧 {index} 下载失败: {frame.get('image_url')}")

    logger.info(f"图片下载完成，成功: {len(index_to_path)}/{len(video_frame_list)}")
    return index_to_path


async def run_templates() -> List[Dict[str, Any]]:
    """
    生成并获取拼图模板元数据，返回给前端使用的精简字段。
    字段：key、title、num、img(OSS URL)
    """
    # 强制重新生成，确保 img 字段为最新的 OSS 链接
    # await initialize_collage_templates(force_regenerate=True)
    templates = await get_collage_templates()

    # 只输出前端需要的字段
    fe_templates = [
        {
            "key": t.get("key"),
            "title": t.get("title"),
            "num": t.get("num"),
            "img": t.get("img"),
        }
        for t in templates
    ]
    return fe_templates


async def main():
    """主入口：输出模板元数据和 5 图拼图样例。"""
    # 1) 模板元数据（给前端）
    fe_templates = await run_templates()
    print("\n=== Collage Templates (Front-End) ===")
    print(json.dumps(fe_templates, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
