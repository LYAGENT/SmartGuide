import time
from sqlalchemy import create_engine, text
from config import settings

# 测试数据库连接和查询
print("开始测试数据库连接...")
start_time = time.time()

try:
    # 创建数据库引擎
    engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
    print(f"数据库连接字符串: {settings.DATABASE_URL}")
    
    # 测试连接
    with engine.connect() as conn:
        print("数据库连接成功!")
        
        # 测试简单查询
        print("开始测试查询...")
        result = conn.execute(text("SELECT 1"))
        print(f"查询结果: {result.scalar_one()}")
        
        # 测试查询TripInfo表
        print("开始测试查询TripInfo表...")
        trip_count = conn.execute(text("SELECT COUNT(*) FROM trip_info")).scalar_one()
        print(f"TripInfo表记录数: {trip_count}")
        
        # 测试查询UserFeedback表
        print("开始测试查询UserFeedback表...")
        feedback_count = conn.execute(text("SELECT COUNT(*) FROM user_feedback")).scalar_one()
        print(f"UserFeedback表记录数: {feedback_count}")

    end_time = time.time()
    print(f"测试完成，耗时: {end_time - start_time:.2f}秒")

except Exception as e:
    print(f"数据库测试失败: {str(e)}")
    end_time = time.time()
    print(f"测试失败，耗时: {end_time - start_time:.2f}秒")