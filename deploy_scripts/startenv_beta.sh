echo "start_env==>开始：$(date '+%Y-%m-%d %H:%M:%S') "

# 检查并加载环境变量文件
ENV_FILE=".env.beta"
if [ -f "$ENV_FILE" ]; then
    echo "加载环境配置文件: $ENV_FILE"
    export $(grep -v '^#' $ENV_FILE | xargs)
else
    echo "警告: 环境配置文件 $ENV_FILE 不存在，将使用默认配置"
    export APP_CODE_ENV_NAME="beta"
fi

# 创建 Python 3.11 环境
conda create -n py311 python=3.11 -y

# 初始化 Conda（仅首次需要）
conda init bash

# 重新加载 shell 配置
source ~/.bashrc

# 激活新环境
conda activate py311

conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge/
conda config --set show_channel_urls yes

# 安装 ffmpeg 和 OpenCV 相关依赖
echo "安装 ffmpeg 和相关依赖..."

# 优先使用系统包管理器安装 ffmpeg（更快更稳定）
if command -v apt-get &> /dev/null; then
    echo "使用 apt-get 安装 ffmpeg..."
    sudo apt-get update && sudo apt-get install -y ffmpeg
elif command -v yum &> /dev/null; then
    echo "使用 yum 安装 ffmpeg..."
    sudo yum install -y ffmpeg ffmpeg-devel
elif ! command -v ffmpeg &> /dev/null; then
    # 如果系统包管理器不可用且 ffmpeg 不存在，才使用 conda
    echo "使用 mamba 安装 ffmpeg（更快的依赖解决器）..."
    # 安装 mamba
    conda install -n base -c conda-forge mamba -y
    # 使用 mamba 安装 ffmpeg
    mamba install -c conda-forge ffmpeg -y
fi

# 验证 ffmpeg 安装
if command -v ffmpeg &> /dev/null; then
    echo "✓ ffmpeg 安装成功: $(ffmpeg -version | head -n 1)"
else
    echo "⚠ 警告: ffmpeg 安装失败，请手动安装"
    echo "  可以尝试: sudo apt-get install ffmpeg"
    echo "  或访问: https://ffmpeg.org/download.html"
fi


pip install uv -i http://devpi.corp.qunar.com/qunar/dev/+simple/ --trusted-host devpi.corp.qunar.com

uv pip install -r requirements.txt --index-url http://devpi.corp.qunar.com/qunar/dev/+simple/ --trusted-host devpi.corp.qunar.com --system

# 确保环境变量被设置（如果 .env 文件不存在的话）
if [ -z "$APP_CODE_ENV_NAME" ]; then
    export APP_CODE_ENV_NAME="beta"
fi

export RUN_CMD="python -m src.main"

echo "当前环境: $APP_CODE_ENV_NAME"
echo "start_env==>结束：$(date '+%Y-%m-%d %H:%M:%S') "
