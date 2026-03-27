#!/bin/bash

# 查找占用端口8000的进程ID
PID=$(lsof -t -i:8000)

# 检查是否找到了进程ID
if [ -n "$PID" ]; then
    echo "找到占用端口8000的进程，PID: $PID"
    # 杀死进程
    kill -9 $PID
    echo "已杀死进程 $PID"
else
    # 如果lsof命令没有找到，尝试使用netstat命令
    echo "使用lsof未找到占用端口8000的进程，尝试使用netstat..."
    PID=$(netstat -tuln | grep :8000 | awk '{print $7}' | cut -d'/' -f1)
    if [ -n "$PID" ]; then
        echo "找到占用端口8000的进程，PID: $PID"
        kill -9 $PID
        echo "已杀死进程 $PID"
    else
        echo "未找到占用端口8000的进程"
    fi
fi
