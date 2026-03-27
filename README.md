# 智能导游Server

这是一个基于FastAPI的服务器应用，用于智能导游APP与Coze智能体之间的交互。目前实现了基础的请求处理功能，可以解析客户端发送的JSON请求并返回模拟的响应。

## 项目结构
```
smart-tour-guide-server-python/
├── main.py         # 主应用文件
├── start.sh        # 启动脚本
├── venv/           # Python虚拟环境
└── README.md       # 项目说明
```

## 功能特点
- 使用FastAPI框架，性能优异
- 支持JSON请求/响应
- 提供健康检查接口
- 支持热重载开发模式
- 结构化日志记录

## 环境要求
- Python 3.8+ 
- pip 21.0+

## 安装指南
1. 克隆或下载项目到本地

2. 进入项目目录
```bash
cd smart-tour-guide-server-python
```

3. 创建并激活虚拟环境
```bash
python3 -m venv venv
source venv/bin/activate
```

4. 安装依赖
```bash
pip install -r requirements.txt
```

## 运行服务器
### 开发模式
使用启动脚本运行（支持热重载）：
```bash
chmod +x start.sh
./start.sh
```

### 生产模式
```bash
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API接口
### 根路径
- 路径: `/`
- 方法: `GET`
- 描述: 检查服务器是否运行
- 响应: `{"message": "智能导游Server运行中"}`

### 健康检查
- 路径: `/health`
- 方法: `GET`
- 描述: 服务器健康状态检查
- 响应: `{"status": "ok"}`

### 处理请求
- 路径: `/api/v1/process`
- 方法: `POST`
- 描述: 处理客户端请求
- 请求体示例:
```json
{
  "user_id": "user123",
  "action": "query_guide",
  "data": {
    "location": "北京",
    "interest": "历史景点"
  }
}
```
- 响应示例:
```json
{
  "status": 200,
  "message": "处理成功",
  "result": {
    "coze_response": "这是模拟的Coze智能体响应",
    "processed_data": {
      "location": "北京",
      "interest": "历史景点"
    },
    "timestamp": "2023-10-20T12:00:00Z"
  }
}
```

## 部署到火山引擎
请参考详细的部署指南文档：[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

### 简要步骤
1. 准备火山引擎云服务器ECS实例
2. 安装Python环境和依赖
3. 上传项目代码
4. 配置数据库连接
5. 配置Nginx作为反向代理
6. 使用Supervisor管理进程
7. 初始化数据库

## 后续规划
1. 实现真实的Coze智能体API调用
2. 添加用户认证和授权
3. 实现订单存储和充值记录功能
4. 优化性能和安全性
5. 添加更多API接口