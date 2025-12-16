echo "start_env==>开始：$(date '+%Y-%m-%d %H:%M:%S') "

# 创建 Python 3.11 环境
conda create -n py311 python=3.11 -y

# 初始化 Conda（仅首次需要）
conda init bash

# 重新加载 shell 配置
source ~/.bashrc

# 激活新环境
conda activate py311

pip install uv -i http://devpi.corp.qunar.com/qunar/dev/+simple/ --trusted-host devpi.corp.qunar.com

uv pip install -r requirements.txt --index-url http://devpi.corp.qunar.com/qunar/dev/+simple/ --trusted-host devpi.corp.qunar.com --system

export APP_CODE_ENV_NAME="beta"

export RUN_CMD="python src/main.py"

echo "start_env==>结束：$(date '+%Y-%m-%d %H:%M:%S') "
