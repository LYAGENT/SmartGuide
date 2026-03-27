import math
from argparse import OPTIONAL
import random
from click import option
from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException, Request, BackgroundTasks, status
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from pydantic.config import JsonDict
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, select, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import uvicorn
import json
import logging
import os, io
import shutil
import uuid
from datetime import datetime, timedelta
import time as time_module 
import jwt
from pydantic import BaseModel
from typing import List, Dict, Optional
from wechat_pay import wechat_jsapi_order, get_wechat_openid, get_unlimited_qrcode
from config import settings
from models import TripInfo, TripLocation, UserFeedback, POI, Topic, SpotInfo, SpotInfo1, SpotInfo2
from database import get_db, get_spot_data_db
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, time
from wechat_pay import query_wechat_order_status
from sqlalchemy.ext.declarative import DeclarativeMeta
from passlib.context import CryptContext
from functools import lru_cache
import base64

# 配置密码加密
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 定义管理用户模型
class AdminUser(BaseModel):
    username: str
    password: str

# 管理后台用户（实际应用中应该存储在数据库中）
# 这里使用硬编码的用户，实际项目中应该从数据库读取
ADMIN_USERS = {
    "admin": {
        "username": "admin",
        "hashed_password": pwd_context.hash("admin123")  # 默认密码: admin123
    }
}

# 验证密码
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# 创建JWT令牌
def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

# 依赖项：获取当前登录的管理员用户
def get_current_admin_user(token: str = Depends(OAuth2PasswordBearer(tokenUrl="/api/admin/login"))):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    user = ADMIN_USERS.get(username)
    if user is None:
        raise credentials_exception
    return user

def model_to_dict(model_instance):
    """将SQLAlchemy模型实例转换为字典，自动包含所有非内部字段"""
    result_dict = {}
    # 检查是否为SQLAlchemy模型实例
    if hasattr(model_instance, '__dict__'):
        # 遍历所有属性
        for key, value in model_instance.__dict__.items():
            # 仅排除以'_sa_'开头的SQLAlchemy内部属性
            if not key.startswith('_sa_'):
                # 处理datetime类型
                if isinstance(value, datetime):
                    result_dict[key] = value.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    result_dict[key] = value
    return result_dict


def safe_json_dumps(data, **kwargs):
    """
    安全的JSON序列化函数，移除4字节Unicode字符（如emoji），避免MySQL存储错误
    """
    import re
    # 默认ensure_ascii=False
    if 'ensure_ascii' not in kwargs:
        kwargs['ensure_ascii'] = False
    
    # 序列化
    json_str = json.dumps(data, **kwargs)
    
    # 移除4字节Unicode字符，只保留1-3字节的字符
    return re.sub(r'[\U00010000-\U0010ffff]', '', json_str)
# 配置日志
# 配置日志 - 替换这部分代码
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)

# 导入log_config.py中的logger
from log_config import export_logger as logger
# 导入资源监控模块
from resource_monitor import resource_monitor

# 创建FastAPI应用
app = FastAPI()

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory="static"), name="static")
# 移除复杂的静态文件挂载，改用简单的HTML目录列表

@app.get("/api/client_logs")
@app.get("/api/client_logs/{path:path}")
async def client_logs_html(path: Optional[str] = None):
    """直接返回HTML格式的目录列表，支持嵌套目录"""
    # 构建完整的文件系统路径
    base_dir = os.path.join("static", "client_logs")
    if path:
        current_dir = os.path.join(base_dir, path)
        current_url = f"/client_logs/{path}"
    else:
        current_dir = base_dir
        current_url = "/client_logs"
    
    # 检查目录是否存在
    if not os.path.exists(current_dir):
        # 检查是否是文件请求
        file_path = current_dir
        if os.path.isfile(file_path):
            # 直接返回文件
            return FileResponse(file_path)
        # 目录不存在，返回404
        return HTMLResponse(status_code=404, content="<h1>404 Not Found</h1>")
    
    # 如果是文件，直接返回
    if os.path.isfile(current_dir):
        return FileResponse(current_dir)
    
    # 生成目录列表
    try:
        items = []
        # 添加上级目录链接（如果不是根目录）
        if path:
            parent_path = "/".join(path.split("/")[:-1])
            parent_url = f"/client_logs/{parent_path}" if parent_path else "/client_logs"
            items.append({
                "name": "..",
                "type": "dir",
                "url": parent_url,
                "size": 0,
                "mtime": 0
            })
        
        # 遍历目录内容
        for item_name in os.listdir(current_dir):
            item_path = os.path.join(current_dir, item_name)
            item_url = f"{current_url}/{item_name}"
            item_stat = os.stat(item_path)
            
            items.append({
                "name": item_name,
                "type": "dir" if os.path.isdir(item_path) else "file",
                "url": item_url,
                "size": item_stat.st_size,
                "mtime": item_stat.st_mtime
            })
        
        # 按类型排序，目录在前，文件在后，然后按名称排序
        items.sort(key=lambda x: (x["type"] != "dir", x["name"]))
        
        # 生成HTML
        title = path if path else "Root Directory"
        
        # 使用f-string生成HTML，注意CSS中的大括号需要转义
        html = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Client Logs - {title}</title>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
                h1 {{ color: #333; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                tr:hover {{ background-color: #f5f5f5; }}
                .dir {{ color: #0066cc; font-weight: bold; }}
                .file {{ color: #333; }}
                a {{ text-decoration: none; }}
                a:hover {{ text-decoration: underline; }}
                .size {{ text-align: right; }}
                .mtime {{ font-size: 0.9em; color: #666; }}
            </style>
        </head>
        <body>
            <h1>Client Logs - {title}</h1>
            <table>
                <tr>
                    <th>Name</th>
                    <th class="size">Size</th>
                    <th>Modified</th>
                </tr>
        """
        
        # 添加目录项
        for item in items:
            item_class = "dir" if item["type"] == "dir" else "file"
            item_name = item["name"] + "/" if item["type"] == "dir" else item["name"]
            size_str = "-" if item["type"] == "dir" else f"{item['size']:,} bytes"
            mtime_str = datetime.fromtimestamp(item["mtime"]).strftime("%Y-%m-%d %H:%M:%S")
            
            html += f"""
                <tr>
                    <td><a href="{item['url']}" class="{item_class}">{item_name}</a></td>
                    <td class="size">{size_str}</td>
                    <td class="mtime">{mtime_str}</td>
                </tr>
            """
        
        html += """
            </table>
        </body>
        </html>
        """
        
        return HTMLResponse(content=html)
    except Exception as e:
        logger.error(f"生成目录列表HTML异常: {str(e)}")
        return HTMLResponse(status_code=500, content=f"<h1>500 Internal Server Error</h1><p>{str(e)}</p>")

SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL

# 初始化定时任务调度器
scheduler = BackgroundScheduler()

# 请求模型
class CreateUserRequest(BaseModel):
    username: str
    password: str
    phone: str

class RechargeRequest(BaseModel):
    trip_id: str
    openid: str

class WechatLoginRequest(BaseModel):
    code: str

class CreateTripRequest(BaseModel):
    device_id: str
    scenic_name: str
    deposit_amount: Optional[float] = 0.0
    is_activity: bool = True

class UpdateTripRequest(BaseModel):
    trip_id: str
    update_type: Optional[str] = None  # 'end_trip', 'room_access', 'room_disconnect', 'query_payment_status'

class OpenidRequest(BaseModel):
    openid: str

class FeedbackRequest(BaseModel):
    openid: str
    feedback: str
    contact: Optional[str] = None

class UserStepRequest(BaseModel):
    trip_id: str
    update_type: str  # read 或 write
    user_step: Optional[dict] = None

class WechatSignatureRequest(BaseModel):
    trip_id: str

class TripLocationRequest(BaseModel):
    trip_id: str
    longitude: float
    latitude: float
    core_distance: float
    user_step_idx: Optional[int] = 0
    speak_type: Optional[int] = 0
    story_type: Optional[int] = 0
    user_info: Optional[dict] = None
    wifi_list: Optional[List[dict]] = None    
    bluetooth_list: Optional[List[dict]] = None
    

def check_unpaid_orders():
    try:
        logger.info("开始检查未支付订单")
        # 使用with语句确保会话正确关闭
        with next(get_db()) as db:
            # 查询当天未支付的订单
            today = datetime.now().date()
            lastday = today - timedelta(days=0)

            unpaid_trips = db.query(TripInfo).filter(
                TripInfo.deposit_status == "未支付",
                TripInfo.create_time >= datetime.combine(lastday, time.min),
                TripInfo.create_time <= datetime.combine(today, time.max)
            ).all()

            logger.info(f"找到 {len(unpaid_trips)} 个未支付订单")

            if unpaid_trips:
                # 同步方式查询所有订单状态
                for trip in unpaid_trips:
                    try:
                        result = query_wechat_order_status(trip.trip_id)
                        if result and result["status"] == "SUCCESS":
                            # 更新支付状态
                            trip.deposit_status = "已支付"
                            trip.status = "浏览中"
                            trip.update_time = datetime.now()
                            logger.info(f"行程 {trip.trip_id} 支付状态已更新为已支付")
                            db.commit()
                    except Exception as e:
                        logger.error(f"查询行程 {trip.trip_id} 支付状态异常: {str(e)}")
    except Exception as e:
        logger.error(f"检查未支付订单异常: {str(e)}")

def generate_trip_id():
    # 使用带别名的标准库time模块获取当前时间戳
    timestamp = int(time_module.time())  # 毫秒级时间戳
    # 生成6位UUID
    short_uuid = str(uuid.uuid4())[:6]  # 取UUID的前8位
    # 组合生成trip-id
    trip_id = f"trip_{timestamp}_{short_uuid}"
    return trip_id

@lru_cache(maxsize=1)
def get_all_pois():
    # 这个函数应该在应用启动时调用一次，或者定期刷新
    db = next(get_spot_data_db())
    try:
        return db.query(POI).filter(POI.type == 1).all()
    finally:
        db.close()

@app.on_event("startup")
async def startup_event():
    logger.info("应用启动中...")
    
    # 启动资源监控
    try:
        resource_monitor.start()
        logger.info("系统资源监控已启动")
    except Exception as e:
        logger.error(f"启动资源监控失败: {str(e)}")
    
    # 同步初始化数据库
    from database import init_db
    init_db()
    logger.info("数据库初始化成功")
    # 启动调度器，调整为每分钟执行一次
    scheduler.add_job(
        check_unpaid_orders,
        'interval',
        minutes=0.2,
        max_instances=1,
        misfire_grace_time=10
    )
    scheduler.start()
    logger.info("定时任务已启动")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("应用关闭中...")
    
    # 停止资源监控
    try:
        resource_monitor.stop()
        logger.info("系统资源监控已停止")
    except Exception as e:
        logger.error(f"停止资源监控失败: {str(e)}")
    
    scheduler.shutdown()
    logger.info("定时任务已关闭")

# API路由
@app.get("/")
def read_root():
    return {"message": "Smart Tour Guide Server is running"}

@app.get("/api/tour-guide")
def get_tour_guide():
    try:
        config_path = os.path.join("static", "config.json")
        tour_guides = []
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                tour_guides = config.get("tourGuides", [])

        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": tour_guides
        })
    except Exception as e:
        logger.error(f"获取游览指南信息异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

@app.get("/api/banner")
def get_banner():
    """
    获取Banner信息，包含图片链接和文案
    """
    try:
        # 从static/images目录中选择一张示例图片
        image_path = "https://www.lingyagent.com/static/UI.jpg"
        
        # 返回包含图片链接和文案的响应
        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": {
                "image_url": image_path,
                "text": [
                    "亲爱的游客：", 
                    "您好，我是拙政园的智能导游苏苏，很高兴能和您一起游览拙政园，经过大半年对拙政园知识文化的学习，我现在可是半个园林专家啦，我已经迫不及待的要给您介绍这园子的小故事和造景艺术啦。 ", 
                    "本次体验不收取任何费用哦，也不需要支付押金，只需要您通过电话号码授权一下即可，但请一定一定要记得用完后归还到游客中心哈，如果您太喜欢我了把我偷偷带回家，我会自己给帽子叔叔打电话的哟，嘿嘿~"
                ]
            }
        })
    except Exception as e:
        logger.error(f"获取Banner信息异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

@app.get("/api/VoiceTypeList")
def get_sample_list():
    try:
        sample_list = [
            (0, "默认", "中文", "默认"),
            (7426725529589596187, "甜美小源", "中文", "中文（甜美）"),
            (7426720361753903141, "爽快思思", "中文", "中文（标准）"),
            (7566481398970712100, "ViVi", "英语", "English"),
            (7426720361753919525, "Skye", "美式英语", "American English"),
            (7426720361754001445, "Esmeralda", "西班牙语", "español"),
            (7426720361753985061, "はるこ（晴子）", "日语", "日本語"),
            (7566932564049428534, "粤语小溏", "粤语", "粤语")
        ]
        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": sample_list
        })
    except Exception as e:
        logger.error(f"获取示例列表异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})


class WechatPrivateInfoRequest(BaseModel):
    trip_id: str
    code: str  # 手机号获取凭证

@app.post("/wechat/login")
async def wechat_login(request: WechatLoginRequest):
    try:
        logger.info(f"收到微信登录请求, code: {request.code}")
        openid, session_key = get_wechat_openid(request.code)
        if openid:
            return JSONResponse(content={"code": 0, "message": "success", "data": {"openid": openid, "session_key": session_key}})
        else:
            return JSONResponse(content={"code": -1, "message": "获取openid失败"})
    except Exception as e:
        logger.error(f"微信登录异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})


def get_phone_number(code):
    """
    使用code调用微信openapi.phonenumber.getPhoneNumber接口获取手机号信息
    参考文档：https://developers.weixin.qq.com/miniprogram/dev/OpenApiDoc/user-info/phone-number/getPhoneNumber.html
    """
    try:
        # 先获取access_token
        import requests
        from config import settings
        
        # 获取access_token
        access_token_url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={settings.WECHAT_APPID}&secret={settings.WECHAT_APPSECRET}"
        access_token_response = requests.get(access_token_url)
        access_token_data = access_token_response.json()
        
        if 'access_token' not in access_token_data:
            logger.error(f"获取access_token失败: {access_token_data}")
            return None
        
        access_token = access_token_data['access_token']
        
        # 调用getPhoneNumber接口
        get_phone_url = f"https://api.weixin.qq.com/wxa/business/getuserphonenumber?access_token={access_token}"
        phone_response = requests.post(
            get_phone_url,
            json={"code": code}
        )
        
        phone_data = phone_response.json()
        
        # 检查是否成功获取手机号
        if 'errcode' in phone_data and phone_data['errcode'] != 0:
            logger.error(f"获取手机号失败: {phone_data}")
            return None
        
        logger.info(f"成功获取手机号信息")
        return phone_data.get('phone_info', {})
    except Exception as e:
        logger.error(f"调用getPhoneNumber接口异常: {str(e)}")
        return None

@app.post("/api/wechat/submit-private-info")
def submit_private_info(request: WechatPrivateInfoRequest, db: Session = Depends(get_db)):
    """
    小程序获取用户手机号信息后提交接口
    功能：1. 使用code调用微信openapi.phonenumber.getPhoneNumber接口获取手机号
         2. 检查手机号是否已有0.0元押金且已支付的行程
         3. 更新行程状态为浏览中
         4. 存储手机号信息到行程记录
    """
    try:
        logger.info(f"收到用户手机号信息提交请求: trip_id={request.trip_id}")
        
        # 1. 使用code调用微信getPhoneNumber接口获取手机号信息
        phone_data = get_phone_number(request.code)
        if not phone_data:
            logger.error(f"使用code获取手机号信息失败: {request.code}")
            return JSONResponse(content={
                "code": -1,
                "message": "获取手机号信息失败",
                "error": "get_phone_number_failed"
            })
        
        # 获取手机号
        phone_number = phone_data.get('phoneNumber')
        if not phone_number:
            logger.error(f"获取到的手机号为空: {phone_data}")
            return JSONResponse(content={
                "code": -2,
                "message": "获取手机号为空",
                "error": "phone_number_empty"
            })
        
        # 2. 定义白名单手机号列表（可后续从配置文件读取）
        whitelist_phones = [
            "18611380124",
            "15682016160",
            "15623678231"
        ]
        
        # 3. 检查该手机号是否已有0.0元押金且已支付的行程
        existing_trip = db.query(TripInfo).filter(
            TripInfo.private_info.contains(phone_number),
            TripInfo.deposit_amount == 0.0,
            TripInfo.deposit_status == "已支付",
            TripInfo.trip_id != request.trip_id  # 排除当前行程
        ).first()
        
        # 如果找到已有行程且手机号不在白名单中，返回已参加的信息
        if existing_trip and phone_number not in whitelist_phones:
            logger.info(f"手机号 {phone_number} 已有0.0元押金且已支付的行程: {existing_trip.trip_id}")
            return JSONResponse(content={
                "code": 1001,
                "message": "您已参加过体验活动",
                "error": "already_participated"
            })
        
        # 4. 查询行程信息
        trip = db.query(TripInfo).filter(TripInfo.trip_id == request.trip_id).first()
        if not trip:
            logger.error(f"行程不存在: {request.trip_id}")
            return JSONResponse(content={
                "code": -5,
                "message": "行程不存在",
                "error": "trip_not_found"
            })
        
        # 5. 更新行程状态为浏览中
        if trip.status != "浏览中":
            trip.status = "浏览中"
            # 如果押金状态还是未支付，也更新为已支付（当作支付成功处理）
            if trip.deposit_status == "未支付":
                trip.deposit_status = "已支付"
                trip.deposit_amount = 0.0  # 设置为0元押金
                logger.info(f"行程 {request.trip_id} 已标记为支付成功并进入浏览中状态")
        
        # 6. 存储手机号信息到行程记录
        # 添加提交时间到手机号信息中
        phone_data_with_meta = phone_data.copy()
        phone_data_with_meta['submit_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        trip.private_info = safe_json_dumps(phone_data_with_meta)
        trip.update_time = datetime.now()
        
        # 5. 提交数据库更改
        db.commit()
        logger.info(f"成功更新行程 {request.trip_id} 的用户私人信息")
        
        # 6. 返回成功响应
        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": {
                "trip_id": request.trip_id,
                "status": trip.status,
                "deposit_status": trip.deposit_status
            }
        })
    except Exception as e:
        logger.error(f"处理用户私人信息提交异常: {str(e)}")
        db.rollback()
        return JSONResponse(content={
            "code": -99,
            "message": f"处理失败: {str(e)}",
            "error": "internal_error"
        })


# JSAPI支付
@app.post("/api/wechat/pay/jsapi")
async def wechat_jsapi_pay(trip_recharge: RechargeRequest, db: Session = Depends(get_db)):
    try:
        logger.info(f"开始处理JSAPI支付: {trip_recharge}")
        # 如果没有提供openid但提供了code，则通过code获取openid
        openid = trip_recharge.openid if hasattr(trip_recharge, 'openid') and trip_recharge.openid else None

        if not openid:
            logger.error("缺少openid参数")
            return JSONResponse(content={"code": -1, "message": "缺少openid参数"})

        # 检查trip_id是否存在，不存在则创建新行程
        trip = db.query(TripInfo).filter(TripInfo.trip_id == trip_recharge.trip_id).first()
        if trip:
            trip.user_id = openid
            trip.update_time = datetime.now()
            db.commit()
            logger.info(f"行程 {trip_recharge.trip_id} 的user_id已更新为 {openid}")
        else:
            # # 创建新行程记录
            # logger.info(f"未找到行程 {trip_recharge.trip_id}，创建新行程")
            # new_trip = TripInfo(
            #     trip_id=trip_recharge.trip_id,
            #     user_id=openid,
            #     scenic_name="默认景区",  # 可以根据实际需求修改
            #     deposit_amount=trip_recharge.amount,
            #     deposit_status="未支付",
            #     status="进行中",
            #     device_status="租赁中"
            # )
            # db.add(new_trip)
            # db.commit()
            logger.error(f"JSAPI支付下单失败: {trip_recharge.trip_id} 行程未创建")

        # 调用JSAPI支付下单
        result = wechat_jsapi_order(
            trip_id=trip_recharge.trip_id,
            total_fee=trip.deposit_amount,
            body=f"用户{trip_recharge.openid}充值",
            client_ip="127.0.0.1",
            openid=openid
        )
        trip = db.query(TripInfo).filter(TripInfo.trip_id == trip_recharge.trip_id).first()
        trip.prepay_id = result['prepay_id']
        db.commit()

        if "error" in result:
            logger.error(f"JSAPI支付下单失败: {result['error']}")
            return JSONResponse(content={"code": -1, "message": result['error']})
        else:
            logger.info(f"JSAPI支付下单成功: {trip_recharge.trip_id}")
            return JSONResponse(content={"code": 0, "message": "success", "data": result})
    except Exception as e:
        logger.error(f"JSAPI支付异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 新建行程接口
@app.post("/api/trip/new")
def new_trip(request: CreateTripRequest, db: Session = Depends(get_db)):
    try:
        logger.info(f"收到新建行程请求: {request}")
        trip_id = generate_trip_id()
        is_activity = request.is_activity
        is_activity = False
        # 创建行程记录
        new_trip = TripInfo(
            trip_id=trip_id,
            device_id=request.device_id,
            scenic_name=request.scenic_name,
            deposit_amount=0.01
        )

        # 生成二维码
        logger.info(f"为行程 {trip_id} 生成{'活动' if is_activity else '普通'}二维码")
        
        if is_activity:
            # 活动模式：使用原来的get_unlimited_qrcode逻辑
            qrcode, page_url = get_unlimited_qrcode(trip_id)
        else:
            # 非活动模式：生成包含URL的文本图片的base64编码
            page_url = f"https://www.lingyagent.com/static/trip_id={trip_id}"
            try:
                # 使用qrcode库生成二维码
                import qrcode
                from PIL import Image
                # 创建二维码对象
                qr = qrcode.QRCode(
                    version=1,
                    error_correction=qrcode.constants.ERROR_CORRECT_H,
                    box_size=10,
                    border=4,
                )
                
                # 添加URL数据到二维码
                qr.add_data(page_url)
                qr.make(fit=True)
                
                # 创建二维码图像
                img = qr.make_image(fill_color="black", back_color="white")
                
                # 转换为base64
                buffer = io.BytesIO()
                img.save(buffer, format="PNG")
                qrcode = base64.b64encode(buffer.getvalue()).decode("utf-8")
            except Exception as e:
                logger.error(f"生成URL文本图片失败: {str(e)}")
                # 如果PIL不可用或生成失败，使用一个简单的默认base64编码（空白图片）
                qrcode = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
        
        # 如果需要保存二维码到本地
        if qrcode:
            try:
                # 确保导入base64模块
                # 确保保存目录存在
                qrcode_dir = os.path.join('static', 'qrcodes')
                os.makedirs(qrcode_dir, exist_ok=True)
                # 解码base64并保存为图片文件
                date = datetime.now().strftime("%Y%m%d")
                qrcode_path = os.path.join(qrcode_dir, f"{date}_qrcode_{trip_id}.jpg")
                new_trip.qrcode_base64 = f"https://www.lingyagent.com/static/qrcodes/{date}_qrcode_{trip_id}.jpg"
                with open(qrcode_path, 'wb') as f:
                    f.write(base64.b64decode(qrcode))
                logger.info(f"二维码已保存到本地: {qrcode_path}")
            except Exception as e:
                logger.error(f"保存二维码到本地失败: {str(e)}")
        
        db.add(new_trip)
        db.commit()
        
        logger.info(f"行程创建成功: trip_id={trip_id}, is_activity={is_activity}")
        return JSONResponse(content={
            "code": 0,
            "message": "行程创建成功",
            "data": {
                "trip_id": new_trip.trip_id,
                "page_url": page_url,
                "start_time": new_trip.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "status": new_trip.status,
                "deposit_amount": new_trip.deposit_amount,
                "qrcode_base64": new_trip.qrcode_base64
            }
        })
    except Exception as e:
        logger.error(f"创建行程异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 更新行程接口
@app.post("/api/trip/update")
def update_trip(request: UpdateTripRequest, db: Session = Depends(get_db)):
    try:
        logger.info(f"收到行程更新请求: {request}")
        # 查询行程
        trip = db.query(TripInfo).filter(TripInfo.trip_id == request.trip_id).first()
        if not trip:
            logger.error(f"行程不存在: {request.trip_id}")
            return JSONResponse(content={"code": -1, "message": "行程不存在"})

        # 根据更新类型处理
        current_time = datetime.now()
        if request.update_type == "end_trip":
            trip.status = "已结束"
            trip.end_time = current_time
            logger.info(f"行程已结束: {request.trip_id}")
        elif request.update_type == "force_end_trip":
            trip.status = "已终止"
        elif request.update_type == "room_access":
            # 更新房间接入明细
            access_detail = f"{current_time.strftime('%Y-%m-%d %H:%M:%S')}: 接入房间"
            if trip.room_access_details:
                trip.room_access_details += f"\n{access_detail}"
            else:
                trip.room_access_details = access_detail
            logger.info(f"行程 {request.trip_id} 接入房间")
        elif request.update_type == "room_disconnect":
            # 记录断开时间
            disconnect_detail = f"{current_time.strftime('%Y-%m-%d %H:%M:%S')}: 断开房间"
            
            # 计算房间使用时长
            duration = 0
            if trip.room_access_details:
                # 查找最后一次接入记录
                access_lines = trip.room_access_details.split("\n")
                last_access_time = None
                for line in reversed(access_lines):
                    if "接入房间" in line and not "断开房间" in line:
                        # 解析接入时间
                        try:
                            access_time_str = line.split(": ")[0]
                            last_access_time = datetime.strptime(access_time_str, "%Y-%m-%d %H:%M:%S")
                            break
                        except ValueError:
                            continue
            
            # 更新房间断开明细
            if trip.room_access_details:
                trip.room_access_details += f"\n{disconnect_detail}"
            else:
                trip.room_access_details = disconnect_detail
            
            # 更新互动时长
            if last_access_time:
                duration = (current_time - last_access_time).seconds
                trip.interaction_duration += duration
                logger.info(f"行程 {request.trip_id} 断开房间，本次使用时长: {duration}秒，累计互动时长: {trip.interaction_duration}秒")
            else:
                logger.warning(f"行程 {request.trip_id} 断开房间，但未找到对应的接入记录")
        elif request.update_type == "query_trip_status":
            # 查询支付状态
            logger.info(f"查询行程支付状态: {request.trip_id}")
        else:
            return JSONResponse(content={"code": -1, "message": "无效的更新类型"})

        # 更新数据库
        db.commit()
        db.refresh(trip)

        # 构建返回的行程信息
        trip_data = {
            "trip_id": trip.trip_id,
            "device_id": trip.device_id,
            "user_id": trip.user_id,
            "scenic_name": trip.scenic_name,
            "start_time": trip.start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": trip.end_time.strftime("%Y-%m-%d %H:%M:%S") if trip.end_time else None,
            "status": trip.status,
            "deposit_status": trip.deposit_status,
            "deposit_amount": trip.deposit_amount,
            "consumption": trip.consumption,
            "refund_amount": trip.refund_amount,
            "interaction_duration": trip.interaction_duration,
            "device_status": trip.device_status,
            "create_time": trip.create_time.strftime("%Y-%m-%d %H:%M:%S"),
            "update_time": trip.update_time.strftime("%Y-%m-%d %H:%M:%S"),
            "invoice_status": trip.invoice_status,
            "invoice_img": "https://www.lingyagent.com/static/images/zzy_invoice.jpg",
            "qrcode_base64": trip.qrcode_base64
        }

        return JSONResponse(content={
            "code": 0,
            "message": "行程更新成功",
            "data": trip_data
        })

    except Exception as e:
        logger.error(f"更新行程异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 用户历史行程查询接口
@app.post("/api/trip/history")
def get_trip_history(request: OpenidRequest, db: Session = Depends(get_db)):
    try:
        logger.info(f"查询用户历史行程, openid: {request.openid}")
        openid = request.openid
        # 查询该openid下的所有行程
        trips = db.query(TripInfo).filter(TripInfo.user_id == openid).order_by(TripInfo.start_time.desc()).all()
        
        if not trips:
            logger.info(f"未找到用户 {openid} 的行程记录")
            return JSONResponse(content={
                "code": 0,
                "message": "未找到行程记录",
                "data": []
            })
        
        # 构造响应数据
        trip_list = []
        for trip in trips:
            trip_list.append({
                "trip_id": trip.trip_id,
                "scenic_name": trip.scenic_name,
                "start_time": trip.start_time.strftime("%Y-%m-%d %H:%M:%S")
            })
        
        logger.info(f"查询到 {len(trips)} 条行程记录")
        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": trip_list
        })
    except Exception as e:
        logger.error(f"查询行程历史异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 用户反馈接口
@app.post("/api/user/feedback")
def submit_feedback(request: FeedbackRequest, db: Session = Depends(get_db)):
    try:
        logger.info(f"收到用户反馈, openid: {request.openid}")
        
        # 创建反馈记录
        new_feedback = UserFeedback(
            openid=request.openid,
            feedback=request.feedback,
            contact=request.contact
        )
        
        # 添加到数据库
        db.add(new_feedback)
        db.commit()
        db.refresh(new_feedback)
        
        logger.info(f"用户反馈提交成功, id: {new_feedback.id}")
        return JSONResponse(content={
            "code": 0,
            "message": "反馈提交成功",
            "data": {
                "feedback_id": new_feedback.id,
                "create_time": new_feedback.create_time.strftime("%Y-%m-%d %H:%M:%S")
            }
        })
    except Exception as e:
        logger.error(f"提交反馈异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 新增查询单个订单支付状态接口
@app.post("/api/trip/paystatus")
def get_trip_payment_status(request: UpdateTripRequest, db: Session = Depends(get_db)):
    try:
        trip_id = request.trip_id
        logger.info(f"查询行程 {trip_id} 的支付状态")

        # 1. 查询数据库中的行程信息
        trip = db.query(TripInfo).filter(TripInfo.trip_id == trip_id).first()
        if not trip:
            logger.error(f"行程 {trip_id} 不存在")
            return {
                "code": -1,
                "message": f"行程 {trip_id} 不存在",
                "data": None
            }
        if trip.deposit_status == "已支付":
            logger.info(f"行程 {trip_id} 已支付")
            return {
                "code": 0,
                "message": f"行程 {trip_id} 已支付",
                "data": {
                    "trip_id": trip_id,
                    "deposit_status": trip.deposit_status,
                    "status": trip.status
                }
            }
        # 2. 调用微信接口查询支付状态
        payment_result = query_wechat_order_status(trip_id)
        if not payment_result:
            logger.error(f"行程 {trip_id} 查询支付状态失败")
            return {
                "code": -1,
                "message": f"行程 {trip_id} 查询支付状态失败",
                "data": None
            }

        # 3. 更新数据库中的支付状态
        if payment_result["status"] == "SUCCESS":
            trip.deposit_status = "已支付"
            if trip.status == "待支付": 
                trip.status = "浏览中"
            trip.update_time = datetime.now()
            db.commit()
            logger.info(f"行程 {trip_id} 支付状态已更新为已支付")
        elif payment_result["status"] in ["REFUND", "CLOSED"] and trip.deposit_status != payment_result["status"]:
            trip.deposit_status = payment_result["status"]
            trip.update_time = datetime.now()
            db.commit()
            logger.info(f"行程 {trip_id} 支付状态已更新为 {payment_result['status']}")

        # 4. 构建并返回响应
        response = {
            "trip_id": trip_id,

            "deposit_status": trip.deposit_status,
            "wechat_payment_status": payment_result["status"],
            "total_fee": payment_result.get("total_fee", 0),
            "transaction_id": payment_result.get("transaction_id", ""),
            "prepay_id": trip.prepay_id,
            "status": trip.status
        }

        return {
            "code": 0,
            "message": "success",
            "data": response
        }
    except HTTPException as e:
        logger.error(f"查询行程 {trip_id} 支付状态异常: {str(e)}")

# 定义发票信息请求模型
class InvoiceRequest(BaseModel):
    trip_id: str
    invoice_type: str  # 个人/单位
    name: str          # 个人姓名或单位名称
    tax_id: str = None  # 纳税人识别号(单位必填)
    address: str = None  # 单位地址
    phone: str = None   # 电话号码
    bank: str = None    # 开户银行
    account: str = None  # 银行账户
    email: str         # 收票邮箱

# 发票信息录入接口
@app.post("/api/invoice/submit")
def submit_invoice(request: InvoiceRequest, db: Session = Depends(get_db)):
    # 查询行程信息
    trip = db.query(TripInfo).filter(TripInfo.trip_id == request.trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="行程不存在")

    # 构造发票信息JSON
    invoice_info = {
        "invoice_type": request.invoice_type,
        "name": request.name,
        "tax_id": request.tax_id,
        "address": request.address,
        "phone": request.phone,
        "bank": request.bank,
        "account": request.account,
        "email": request.email
    }

    # 更新行程信息
    trip.invoice_info = str(invoice_info)
    trip.invoice_status = "已申请"
    db.commit()

    return {
        "code": 0,
        "message": "发票信息提交成功",
        "data": {
            "trip_id": request.trip_id,
            "invoice_status": trip.invoice_status
        }
    }

@app.post("/api/trip/client_cache")
def handle_user_step(request: UserStepRequest, db: Session = Depends(get_db)):
    try:
        # 查找对应的行程
        trip = db.query(TripInfo).filter(TripInfo.trip_id == request.trip_id).first()
        if not trip:
            return JSONResponse(content={"code": -1, "message": "未找到对应的行程"})
        print(request)
        if request.update_type == "read":
            # 读操作：返回user_step
            # 确保返回的结构包含value和log字段
            user_step = json.loads(trip.user_step) if trip.user_step else {}
            # 如果是旧结构，转换为新结构
            if "value" not in user_step and "log" not in user_step:
                # 假设旧结构的整个内容是value
                user_step = {
                    "value": user_step,
                    "log": []
                }
            return JSONResponse(content={
                "code": 0,
                "message": "success",
                "data": {
                    "trip_id": trip.trip_id,
                    "user_step": user_step
                }
            })
        elif request.update_type == "write":
            # 写操作：更新user_step，包含value和log字段
            if not request.user_step:
                return JSONResponse(content={"code": -1, "message": "user_step不能为空"})

            # 解析现有的user_step（如果存在）
            current_user_step = json.loads(trip.user_step) if trip.user_step else {}
            
            # 创建或更新user_step结构
            updated_user_step = {
                "value": request.user_step,  # 存储最新的user_step信息
                "log": current_user_step.get("log", [])  # 获取现有的log或创建新数组
            }
            
            # 添加新的log记录
            log_entry = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "user_step": request.user_step
            }
            updated_user_step["log"].append(log_entry)
            
            # 序列化并存储更新后的user_step
            trip.user_step = safe_json_dumps(updated_user_step)
            trip.update_time = datetime.now()
            db.commit()
            
            return JSONResponse(content={
                "code": 0,
                "message": "success",
                "data": {
                    "trip_id": trip.trip_id,
                    "user_step": updated_user_step
                }
            })
        else:
            return JSONResponse(content={"code": -1, "message": "无效的update_type，支持的值为'read'和'write'"})
    except Exception as e:
        logger.error(f"处理user_step请求异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 导入微信支付客户端
from wechat_pay import client as wechat_pay_client

# 获取微信支付签名接口
@app.post("/api/wechat/pay/signature")
async def get_wechat_pay_signature(request: WechatSignatureRequest, db: Session = Depends(get_db)):
    try:
        logger.info(f"开始获取微信支付签名: trip_id={request.trip_id}")
        # 查询行程获取prepay_id
        trip = db.query(TripInfo).filter(TripInfo.trip_id == request.trip_id).first()
        if not trip:
            logger.error(f"行程不存在: {request.trip_id}")
            return JSONResponse(content={"code": -1, "message": "行程不存在"})
        if not trip.prepay_id:
            logger.error(f"行程 {request.trip_id} 没有关联的prepay_id")
            return JSONResponse(content={"code": -1, "message": "行程没有关联的预支付订单ID"})

        # 生成签名
        timestamp = str(int(datetime.now().timestamp()))
        nonce_str = str(uuid.uuid4()).replace('-', '')[:32]
        package = f"prepay_id={trip.prepay_id}"
        sign_type = "RSA"

        # 构造签名串
        message = f"{settings.WECHAT_APPID}\n{timestamp}\n{nonce_str}\n{package}\n"
        logger.info(f"构造签名串: {message}")
        signature = wechat_pay_client.sign([settings.WECHAT_APPID, timestamp, nonce_str, package])
        logger.info(f"生成签名: {signature}")

        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": {
                "appId": settings.WECHAT_APPID,
                "timeStamp": timestamp,
                "nonceStr": nonce_str,
                "package": package,
                "signType": sign_type,
                "paySign": signature,
                "trip_id": request.trip_id,
                "prepay_id": trip.prepay_id
            }
        })
    except Exception as e:
        logger.error(f"获取微信支付签名异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 手动构造微信支付下单签名接口
@app.post("/api/wechat/pay/manual-signature")
async def manual_wechat_pay_signature(request: WechatSignatureRequest, db: Session = Depends(get_db)):
    try:
        logger.info(f"开始手动构造微信支付下单签名: trip_id={request.trip_id}")
        # 查询行程获取prepay_id
        trip = db.query(TripInfo).filter(TripInfo.trip_id == request.trip_id).first()
        if not trip:
            logger.error(f"行程不存在: {request.trip_id}")
            return JSONResponse(content={"code": -1, "message": "行程不存在"})
        if not trip.prepay_id:
            logger.error(f"行程 {request.trip_id} 没有关联的prepay_id")
            return JSONResponse(content={"code": -1, "message": "行程没有关联的预支付订单ID"})

        # 生成签名
        timestamp = str(int(datetime.now().timestamp()))
        nonce_str = str(uuid.uuid4()).replace('-', '')[:32]
        package = f"prepay_id={trip.prepay_id}"
        sign_type = "RSA"

        # 构造签名串（按照微信支付文档要求）
        # 签名串格式: HTTP请求方法\nURL\n请求时间戳\n请求随机串\n请求报文主体\n
        # 注意：这里的URL是指请求的绝对路径，不包括域名
        url = f"/v3/pay/transactions/jsapi"
        # 请求报文主体，这里我们使用订单信息构造
        body = {
            "appid": settings.WECHAT_APPID,
            "mchid": settings.WECHAT_MCH_ID,
            "description": f"行程支付-{request.trip_id}",
            "out_trade_no": request.trip_id,
            "notify_url": settings.WECHAT_NOTIFY_URL,
            "amount": {"total": int(trip.deposit_amount * 100), "currency": "CNY"},
            "payer": {"openid": trip.user_id}
        }
        body_str = json.dumps(body, separators=(',', ':'), ensure_ascii=False)

        # 构造完整签名串
        message = f"POST\n{url}\n{timestamp}\n{nonce_str}\n{body_str}\n"
        logger.info(f"构造手动签名串: {message}")

        # 生成签名
        # 注意：这里我们直接使用client.sign方法，但传入的参数是按照微信文档要求的签名串
        signature = wechat_pay_client.sign(["POST", url, timestamp, nonce_str, body_str])
        logger.info(f"生成手动签名: {signature}")

        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": {
                "appId": settings.WECHAT_APPID,
                "timeStamp": timestamp,
                "nonceStr": nonce_str,
                "package": package,
                "signType": sign_type,
                "paySign": signature,
                "manual_signature_string": message
            }
        })
    except Exception as e:
        logger.error(f"手动构造微信支付签名异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})



@app.post("/api/trip/location")
async def update_trip_location_enhanced(request: TripLocationRequest, db: Session = Depends(get_db), spot_db: Session = Depends(get_spot_data_db)):
    try:
        logger.info(f"收到简化版用户位置更新请求: {request}")
        user_info_data = request.user_info.copy() if isinstance(request.user_info, dict) else json.loads(request.user_info)
        
        # 配置参数
        distance_threshold = 30  # 距离阈值(米)
        time_threshold = 60  # 时间阈值(秒)
        nearest_threshold = 20  # 最近距离判断阈值(米)
        
        # 2. 定义Haversine公式计算地球表面两点之间的距离
        def haversine(lon1, lat1, lon2, lat2):
            # 将十进制度数转换为弧度
            lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])
            
            # Haversine公式
            dlon = lon2 - lon1 
            dlat = lat2 - lat1 
            a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
            c = 2 * math.asin(math.sqrt(a)) 
            r = 6371000  # 地球半径，单位米
            return c * r
        
        # 3. 直接从request获取user_step_idx并查询当前和之前的景点信息
        # 初始化变量
        is_deviated = False
        current_poi_data = None
        current_poi = None
        prev_poi = None
        
        try:
            user_step_idx = int(request.user_info.get("user_step_idx", 0))
        except (ValueError, TypeError):
            logger.warning(f"用户 {request.trip_id} 提供的user_step_idx无效: {request.user_step_idx}")
            user_step_idx = None
        
        # 3.1 查询当前讲解点信息
        if user_step_idx:
            current_spot_info = spot_db.query(SpotInfo).filter(SpotInfo.step_idx == user_step_idx).first()
            #logger.info(f"用户 {request.trip_id} 当前讲解点索引: {user_step_idx}，当前讲解点: {current_spot_info.spot_name if current_spot_info else '未知'}")
            
            if current_spot_info:
                current_spot_id = current_spot_info.spot_id
                user_info_data["current_spot_id"] = current_spot_id
                current_poi = spot_db.query(POI).filter(POI.spot_id == current_spot_id).first()
                
                if current_poi:
                    # 计算用户当前位置与当前讲解POI的距离
                    current_distance = haversine(request.longitude, request.latitude, current_poi.lon, current_poi.lat)
                    #logger.info(f"用户 {request.trip_id} 当前位置与当前讲解点 {current_poi.spot_name} 的距离: {round(current_distance, 2)} 米")
                    current_poi_data = {
                        "spot_id": current_poi.spot_id,
                        "spot_name": current_poi.spot_name,
                        "longitude": current_poi.lon,
                        "latitude": current_poi.lat,
                        "distance": round(current_distance, 2)
                    }
                    
                    # 3.2 查询上一个讲解点信息（如果用户不是在第一个讲解点）
                    if user_step_idx > 1:
                        prev_spot_info = spot_db.query(SpotInfo).filter(SpotInfo.spot_id == current_spot_id - 1).first()
                        #logger.info(f"用户 {request.trip_id} 上一个讲解点索引: {prev_spot_info.step_idx if prev_spot_info else '未知'}，上一个讲解点: {prev_spot_info.spot_name if prev_spot_info else '未知'}")
                        if prev_spot_info:
                            prev_spot_id = prev_spot_info.spot_id
                            user_info_data["prev_spot_id"] = prev_spot_id
                            prev_poi = spot_db.query(POI).filter(POI.spot_id == prev_spot_id).first()
                    
                    # 3.3 判断是否偏离当前讲解点
                    if current_distance > distance_threshold:
                        logger.info(f"用户 {request.trip_id} 偏离当前讲解点 {current_poi.spot_name} 超过阈值距离 {distance_threshold} 米")
                        # 检查是否持续偏离超过阈值时间
                        one_minute_ago = datetime.now() - timedelta(seconds=time_threshold)
                        recent_locations = db.query(TripLocation).filter(
                            TripLocation.trip_id == request.trip_id,
                            TripLocation.create_time >= one_minute_ago
                        ).order_by(TripLocation.create_time.desc()).all()
                        
                        # 判断是否需要豁免偏离
                        should_exempt = False
                        if len(recent_locations) >= 2 and prev_poi:
                            # 计算当前位置与上一个讲解点的距离
                            current_dist_to_prev = haversine(request.longitude, request.latitude, prev_poi.lon, prev_poi.lat)
                            
                            # 计算上一次位置与上一个讲解点的距离
                            prev_location = recent_locations[1]
                            prev_dist_to_prev = haversine(prev_location.longitude, prev_location.latitude, prev_poi.lon, prev_poi.lat)
                            
                            # 计算上一次位置与当前讲解点的距离
                            prev_dist_to_current = haversine(prev_location.longitude, prev_location.latitude, current_poi.lon, current_poi.lat)
                            # 豁免条件：离上一个讲解点越来越远 AND 离当前讲解点越来越近
                            if current_dist_to_prev > prev_dist_to_prev and current_distance < prev_dist_to_current:
                                should_exempt = True
                                #logger.info(f"用户正在从讲解点 {prev_poi.spot_name} 走向 {current_poi.spot_name}，豁免偏离判断")
                        
                        # 如果没有被豁免且持续偏离超过阈值时间，则标记为偏离
                        if not should_exempt and len(recent_locations) > 0:
                            all_above_threshold = all(loc.core_distance > distance_threshold for loc in recent_locations)
                            if all_above_threshold:
                                is_deviated = True
        
        # 4. 查询最近的讲解点
        nearest_poi = None
        min_distance = float('inf')
        pois = get_all_pois()       
        # 计算用户位置到每个POI的距离
        for poi in pois:
            distance = haversine(request.longitude, request.latitude, poi.lon, poi.lat)
            if distance < min_distance:
                min_distance = distance
                nearest_poi = poi
        
        # 准备最近POI的响应数据
        nearest_poi_data = None
        if nearest_poi:
            nearest_poi_data = {
                "spot_id": nearest_poi.spot_id,
                "spot_name": nearest_poi.spot_name,
                "longitude": nearest_poi.lon,
                "latitude": nearest_poi.lat,
                "distance": round(min_distance, 2),
            }
        logger.info(f"用户 {request.trip_id} 最近讲解点: {nearest_poi_data['spot_name'] if nearest_poi_data else '未知'}，距离: {nearest_poi_data['distance'] if nearest_poi_data else '未知'} 米")
        logger.info(f"用户 {request.trip_id} 当前经纬度: ({request.longitude}, {request.latitude})")

        # 5. 查询所有type为0、1、2的POI，用于计算near_core_distance和near_spot_distance
        all_pois = spot_db.query(POI).filter(POI.type.in_([0, 1, 2])).all()
        
        # 计算near_core_distance和near_core_name（type为0和1的景点）
        core_pois = [poi for poi in all_pois if poi.type in [0, 1]]
        near_core_distance = float('inf')
        near_core_name = None
        if core_pois:
            for poi in core_pois:
                distance = haversine(request.longitude, request.latitude, poi.lon, poi.lat)
                if distance < near_core_distance:
                    near_core_distance = distance
                    near_core_name = poi.spot_name
            near_core_distance = round(near_core_distance, 2)
        
        # 计算near_spot_distance和near_spot_name（所有type为0、1、2的景点）
        near_spot_distance = float('inf')
        near_spot_name = None
        if all_pois:
            for poi in all_pois:
                distance = haversine(request.longitude, request.latitude, poi.lon, poi.lat)
                if distance < near_spot_distance:
                    near_spot_distance = distance
                    near_spot_name = poi.spot_name
            near_spot_distance = round(near_spot_distance, 2)

        
        # 构建server_info
        server_info = {
            "core_distance": request.core_distance,
            "deviation_type": is_deviated,
            "near_poi_spot_id": nearest_poi.spot_id,
            "near_poi_spot_name": nearest_poi.spot_name,
            "prev_poi_spot_id": prev_poi.spot_id if prev_poi else None,
            "prev_poi_spot_name": prev_poi.spot_name if prev_poi else None,
            "wifi_list": request.wifi_list if hasattr(request, 'wifi_list') else None,
            "bluetooth_list": request.bluetooth_list if hasattr(request, 'bluetooth_list') else None,
            "near_core_distance": near_core_distance,
            "near_core_name": near_core_name,
            "near_spot_distance": near_spot_distance,
            "near_spot_name": near_spot_name,
        }
        
        # 将server_info添加到user_info中，以便存储到数据库
        user_info_data["server_info"] = server_info
        
        # 使用安全的JSON序列化，移除4字节Unicode字符，避免MySQL存储错误
        user_info_str = safe_json_dumps(user_info_data)
        
        # 现在创建并存储用户位置信息，包含了server_info
        new_location = TripLocation(
            trip_id=request.trip_id,
            longitude=request.longitude,
            latitude=request.latitude,
            core_distance=request.core_distance,
            user_info=user_info_str,
            deviation_type=1 if is_deviated else 0
        )
        db.add(new_location)
        db.commit()

        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": {
                "server_info": server_info
            }
        })  
    except Exception as e:
        logger.error(f"更新简化版用户位置异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

@app.post("/api/upload-image")
async def upload_image(file: UploadFile = File(...)):
    try:
        # 记录上传请求信息
        logger.info(f"接收到图片上传请求，文件名: {file.filename}, 内容类型: {file.content_type}")
        
        # 验证文件类型是否为图片
        if not file.content_type.startswith("image/"):
            logger.warning(f"文件类型验证失败，不是图片文件: {file.content_type}")
            return JSONResponse(content={"code": -1, "message": "仅支持图片文件上传"})
        
        # 生成唯一文件名，保留原始文件扩展名
        file_extension = file.filename.split(".")[-1] if "." in file.filename else "jpg"
        unique_filename = f"{uuid.uuid4().hex[:10]}.{file_extension}"
        print (file_extension,unique_filename)
        logger.info(f"生成唯一文件名: {unique_filename}")
        
        # 修改保存路径，确保和URL路径一致
        file_path = os.path.join("static", "camera_tmp", unique_filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"图片保存成功，路径: {file_path}")
        
        # 构建HTTPS链接
        image_url = f"https://www.lingyagent.com/static/camera_tmp/{unique_filename}"
        
        logger.info(f"图片上传完成，URL: {image_url}")
        return JSONResponse(content={"code": 0, "message": "上传成功", "data": {"url": image_url}})
    except Exception as e:
        logger.error(f"图片上传异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})


@app.post("/api/upload-image-tos")
async def upload_image_to_tos(file: UploadFile = File(...)):
    try:
        logger.info(f"接收到图片上传到TOS请求，文件名: {file.filename}, 内容类型: {file.content_type}")
        
        # 验证文件类型是否为图片
        if not file.content_type.startswith("image/"):
            logger.warning(f"文件类型验证失败，不是图片文件: {file.content_type}")
            return JSONResponse(content={"code": -1, "message": "仅支持图片文件上传"})
        
        # 生成唯一文件名，保留原始文件扩展名
        file_extension = file.filename.split(".")[-1] if "." in file.filename else "jpg"
        unique_filename = f"camera_tmp/{uuid.uuid4().hex[:10]}.{file_extension}"
        logger.info(f"生成TOS唯一文件名: {unique_filename}")
        
        # 初始化TOS客户端
        try:
            client = TosClientV2(
                ak=settings.TOS_ACCESS_KEY,
                sk=settings.TOS_SECRET_KEY,
                endpoint=settings.TOS_ENDPOINT,
                region=settings.TOS_REGION
            )
        except Exception as e:
            logger.error(f"初始化TOS客户端失败: {str(e)}")
            return JSONResponse(content={"code": -1, "message": f"初始化TOS客户端失败: {str(e)}"})
        
        # 读取文件内容并上传到TOS
        try:
            # 重置文件指针到开头
            file.file.seek(0)
            file_content = file.file.read()
            
            # 上传文件到TOS
            client.put_object(
                bucket=settings.TOS_BUCKET,
                key=unique_filename,
                content=file_content,
                content_type=file.content_type
            )
            
            logger.info(f"图片上传到TOS成功，文件名: {unique_filename}")
        except TosClientError as e:
            logger.error(f"TOS客户端错误: {str(e)}")
            return JSONResponse(content={"code": -1, "message": f"TOS客户端错误: {str(e)}"})
        except TosServerError as e:
            logger.error(f"TOS服务端错误: {str(e)}")
            return JSONResponse(content={"code": -1, "message": f"TOS服务端错误: {str(e)}"})
        except Exception as e:
            logger.error(f"上传文件到TOS失败: {str(e)}")
            return JSONResponse(content={"code": -1, "message": f"上传文件到TOS失败: {str(e)}"})
        
        # 构建TOS文件的外部可访问URL
        if settings.TOS_PUBLIC_DOMAIN:
            # 如果配置了自定义域名或CDN域名，使用该域名
            image_url = f"https://{settings.TOS_PUBLIC_DOMAIN}/{unique_filename}"
        else:
            # 否则使用TOS默认域名
            image_url = f"https://{settings.TOS_BUCKET}.{settings.TOS_ENDPOINT}/{unique_filename}"
        
        logger.info(f"TOS图片上传完成，URL: {image_url}")
        return JSONResponse(content={"code": 0, "message": "上传成功", "data": {"url": image_url}})
    except Exception as e:
        logger.error(f"图片上传到TOS异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 在现有的请求模型定义部分添加
class SyncRequest(BaseModel):
    version: str  # 格式：20250914

# 在文件末尾的其他API接口附近添加数据同步接口
@app.get("/api/sync/resources")
async def sync_resources():
    try:  
        latest_version = "20251221"  # 示例最新版本号
        # 音频和图片压缩包的下载地址
        # 在实际应用中，这些地址可能存储在配置文件或数据库中
        voice_download_url = "https://www.lingyagent.com/static/voice_path.zip"
        video_download_url = "https://www.lingyagent.com/static/video_path.zip"
        pic_download_url = "https://www.lingyagent.com/static/pic_path.zip"
        
        # 构建响应数据
        data = {
            "version": latest_version,
            "voice_url": voice_download_url,
            "video_url": video_download_url,
            "pic_url": pic_download_url
        }
        
        # 返回响应
        return JSONResponse(content={
            "code": 0,
            "message": "查询成功",
            "data": data
        })
        
    except Exception as e:
        logger.error(f"资源同步请求处理异常: {str(e)}")
        return JSONResponse(content={
            "code": -1,
            "message": f"处理失败: {str(e)}",
            "data": {
                "isUpdate": 0,
                "voice_url": "",
                "pic_url": ""
            }
        })

# @app.get("/6ZTWzCkigJ.txt", include_in_schema=False)
# async def get_txt_file():
#     file_path = "/root/smart-tour-guide-server-python/6ZTWzCkigJ.txt"
#     return FileResponse(path=file_path, filename="6ZTWzCkigJ.txt", media_type="text/plain")


@app.get("/api/spot-data")
async def get_spot_data(db: Session = Depends(get_spot_data_db)):
    try:
        logger.info("开始读取spot_data数据库中的poi、spot_info和topic表数据")
        
        # 查询poi表数据
        pois = db.query(POI).all()
        poi_list = [model_to_dict(poi) for poi in pois]
        
        # 查询topic表数据
        topics = db.query(Topic).all()
        topic_list = [model_to_dict(topic) for topic in topics]

        # 查询spot_info1表数据
        spot_infos = db.query(SpotInfo).all()
        spot_info_list = [model_to_dict(spot_info) for spot_info in spot_infos]

        spot_infos1 = db.query(SpotInfo1).all()
        spot_info_list1 = [model_to_dict(spot_info) for spot_info in spot_infos1]
        
        # 查询spot_info2表数据
        spot_infos2 = db.query(SpotInfo2).all()
        spot_info_list2 = [model_to_dict(spot_info) for spot_info in spot_infos2]
        
        
        # 构建响应数据
        data = {
            "story_type": [
                {"type": "跟随（精讲）", "id": 7527171445105917987, "spot_info": "spot_info"},
                {"type": "跟随（简洁）", "id": 7580000577371947060, "spot_info": "spot_info_1"},
                {"type": "自由游览", "id": 7579998513834098740, "spot_info": "spot_info_2"}
            ],
            "poi": poi_list,
            "topic": topic_list,
            "spot_info": spot_info_list,
            "spot_info_1": spot_info_list1,
            "spot_info_2": spot_info_list2

        }
        
        logger.info(f"成功读取spot_data数据，poi数量: {len(poi_list)}, spot_info数量: {len(spot_info_list)}, topic数量: {len(topic_list)}")
        return JSONResponse(content={"code": 0, "message": "获取成功", "data": data})
        
    except Exception as e:
        logger.error(f"读取spot_data数据失败: {str(e)}")
        return JSONResponse(content={"code": -1, "message": f"获取数据失败: {str(e)}"})

@app.post("/api/upload-client-log")
async def upload_client_log(file: UploadFile = File(...)):
    try:
        # 记录上传请求信息
        logger.info(f"接收到客户端日志文件上传请求，文件名: {file.filename}, 内容类型: {file.content_type}")
        
        # 直接使用原始文件名，不进行修改
        unique_filename = file.filename
        logger.info(f"使用原始文件名: {unique_filename}")
        
        # 从文件名中提取日期（格式：20260104_abcde_123.log）
        # 分割文件名，提取第一个下划线前的日期部分
        if "_" in unique_filename:
            date_from_filename = unique_filename.split("_")[0]
        else:
            # 如果文件名没有下划线，使用当前日期
            date_from_filename = datetime.now().strftime("%Y%m%d")
            logger.warning(f"文件名 {unique_filename} 格式不符合预期，使用当前日期: {date_from_filename}")
        
        # 保存路径：static/client_logs/YYYYMMDD/filename
        log_dir = os.path.join("static", "client_logs", date_from_filename)
        # 确保目录存在
        if not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
            logger.info(f"创建日期文件夹: {log_dir}")
        
        file_path = os.path.join(log_dir, unique_filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"客户端日志文件保存成功，路径: {file_path}")
        
        # 返回成功响应
        return JSONResponse(content={"code": 0, "message": "日志文件上传成功", "data": {"filename": unique_filename, "date_folder": date_from_filename}})
    except Exception as e:
        logger.error(f"客户端日志文件上传异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 管理后台登录接口
@app.post("/api/admin/login")
def admin_login(admin_user: AdminUser):
    try:
        user = ADMIN_USERS.get(admin_user.username)
        if not user or not verify_password(admin_user.password, user["hashed_password"]):
            return JSONResponse(content={"code": -1, "message": "用户名或密码错误"})
        
        access_token = create_access_token(data={"sub": user["username"]})
        return JSONResponse(content={
            "code": 0,
            "message": "登录成功",
            "data": {
                "access_token": access_token,
                "token_type": "bearer",
                "username": user["username"]
            }
        })
    except Exception as e:
        logger.error(f"管理员登录异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 获取所有行程信息接口
@app.get("/api/admin/trips")
def get_all_trips(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin_user),
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 20
):
    try:
        logger.info(f"管理员 {current_user['username']} 查询所有行程")
        
        # 构建查询
        query = db.query(TripInfo)
        
        # 根据状态过滤
        if status:
            query = query.filter(TripInfo.status == status)
        
        # 分页查询
        total = query.count()
        trips = query.order_by(TripInfo.start_time.desc()).offset((page - 1) * page_size).limit(page_size).all()
        
        # 构造响应数据
        trip_list = []
        for trip in trips:
            trip_list.append({
                "trip_id": trip.trip_id,
                "device_id": trip.device_id,
                "user_id": trip.user_id,
                "scenic_name": trip.scenic_name,
                "start_time": trip.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": trip.end_time.strftime("%Y-%m-%d %H:%M:%S") if trip.end_time else None,
                "status": trip.status,
                "deposit_status": trip.deposit_status,
                "deposit_amount": trip.deposit_amount,
                "consumption": trip.consumption,
                "refund_amount": trip.refund_amount,
                "device_status": trip.device_status,
                "private_info": trip.private_info,
                "create_time": trip.create_time.strftime("%Y-%m-%d %H:%M:%S")
            })
        
        return JSONResponse(content={
            "code": 0,
            "message": "success",
            "data": {
                "trips": trip_list,
                "total": total,
                "page": page,
                "page_size": page_size
            }
        })
    except Exception as e:
        logger.error(f"查询所有行程异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

# 手动终止行程接口
@app.post("/api/admin/trip/terminate")
def terminate_trip(
    trip_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin_user)
):
    try:
        logger.info(f"管理员 {current_user['username']} 尝试终止行程: {trip_id}")
        
        # 查询行程
        trip = db.query(TripInfo).filter(TripInfo.trip_id == trip_id).first()
        if not trip:
            logger.error(f"行程不存在: {trip_id}")
            return JSONResponse(content={"code": -1, "message": "行程不存在"})
        
        # 检查行程状态
        if trip.status in ["已结束", "已终止"]:
            logger.warning(f"行程 {trip_id} 已经是结束或终止状态")
            return JSONResponse(content={"code": -1, "message": "行程已经是结束或终止状态"})
        
        # 更新行程状态
        trip.status = "已终止"
        trip.end_time = datetime.now()
        db.commit()
        db.refresh(trip)
        
        logger.info(f"行程 {trip_id} 已被管理员终止")
        return JSONResponse(content={
            "code": 0,
            "message": "行程终止成功",
            "data": {
                "trip_id": trip.trip_id,
                "status": trip.status,
                "end_time": trip.end_time.strftime("%Y-%m-%d %H:%M:%S")
            }
        })
    except Exception as e:
        logger.error(f"终止行程异常: {str(e)}")
        return JSONResponse(content={"code": -1, "message": str(e)})

if __name__ == "__main__":
    # 配置UVicorn日志使用我们的logger
    uvicorn_log_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "handlers": {
            "default": {
                "class": "logging.StreamHandler",
                "formatter": "default"
            },
            "file": {
                "class": "logging.FileHandler",
                "formatter": "default",
                "filename": logger.handlers[0].baseFilename,  # 现在logger是从log_config导入的，有文件处理器
                "encoding": "utf-8"
            }
        },
        "formatters": {
            "default": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            }
        },
        "loggers": {
            "uvicorn": {
                "handlers": ["default", "file"],
                "level": "INFO"
            },
            "uvicorn.error": {
                "handlers": ["default", "file"],
                "level": "INFO"
            },
            "uvicorn.access": {
                "handlers": ["default", "file"],
                "level": "INFO"
            }
        }
    }

    # 启动UVicorn服务器
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        log_config=uvicorn_log_config
    )