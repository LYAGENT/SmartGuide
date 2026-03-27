#!/bin/bash

# 运行微信登录和支付测试

# 获取脚本所在目录的绝对路径
SCRIPT_DIR=$(cd $(dirname $0); pwd)

# 确保脚本可执行
chmod +x $0

# 激活虚拟环境
source $SCRIPT_DIR/../venv/bin/activate

# 提示用户输入测试code
read -p "请输入小程序登录测试code: " test_code

# 替换测试文件中的测试code
sed -i "s/test_code_here/$test_code/g" $SCRIPT_DIR/test_client.py

echo "开始运行微信登录和支付测试..."

# 运行测试客户端
python $SCRIPT_DIR/test_client.py

# 恢复测试文件中的测试code
sed -i "s/$test_code/test_code_here/g" $SCRIPT_DIR/test_client.py

echo "测试完成!"