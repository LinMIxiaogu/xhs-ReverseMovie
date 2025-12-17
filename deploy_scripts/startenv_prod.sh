echo "start_env==>开始：$(date '+%Y-%m-%d %H:%M:%S') "

# 重新加载 shell 配置
source ~/.bashrc

pip install uv -i http://devpi.corp.qunar.com/qunar/dev/+simple/ --trusted-host devpi.corp.qunar.com

uv pip install -r requirements.txt --index-url http://devpi.corp.qunar.com/qunar/dev/+simple/ --trusted-host devpi.corp.qunar.com --system

export APP_CODE_ENV_NAME="prod"

export RUN_CMD="python -m src.main"

echo "start_env==>结束：$(date '+%Y-%m-%d %H:%M:%S') "
