#!/bin/bash

# 激活虚拟环境
source ../venv/bin/activate

# 安装依赖
pip install -r ../requirements.txt

# 运行基本功能测试
python test_client.py

# 运行数据库操作测试
python test_database.py

# 退出虚拟环境
deactivate