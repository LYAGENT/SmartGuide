import pymysql
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from config import settings
from log_config import export_logger as logger
from sqlalchemy import event
from sqlalchemy.pool import Pool

# 创建同步数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,         # 减小连接池大小
    max_overflow=20,      # 减小最大溢出连接数
    pool_timeout=20,      # 减小连接超时时间
    pool_recycle=900,     # 缩短连接回收时间(15分钟)
    pool_use_lifo=True,   # 使用后进先出策略
    connect_args={
        'charset': 'utf8mb4',
        #'cursorclass': sqlalchemy.cursors.DictCursor,
        'autocommit': False,
        'read_timeout': 30,
        'write_timeout': 30,
        'connect_timeout': 10
    }
)

# 创建会话本地类
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 基础模型类
Base = declarative_base()

# 获取数据库会话依赖
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

spot_data_engine = create_engine(
    f"mysql+pymysql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/spot_data?charset=utf8mb4",
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=20,
    pool_recycle=900,
    pool_use_lifo=True,
    connect_args={
        'charset': 'utf8mb4',
        #'cursorclass': sqlalchemy.cursors.DictCursor,
        'autocommit': False,
        'read_timeout': 30,
        'write_timeout': 30,
        'connect_timeout': 10
    }
)

# 创建spot_data数据库会话本地类
SpotDataSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=spot_data_engine)

# 获取spot_data数据库会话依赖
def get_spot_data_db():
    db = SpotDataSessionLocal()
    try:
        yield db
    finally:
        db.close()

BaseSpot = declarative_base()


# 初始化数据库（创建表）
def init_db():
    import models  # 导入模型以确保它们被注册
    Base.metadata.create_all(bind=engine)
    # 修改之前的print语句
    # 例如，将 print("数据库表已创建") 改为:
    logger.info("数据库表已创建")

# 为TripInfo表添加发票相关字段
def add_invoice_fields_to_trip_info():
    try:
        # 创建数据库连接
        with engine.connect() as conn:
            # 检查字段是否存在
            inspector = inspect(engine)
            columns = [col['name'] for col in inspector.get_columns('trip_info')]

            # 添加invoice_info字段（如果不存在）
            if 'invoice_info' not in columns:
                conn.execute(text("ALTER TABLE trip_info ADD COLUMN invoice_info TEXT COMMENT '发票信息(JSON格式)'".strip()))
                print("已添加invoice_info字段")
            else:
                print("invoice_info字段已存在")

            # 添加invoice_status字段（如果不存在）
            if 'invoice_status' not in columns:
                conn.execute(text("ALTER TABLE trip_info ADD COLUMN invoice_status VARCHAR(20) DEFAULT '未申请' COMMENT '开票状态'".strip()))
                print("已添加invoice_status字段")
            else:
                print("invoice_status字段已存在")

            # 提交更改
            conn.commit()
    except Exception as e:
        print(f"添加字段时出错: {str(e)}")

# 为TripLocation表添加user_info字段
def add_user_info_to_trip_location():
    try:
        # 创建数据库连接
        with engine.connect() as conn:
            # 检查字段是否存在
            inspector = inspect(engine)
            columns = [col['name'] for col in inspector.get_columns('trip_location')]

            # 添加user_info字段（如果不存在）
            if 'user_info' not in columns:
                conn.execute(text("ALTER TABLE trip_location ADD COLUMN user_info TEXT NULL COMMENT '用户信息(JSON格式)'"))
                print("已添加user_info字段到trip_location表")
            else:
                print("user_info字段已存在于trip_location表")

            # 提交更改
            conn.commit()
    except Exception as e:
        print(f"添加user_info字段到trip_location表时出错: {str(e)}")

# 为TripInfo表添加private_info字段
def add_private_info_to_trip_info():
    try:
        # 创建数据库连接
        with engine.connect() as conn:
            # 检查字段是否存在
            inspector = inspect(engine)
            columns = [col['name'] for col in inspector.get_columns('trip_info')]

            # 添加private_info字段（如果不存在）
            if 'qrcode_base64' not in columns:
                conn.execute(text("ALTER TABLE trip_info ADD COLUMN qrcode_base64 VARCHAR(16777216) NULL COMMENT '二维码base64编码'"))
                print("已添加qrcode_base64字段到trip_info表")
            else:
                # 检查并修改已存在字段的类型
                conn.execute(text("ALTER TABLE trip_info MODIFY COLUMN qrcode_base64 TEXT NULL COMMENT '二维码base64编码'"))
                print("已修改qrcode_base64字段类型为TEXT")

            # 提交更改
            conn.commit()
    except Exception as e:
        print(f"添加private_info字段到trip_info表时出错: {str(e)}")

if __name__ == "__main__":
    init_db()
    #create_trip_location_table()
    #()
    #add_invoice_fields_to_trip_info()
    #add_user_info_to_trip_location()  # 添加此行以在运行脚本时执行字段添加
    add_private_info_to_trip_info()  # 添加此行以在运行脚本时执行private_info字段添加

