import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # 数据库配置
    DB_HOST: str = os.getenv("DB_HOST", "115.190.143.57")
    DB_PORT: int = os.getenv("DB_PORT", 3306)
    DB_USER: str = os.getenv("DB_USER", "test")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "Aa1234567")
    DB_NAME: str = os.getenv("DB_NAME", "user_data")

    # 其他配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # 微信支付配置
    WECHAT_APPID: str = os.getenv("WECHAT_APPID", "wx1a9f6fe98273d55d")
    WECHAT_APPSECRET: str = os.getenv("WECHAT_APPSECRET", "3c739aa4331edf73236e9ce9d8c30ad6")
    WECHAT_MCH_ID: str = os.getenv("WECHAT_MCH_ID", "1724324718")
    WECHAT_PRIVATE_KEY_PATH: str = os.getenv("WECHAT_PRIVATE_KEY_PATH", "./cert_dir/apiclient_key.pem")
    #WECHAT_PRIVATE_KEY_PATH: str = os.getenv("WECHAT_PRIVATE_KEY_PATH", "./apiclient_test_key.pem")
    WECHAT_CERT_SERIAL_NO: str = os.getenv("WECHAT_CERT_SERIAL_NO", "3A09F873D0459F4459DBF37CF5BF4DEDEBB79D87")
    WECHAT_API_V3_KEY: str = os.getenv("WECHAT_API_V3_KEY", "Qwertyuiopasdfghjklzxcvbnm123456")
    WECHAT_NOTIFY_URL: str = os.getenv("WECHAT_NOTIFY_URL", "http://115.190.113.107/api/wechat/pay/callback")
    WECHAT_CERT_DIR: str = os.getenv("WECHAT_CERT_DIR", "./cert_dir_tmp")

        # 火山引擎TOS配置
    TOS_ACCESS_KEY: str = os.getenv("TOS_ACCESS_KEY", "your-access-key")
    TOS_SECRET_KEY: str = os.getenv("TOS_SECRET_KEY", "your-secret-key")
    TOS_BUCKET: str = os.getenv("TOS_BUCKET", "your-bucket-name")
    TOS_ENDPOINT: str = os.getenv("TOS_ENDPOINT", "your-endpoint")  # 例如：tos-cn-beijing.volces.com
    TOS_REGION: str = os.getenv("TOS_REGION", "your-region")  # 例如：cn-beijing
    TOS_PUBLIC_DOMAIN: str = os.getenv("TOS_PUBLIC_DOMAIN", "your-public-domain")  # 自定义域名或CDN域名（可选）
    BASE_URL: str = os.getenv("BASE_URL", "http://localhost:8000")  # 本地开发环境地址
    @property
    def DATABASE_URL(self) -> str:
        # 恢复为同步数据库驱动
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"

settings = Settings()

