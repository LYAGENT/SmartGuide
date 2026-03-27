# 智能导游服务器部署指南（火山引擎）

## 1. 准备工作

### 1.1 注册火山引擎账号
如果您还没有火山引擎账号，请先访问[火山引擎官网](https://www.volcengine.com/)注册账号并完成实名认证。

### 1.2 创建ECS实例
1. 登录火山引擎控制台，进入**云服务器ECS**服务
2. 点击**创建实例**，选择合适的配置：
   - 地域：选择离您的目标用户最近的地域
   - 实例规格：建议至少2核4G内存
   - 镜像：选择Ubuntu 20.04或CentOS 7.9
   - 存储：至少40GB SSD
   - 网络：选择VPC网络，分配公网IP
3. 设置登录密码或SSH密钥对
4. 点击**确认创建**，等待实例创建完成

### 1.3 配置安全组
1. 在ECS实例详情页，点击**安全组**标签
2. 点击**配置规则**，添加以下入站规则：
   - 端口：22（SSH访问）
   - 端口：80（HTTP访问）
   - 端口：443（HTTPS访问，可选）
   - 端口：8000（应用测试，生产环境可关闭）

## 2. 环境配置

### 2.1 登录ECS实例
使用SSH工具（如PuTTY、Xshell）或火山引擎Web终端登录实例：
```bash
ssh root@您的公网IP
```

### 2.2 安装系统依赖
#### Ubuntu系统：
```bash
apt update && apt upgrade -y
apt install -y python3 python3-pip python3-venv git nginx supervisor
```

#### CentOS系统：
```bash
yum update -y
yum install -y python3 python3-pip python3-venv git nginx supervisor
```

### 2.3 配置MySQL数据库
如果您使用火山引擎RDS MySQL：
1. 进入**关系型数据库RDS**服务，创建MySQL实例
2. 配置数据库参数，设置允许ECS实例访问
3. 创建数据库和用户
4. 记录数据库连接信息（主机、端口、用户名、密码）

## 3. 项目部署

### 3.1 上传项目代码
使用git克隆或SFTP工具上传项目代码到ECS实例：
```bash
cd /opt
git clone 您的代码仓库地址
smart-tour-guide-server-python
```

### 3.2 创建和激活虚拟环境
```bash
cd /opt/smart-tour-guide-server-python
python3 -m venv venv
source venv/bin/activate
```

### 3.3 安装项目依赖
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.4 配置环境变量
创建`.env`文件，配置数据库连接信息：
```bash
nano /opt/smart-tour-guide-server-python/.env
```

添加以下内容：
```
# 火山引擎MySQL数据库配置
DB_HOST=您的数据库主机地址
DB_PORT=3306
DB_USER=您的数据库用户名
DB_PASSWORD=您的数据库密码
DB_NAME=smart_tour_guide

# 服务器配置
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

## 4. 服务配置

### 4.1 配置Nginx作为反向代理
创建Nginx配置文件：
```bash
nano /etc/nginx/sites-available/smart-tour-guide
```

添加以下内容：
```nginx
server {
    listen 80;
    server_name http://115.190.113.107;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

启用配置并重启Nginx：
```bash
ln -s /etc/nginx/sites-available/smart-tour-guide /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx
```

### 4.2 配置Supervisor管理进程
创建Supervisor配置文件：
```bash
nano /etc/supervisor/conf.d/smart-tour-guide.conf
```

添加以下内容：
```ini
[program:smart-tour-guide]
command=/opt/smart-tour-guide-server-python/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
directory=/opt/smart-tour-guide-server-python
autostart=true
autorestart=true
startretries=3
user=www-data
redirect_stderr=true
stdout_logfile=/var/log/smart-tour-guide.log
```

更新Supervisor配置并启动服务：
```bash
supervisorctl reread
supervisorctl update
supervisorctl start smart-tour-guide
```

### 4.3 配置SSL证书（可选）
如果您有域名，可以配置HTTPS：
1. 在火山引擎控制台申请免费SSL证书
2. 下载证书文件并上传到ECS实例
3. 修改Nginx配置，添加SSL相关配置

## 5. 初始化数据库
访问以下URL初始化数据库表结构：
```
http://您的域名或公网IP/api/v1/init-db
```

## 6. 测试和监控

### 6.1 测试API
使用curl或Postman测试API是否正常工作：
```bash
curl http://您的域名或公网IP/
curl http://您的域名或公网IP/health
```

### 6.2 查看日志
```bash
tail -f /var/log/smart-tour-guide.log
```

### 6.3 设置自动备份（可选）
配置定期备份数据库和代码：
```bash
crontab -e
```

添加备份任务：
```
0 2 * * * /usr/bin/mysqldump -h DB_HOST -u DB_USER -pDB_PASSWORD DB_NAME > /backup/db_backup_$(date +\%Y\%m\%d).sql
0 3 * * * tar -czvf /backup/code_backup_$(date +\%Y\%m\%d).tar.gz /opt/smart-tour-guide-server-python
```

## 7. 常见问题

### 7.1 无法访问应用
- 检查ECS实例安全组是否开放了相应端口
- 检查Nginx是否正常运行
- 检查Supervisor是否正常运行应用进程

### 7.2 数据库连接失败
- 检查`.env`文件中的数据库配置是否正确
- 检查RDS实例是否允许ECS实例访问
- 检查数据库服务是否正常运行

### 7.3 应用性能问题
- 增加ECS实例规格
- 调整Uvicorn工作进程数量
- 考虑使用负载均衡扩展应用

通过以上步骤，您应该可以成功将智能导游服务器部署到火山引擎上。如果遇到问题，请参考火山引擎官方文档或联系技术支持。