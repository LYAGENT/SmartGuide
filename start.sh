#!/bin/bash

dir_path=$(dirname "$0")
cd "$dir_path"

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 加载.env文件
if [ -f .env ]; then
    source .env
fi

# 启动nginx服务
# 检查nginx是否已安装
echo "正在检查并启动nginx服务..."
if command -v nginx &> /dev/null; then
    # 检查nginx是否已经在运行
    if pgrep -x "nginx" > /dev/null; then
        echo "nginx服务已经在运行中，尝试重启..."
        nginx -s reload
    else
        echo "启动nginx服务..."
        nginx
    fi
else
    echo "警告：未安装nginx服务，请手动安装并配置nginx"
fi

# 10分钟重启一次的循环
while true; do
    # 生成按天命名的日志文件名
    LOG_FILE="logs/nohup_$(date +%Y%m%d).log"
    
    # 检查是否有旧的Python进程在运行，如果有则停止
    OLD_PID=$(pgrep -f "python main.py")
    if [ ! -z "$OLD_PID" ]; then
        echo "正在停止旧的服务器进程: $OLD_PID"
        kill -9 $OLD_PID
        pkill -f uvicorn
        # 等待一段时间确保进程完全停止
        sleep 2
    fi
    
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 启动服务器，日志输出到 $LOG_FILE，10分钟后将自动重启"
    # 使用按天命名的日志文件
    python main.py >> "$LOG_FILE" 2>&1 &
    
    # 记录当前进程ID
    CURRENT_PID=$!
    echo "当前服务器进程ID: $CURRENT_PID"
    
    # 等待10分钟（600秒）
    sleep 600
done

# 退出虚拟环境
# deactivate  # 注意：服务器运行时不会执行到这一行
