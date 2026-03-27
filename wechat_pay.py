import uuid
import json
import logging
import requests
from datetime import datetime
from wechatpayv3 import WeChatPay, WeChatPayType
from sqlalchemy.orm import Session
from config import settings
from models import TripInfo
import base64

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 获取微信小程序openid
def get_wechat_openid(code):
    """
    通过小程序登录code获取openid
    :param code: 小程序调用wx.login()获取的code
    :return: openid或None
    """
    try:
        logger.info(f"开始获取openid, code: {code}")
        # 微信登录接口
        url = f"https://api.weixin.qq.com/sns/jscode2session?appid={settings.WECHAT_APPID}&secret={settings.WECHAT_APPSECRET}&js_code={code}&grant_type=authorization_code"
        logger.info(f"请求url: {url}")
        response = requests.get(url)
        logger.info(f"获取openid响应: {response.text}")
        data = response.json()
        print (data)
        if 'openid' in data:
            logger.info(f"获取openid成功: {data['openid']}")
            return data['openid'], data['session_key']
        else:
            logger.error(f"获取openid失败: {data.get('errmsg', '未知错误')}")
            return None, None
    except Exception as e:
        logger.error(f"获取openid异常: {str(e)}")
        return None, None

# 初始化WeChatPay客户端
logger.info(f"初始化微信支付客户端: mchid={settings.WECHAT_MCH_ID}, appid={settings.WECHAT_APPID}")
logger.info(f"证书序列号: {settings.WECHAT_CERT_SERIAL_NO}")
logger.info(f"私钥路径: {settings.WECHAT_PRIVATE_KEY_PATH}")
logger.info(f"证书目录: {settings.WECHAT_CERT_DIR}")

try:
    client = WeChatPay(
        wechatpay_type=WeChatPayType.MINIPROG,
        appid=settings.WECHAT_APPID,
        mchid=settings.WECHAT_MCH_ID,
        cert_serial_no=settings.WECHAT_CERT_SERIAL_NO,
        private_key=open(settings.WECHAT_PRIVATE_KEY_PATH).read(),
        apiv3_key=settings.WECHAT_API_V3_KEY,
        cert_dir=settings.WECHAT_CERT_DIR
    )
    logger.info("微信支付客户端初始化成功")
except Exception as e:
    logger.error(f"微信支付客户端初始化失败: {str(e)}")
    raise

# 调用微信支付JSAPI下单API
def wechat_jsapi_order(trip_id, total_fee, body, client_ip, openid):
    try:
        # 调用JSAPI支付下单接口
        logger.info(f"调用JSAPI支付下单接口: trip_id={trip_id}, total_fee={total_fee}, openid={openid}")
        result = client.pay(
            description=body,
            out_trade_no=trip_id,
            amount={'total':int(total_fee * 100), 'currency':'CNY'},
            payer={'openid': openid},
            notify_url=settings.WECHAT_NOTIFY_URL,
            pay_type=WeChatPayType.JSAPI
        )
        logger.info(f"JSAPI支付下单结果: {result}")
        
        # 解析元组结果
        if isinstance(result, tuple) and len(result) == 2:
            status_code, response_body = result
            if status_code == 200:
                # 解析JSON响应体
                import json
                try:
                    response_data = json.loads(response_body)
                    if 'prepay_id' in response_data:
                        # 生成签名
                        timestamp = str(int(datetime.now().timestamp()))
                        #timestamp = "n1554208460"
                        nonce_str = str(uuid.uuid4()).replace('-', '')[:32]
                        #nonce_str = "n593BEC0C930BF1AFEB40B4A08C8FB242"
                        package = f"prepay_id={response_data['prepay_id']}"
                        #package = f"prepay_id=wx201410272009395522657a690389285100"
                        sign_type = "RSA"

                        # 构造签名串
                        message = f"{settings.WECHAT_APPID}\n{timestamp}\n{nonce_str}\n{package}\n"
                        logger.info(f"构造签名串: {message}")
                        signature = client.sign([settings.WECHAT_APPID,timestamp,nonce_str,package])
                        logger.info(f"生成签名: {signature}")



                        return {
                            "appId": settings.WECHAT_APPID,
                            "timeStamp": timestamp,
                            "nonceStr": nonce_str,
                            "package": package,
                            "signType": sign_type,
                            "paySign": signature,
                            "trip_id": trip_id,
                            "prepay_id": response_data['prepay_id']
                        }
                    else:
                        logger.error(f"JSAPI支付下单失败: 响应中没有prepay_id字段")
                        raise ValueError(f"JSAPI支付下单失败: 响应中没有prepay_id字段")
                except json.JSONDecodeError as e:
                    logger.error(f"JSAPI支付下单响应解析失败: {str(e)}")
                    raise ValueError(f"JSAPI支付下单响应解析失败: {str(e)}")
            else:
                logger.error(f"JSAPI支付下单失败: 状态码{status_code}, 响应{response_body}")
                raise ValueError(f"JSAPI支付下单失败: 状态码{status_code}")
        else:
            logger.error(f"JSAPI支付下单失败: 无效的响应格式{result}")
            raise ValueError(f"JSAPI支付下单失败: 无效的响应格式")
    except Exception as e:
        logger.error(f"JSAPI支付下单异常: {str(e)}")
        raise


# 处理微信支付回调
def handle_wechat_pay_callback(request_body: bytes, headers: dict, db: Session):
    try:
        # 解析回调数据
        callback_data = request_body
        logger.info(f"收到微信支付回调: {callback_data}")
        # 验证签名并解析回调数据
        result = client.callback(callback_data, headers)
        logger.info(f"回调解析结果: {result}")

        if result and result['event_type'] == 'TRANSACTION.SUCCESS':
            # 处理支付成功逻辑
            resource = result['resource']
            out_trade_no = resource['out_trade_no']
            total_fee = int(resource['amount']['total']) / 100
            transaction_id = resource['transaction_id']

            # 更新行程支付状态
            # 假设订单号中包含行程ID信息，或者需要通过其他方式关联
            # 这里简化处理，假设订单号格式为"trip_{trip_id}_..."
            if out_trade_no.startswith('trip_'):
                trip_id = out_trade_no.split('_')[1].split('-')[0]
                trip = db.query(TripInfo).filter(TripInfo.trip_id == trip_id).first()
                if trip and trip.deposit_status == "未支付":
                    trip.deposit_status = "已支付"
                    trip.update_time = datetime.now()
                    db.commit()
                    logger.info(f"行程 {trip_id} 支付状态更新为已支付")

        return {
            "code": "SUCCESS",
            "message": "成功"
        }
    except Exception as e:
        logger.error(f"回调处理异常: {str(e)}")
        return {
            "code": "FAIL",
            "message": str(e)
        }   

# 修改查询微信支付订单状态函数为异步
def query_wechat_order_status(out_trade_no):
    try:
        logger.info(f"查询微信支付订单状态: {out_trade_no}")
        result = client.query(out_trade_no=out_trade_no)
        logger.info(f"查询订单结果: {result}")

        if isinstance(result, tuple) and len(result) == 2:
            status_code, response_body = result
            if status_code == 200:
                response_data = json.loads(response_body)
                return {
                    "status": response_data.get("trade_state", ""),
                    "total_fee": int(response_data.get("amount", {}).get("total", 0)) / 100,
                    "transaction_id": response_data.get("transaction_id", "")
                }
            else:
                logger.error(f"查询订单失败: 状态码{status_code}, 响应{response_body}")
                return None
        else:
            logger.error(f"查询订单失败: 无效的响应格式{result}")
            return None
    except Exception as e:
        logger.error(f"查询订单异常: {str(e)}")
        return None


def generate_request_signature(method, url, body, client):
    # 1. 获取HTTP请求方法
    # 2. 获取请求的绝对URL（去除域名部分）
    # 3. 获取当前时间戳
    timestamp = str(int(datetime.now().timestamp()))
    # 4. 生成随机串
    nonce_str = str(uuid.uuid4()).replace('-', '')[:32]
    # 5. 获取请求报文主体
    body_str = json.dumps(body) if body else ''
    
    # 构造签名串
    signature_str = f"{method}{url}{timestamp}{nonce_str}{body_str}"
    
    # 调用client.sign()方法生成签名
    # 注意：这里的sign方法参数需要是列表形式
    signature = client.sign([method, url, timestamp, nonce_str, body_str])
    
    return {
        'timestamp': timestamp,
        'nonce_str': nonce_str,
        'signature': signature,
        'serial_no': settings.WECHAT_CERT_SERIAL_NO,
        'sign_type': 'RSA'
    }


# 获取微信小程序access_token
def get_wechat_access_token():
    """
    获取微信小程序的access_token
    :return: access_token或None
    """
    try:
        logger.info("开始获取微信小程序access_token")
        # 微信access_token接口
        url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={settings.WECHAT_APPID}&secret={settings.WECHAT_APPSECRET}"
        logger.info(f"请求url: {url}")
        response = requests.get(url)
        logger.info(f"获取access_token响应: {response.text}")
        data = response.json()
        if 'access_token' in data:
            logger.info("获取access_token成功")
            return data['access_token']
        else:
            logger.error(f"获取access_token失败: {data.get('errmsg', '未知错误')}")
            return None
    except Exception as e:
        logger.error(f"获取access_token异常: {str(e)}")
        return None

# 调用微信小程序获取不限数量的小程序码接口
def get_unlimited_qrcode(trip_id, access_token=None):
    """
    调用微信小程序的getUnlimitedQRCode接口获取小程序码
    :param trip_id: 行程ID，用于生成scene参数
    :param access_token: 可选，如果不提供则自动获取
    :return: base64编码的小程序码图片或None
    """
    try:
        # 如果没有提供access_token，自动获取
        if not access_token:
            access_token = get_wechat_access_token()
            if not access_token:
                logger.error("获取access_token失败，无法生成小程序码")
                return None, None
                
        logger.info(f"开始生成小程序码，trip_id: {trip_id}")
        # 微信获取小程序码接口
        url = f"https://api.weixin.qq.com/wxa/getwxacodeunlimit?access_token={access_token}"
    
        
        data = {
            "scene": f"trip_id={trip_id}",  # 使用简化后的scene参数
            "page": "pages/campaign/campaign",  # 小程序页面路径，根据实际情况修改
            "check_path": False,  # 不检查页面是否存在
            "env_version": "release",  # 使用正式版小程序
            "width": 430  # 小程序码宽度
        }
        
        logger.info(f"请求小程序码参数: {data}")
        # 发送POST请求，注意这里需要使用json参数
        response = requests.post(url, json=data)
        
        # 检查响应是否为图片（如果是图片，Content-Type通常是image/jpeg等）
        if response.headers.get('Content-Type', '').startswith('image/'):
            logger.info("获取小程序码成功")
            # 将图片二进制数据转换为base64编码
            qrcode_base64 = base64.b64encode(response.content).decode('utf-8')
            return qrcode_base64, data.get("page")+"?"+data.get("scene")
        else:
            # 尝试解析JSON错误信息
            try:
                error_data = response.json()
                logger.error(f"获取小程序码失败: {error_data}")
            except:
                logger.error(f"获取小程序码失败，响应内容不是图片: {response.text}")
            return None, None
    except Exception as e:
        logger.error(f"获取小程序码异常: {str(e)}")
        return None, None