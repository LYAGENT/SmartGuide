# 智能导游Server客户端测试代码

本目录包含用于测试智能导游Server API接口的客户端代码。这些测试代码旨在确保服务器的每个接口都能正常工作，并在服务器更新时提供快速验证。

## 目录结构
```
client/
├── test_client.py    # 客户端测试代码
├── test_database.py  # 客户端数据库测试代码
├── run_tests.sh      # 运行测试的脚本
└── README_CLIENT.md  # 客户端测试说明文档
```

## 测试代码说明
### test_client.py
这是一个Python类，封装了测试服务器API接口的方法：
- `test_root()`: 测试根路径接口
- `test_health()`: 测试健康检查接口
- `test_process_request(user_id, action, data)`: 测试请求处理接口

### test_database.py
这是一个Python类，封装了测试服务器数据库操作接口的方法：
- `test_create_user(user_info)`: 测试创建用户接口
- `test_recharge_account(user_id, amount)`: 测试账户充值接口
- `test_user_lifecycle(user_info, amount)`: 测试用户创建和充值的完整流程

### run_tests.sh
这是一个bash脚本，用于简化测试过程。它会：
1. 激活Python虚拟环境
2. 安装项目依赖
3. 运行测试代码
4. 退出虚拟环境

## 运行测试
### 前提条件
- 服务器已启动并运行
- Python 3.8+已安装

### 方法一：使用脚本运行
```bash
cd smart-tour-guide-server-python/client
chmod +x run_tests.sh
./run_tests.sh
```

### 方法二：手动运行
1. 激活虚拟环境
```bash
cd smart-tour-guide-server-python
source venv/bin/activate
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 运行测试
```bash
python client/test_client.py
```

## 维护测试代码
当服务器接口更新时，应相应地更新测试代码：

1. **添加新接口测试**：
   - 在相应的测试文件（`test_client.py`或`test_database.py`）中添加新的测试方法
   - 方法应包含适当的日志记录和错误处理
   - 在`__main__`部分添加对新方法的调用

2. **更新现有接口测试**：
   - 如果接口的URL、请求参数或响应格式发生变化，更新相应测试文件（`test_client.py`或`test_database.py`）中的测试方法
   - 确保测试数据与接口要求匹配

3. **数据库测试特别注意事项**：
   - 数据库相关的测试应特别注意清理测试数据，避免污染生产环境
   - 确保测试使用独立的测试数据库或事务回滚机制

3. **添加更多测试场景**：
   - 考虑添加边界条件测试
   - 添加错误处理测试
   - 添加性能测试（可选）

## 注意事项
- 确保在运行测试前启动服务器
- 测试代码中的日志级别可以根据需要调整
- 对于复杂的测试场景，可以考虑使用 pytest 等测试框架（本项目为简化起见使用了基础的测试方法）

## 后续改进
1. 集成 pytest 框架以支持更复杂的测试场景
2. 添加测试覆盖率报告
3. 实现自动化测试流程
4. 添加更多的测试用例，包括异常情况处理