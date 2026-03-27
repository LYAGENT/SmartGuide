# 智能导游服务器配置指南

## 数据库配置

智能导游服务器使用火山引擎MySQL数据库存储用户数据和充值记录。以下是配置步骤：

### 1. 获取火山引擎MySQL连接信息

登录火山引擎控制台，找到您的MySQL实例，获取以下信息：
- 数据库主机地址 (DB_HOST)
- 数据库端口 (DB_PORT，通常为3306)
- 数据库用户名 (DB_USER)
- 数据库密码 (DB_PASSWORD)
- 数据库名称 (DB_NAME，您可以使用已有的数据库或创建新的数据库)

### 2. 配置.env文件

在项目根目录下找到`.env`文件，使用文本编辑器打开，并填入您的数据库连接信息：

```
# 火山引擎MySQL数据库配置
DB_HOST=your_mysql_host  # 替换为您的数据库主机地址
DB_PORT=3306             # 通常不需要修改
DB_USER=your_mysql_username  # 替换为您的数据库用户名
DB_PASSWORD=your_mysql_password  # 替换为您的数据库密码
DB_NAME=smart_tour_guide  # 替换为您的数据库名称

# 服务器配置
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

### 3. 初始化数据库

配置完成后，您需要初始化数据库表结构。可以通过以下两种方式之一：

#### 方式一：通过API初始化

确保服务器已启动，然后发送GET请求到以下地址：
```
http://localhost:8000/api/v1/init-db
```

#### 方式二：通过代码初始化

您也可以在服务器代码中添加以下代码，在启动时自动初始化数据库：
```python
# 在main.py文件中
from database import init_db

# 在启动事件中调用
@app.on_event("startup")
async def startup_event():
    init_db()
    logger.info("数据库初始化完成")
```

### 4. 测试数据库连接

配置完成后，您可以重新运行客户端测试脚本，验证数据库连接是否正常：
```bash
cd /Users/chenjiamin/Downloads/smart-tour-guide-server-python/client
./run_tests.sh
```

## 常见问题

### 1. 数据库连接失败

如果遇到以下错误：
```
(pymysql.err.OperationalError) (2003, "Can't connect to MySQL server on 'localhost' ([Errno 61] Connection refused)")
```

请检查：
- `.env`文件中的数据库主机地址是否正确
- 火山引擎MySQL实例是否允许您的IP地址访问
- 数据库用户名和密码是否正确
- 数据库服务是否正常运行

### 2. 数据库表不存在

如果遇到表不存在的错误，请确保您已正确初始化数据库。