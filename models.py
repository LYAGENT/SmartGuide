from decimal import Decimal


from sqlalchemy import Column, Double, Integer, String, Float, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
from database import BaseSpot

Base = declarative_base()

class TripInfo(Base):
    __tablename__ = "trip_info"

    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(String(50), unique=True, index=True, comment="行程ID")
    device_id = Column(String(50), index=True, comment="设备ID")
    user_id = Column(String(50) , comment="用户唯一标识")
    scenic_name = Column(String(100), comment="景区名称")
    start_date = Column(DateTime, default=datetime.now, comment="行程开始日期")
    start_time = Column(DateTime, default=datetime.now, comment="行程开始时间")
    end_time = Column(DateTime, nullable=True, comment="行程结束时间")
    deposit_status = Column(String(20), default="未支付", comment="押金支付情况: 未支付/已支付/已退还余额/全额退款/已扣押")
    interaction_duration = Column(Integer, default=0, comment="互动时长(秒)")
    room_access_details = Column(Text, comment="房间接入/断开时刻明细")
    status = Column(String(20), default="待支付", comment="行程状态: 待支付/浏览中/已结束/已终止")
    deposit_amount = Column(Float, default=0.0, comment="押金金额")
    consumption = Column(Float, default=0.0, comment="本次消费")
    refund_amount = Column(Float, default=0.0, comment="退还金额")
    device_status = Column(String(20), default="租赁中", comment="设备状态: 租赁中/已归还/丢失/损坏")
    create_time = Column(DateTime, default=datetime.now, comment="创建时间")
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    user_step = Column(Text, nullable=True, comment="用户步骤信息(JSON序列化)")
    prepay_id = Column(String(50), nullable=True, comment="预支付订单ID")
    invoice_info = Column(Text, nullable=True, comment="发票信息(JSON格式)")
    invoice_status = Column(String(20), default="未申请", comment="开票状态: 未申请/已申请/已开具/已发送")
    private_info = Column(Text, nullable=True, comment="用户隐私信息(JSON格式)")
    qrcode_base64 = Column(Text, nullable=True, comment="二维码base64编码")

class UserFeedback(Base):
    __tablename__ = "user_feedback"

    id = Column(Integer, primary_key=True, index=True)
    openid = Column(String(50), index=True, comment="用户唯一标识")
    feedback = Column(Text, comment="反馈内容")
    contact = Column(String(100), nullable=True, comment="联系方式")
    create_time = Column(DateTime, default=datetime.now, comment="创建时间")

class TripLocation(Base):
    __tablename__ = "trip_location"

    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(String(50), index=True, comment="行程ID")
    user_id = Column(String(50), index=True, comment="用户唯一标识")
    longitude = Column(Double, comment="经度")
    latitude = Column(Double, comment="纬度")
    core_distance = Column(Float, comment="离当前景点的距离(米)")
    deviation_type = Column(Integer, default=0, comment="偏离状态: 0-未偏离, 1-偏离")
    create_time = Column(DateTime, default=datetime.now, comment="创建时间")
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    user_info = Column(Text, nullable=True, comment="用户信息(JSON格式)")

class POI(BaseSpot):
    __tablename__ = "poi"
    spot_id = Column(Integer, primary_key=True, index=True)
    type = Column(Integer)
    spot_name = Column(String(100))
    lon = Column(Float)
    lat = Column(Float)

class SpotInfo(BaseSpot):
    __tablename__ = "spot_info"
    step_idx = Column(Integer, primary_key=True, index=True)
    spot_name = Column(String(100))
    section_id = Column(Integer)
    spot_id = Column(Integer)
    spot_id_idx = Column(Integer)
    spot_id_content = Column(Text)
    spot_type = Column(Integer)
    voice_path = Column(String(255))
    pic_path = Column(String(255))
    video_path = Column(String(255))
    spot_attention = Column(String(255))

class SpotInfo1(BaseSpot):
    __tablename__ = "spot_info_1"
    step_idx = Column(Integer, primary_key=True, index=True)
    spot_name = Column(String(100))
    section_id = Column(Integer)
    spot_id = Column(Integer)
    spot_id_idx = Column(Integer)
    spot_id_content = Column(Text)
    spot_type = Column(Integer)
    voice_path = Column(String(255))
    pic_path = Column(String(255))
    video_path = Column(String(255))
    spot_attention = Column(String(255))

class SpotInfo2(BaseSpot):
    __tablename__ = "spot_info_2"
    step_idx = Column(Integer, primary_key=True, index=True)
    spot_name = Column(String(100))
    section_id = Column(Integer)
    spot_id = Column(Integer)
    spot_id_idx = Column(Integer)
    spot_id_content = Column(Text)
    spot_type = Column(Integer)
    voice_path = Column(String(255))
    pic_path = Column(String(255))
    video_path = Column(String(255))
    spot_attention = Column(String(255))


class Topic(BaseSpot):
    __tablename__ = "topic"
    spot_id = Column(Integer)
    spot_name = Column(String(100))
    topic_id = Column(Integer)
    content = Column(Text)
    coze_content = Column(Text)
    id = Column(Integer, primary_key=True, index=True)