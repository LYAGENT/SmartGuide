import requests
import json
import logging
import time
from typing import Dict, Any, Optional

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SmartTourGuideClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        """初始化客户端

        Args:
            base_url: 服务器基础URL，默认为http://localhost:8000
        """
        self.base_url = base_url
        self.session = requests.Session()

    def test_root(self) -> Dict[str, Any]:
        """测试根路径

        Returns:
            服务器响应
        """
        url = f"{self.base_url}/"
        logger.info(f"测试根路径: {url}")
        try:
            response = self.session.get(url)
            response.raise_for_status()
            result = response.json()
            logger.info(f"根路径测试成功: {result}")
            return result
        except Exception as e:
            logger.error(f"根路径测试失败: {str(e)}")
            raise

    def test_health(self) -> Dict[str, Any]:
        """测试健康检查接口

        Returns:
            服务器响应
        """
        url = f"{self.base_url}/health"
        logger.info(f"测试健康检查接口: {url}")
        try:
            response = self.session.get(url)
            response.raise_for_status()
            result = response.json()
            logger.info(f"健康检查测试成功: {result}")
            return result
        except Exception as e:
            logger.error(f"健康检查测试失败: {str(e)}")
            raise

    def test_process_request(self, user_id: str, action: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """测试请求处理接口

        Args:
            user_id: 用户ID
            action: 操作类型
            data: 请求数据

        Returns:
            服务器响应
        """
        url = f"{self.base_url}/api/v1/process"
        logger.info(f"测试请求处理接口: {url}")
        payload = {
            "user_id": user_id,
            "action": action,
            "data": data
        }
        logger.info(f"请求数据: {payload}")
        try:
            response = self.session.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"请求处理测试成功: {result}")
            return result
        except Exception as e:
            logger.error(f"请求处理测试失败: {str(e)}")
            # 打印响应内容以便调试
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"响应状态码: {e.response.status_code}")
                logger.error(f"响应内容: {e.response.text}")
            raise

    def test_wechat_login(self, code: str) -> Dict[str, Any]:
        """测试微信登录接口，获取openid

        Args:
            code: 小程序登录code

        Returns:
            服务器响应，包含openid
        """
        url = f"{self.base_url}/wechat/login"
        logger.info(f"测试微信登录接口: {url}")
        payload = {
            "code": code
        }
        try:
            response = self.session.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"微信登录测试成功: {result}")
            return result
        except Exception as e:
            logger.error(f"微信登录测试失败: {str(e)}")
            # 打印响应内容以便调试
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"响应状态码: {e.response.status_code}")
                logger.error(f"响应内容: {e.response.text}")
            raise

    def test_jsapi_pay(self, user_id: int, amount: float, code: Optional[str] = None, openid: Optional[str] = None) -> Dict[str, Any]:
        """测试JSAPI支付接口

        Args:
            user_id: 用户ID
            amount: 支付金额
            code: 小程序登录code (如果提供，将用于获取openid)
            openid: 用户openid (如果不提供code，则需要提供此参数)

        Returns:
            服务器响应
        """
        url = f"{self.base_url}/api/wechat/pay/jsapi"
        logger.info(f"测试JSAPI支付接口: {url}")
        try:
            # 生成唯一订单号
            order_id = "order_" + str(int(time.time()))
            
            payload = {
                "user_id": user_id,
                "amount": amount,
                "pay_type": "wechat_jsapi",
                "order_id": order_id,
                "code": code,
                "openid": openid,
            }
            
            # # 如果提供了code，则添加到请求中
            # if code:
            #     payload["code"] = code
            # # 如果提供了openid，则添加到请求中
            # elif openid:
            #     payload["openid"] = openid
            # else:
            #     raise ValueError("必须提供code或openid中的一个")
            print (payload)
            response = self.session.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            result = response.json()
            return result
        except Exception as e:
            logger.error(f"JSAPI支付接口测试失败: {str(e)}")
            # 打印响应内容以便调试
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"响应状态码: {e.response.status_code}")
                logger.error(f"响应内容: {e.response.text}")
            raise

    def test_new_trip(self, device_id: str, scenic_name: str, deposit_amount: float = 0.0, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """测试新建行程接口

        Args:
            device_id: 设备ID
            scenic_name: 景区名称
            deposit_amount: 押金金额，默认为0.0
            params: 额外参数，默认为None

        Returns:
            服务器响应
        """
        url = f"{self.base_url}/api/trip/new"
        logger.info(f"测试新建行程接口: {url}")
        payload = {
            "device_id": device_id,
            "scenic_name": scenic_name,
            "deposit_amount": deposit_amount
        }
        
        # 如果提供了额外参数，添加到请求体中
        if params:
            payload["params"] = params
            
        logger.info(f"请求数据: {payload}")
        try:
            response = self.session.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"新建行程测试成功: {result}")
            return result
        except Exception as e:
            logger.error(f"新建行程测试失败: {str(e)}")
            # 打印响应内容以便调试
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"响应状态码: {e.response.status_code}")
                logger.error(f"响应内容: {e.response.text}")
            raise

if __name__ == "__main__":
    # 创建客户端实例
    client = SmartTourGuideClient()
    
    # 测试根路径
    try:
        client.test_root()
    except Exception as e:
        logger.error(f"根路径测试异常: {str(e)}")

    # 测试健康检查
    try:
        client.test_health()
    except Exception as e:
        logger.error(f"健康检查测试异常: {str(e)}")

    # 测试微信登录获取openid
    try:
        # 替换为实际测试code
        test_user_id = 1  # 替换为实际用户ID
        test_amount = 0.01  # 测试金额，单位为元
        test_code = "test_code_here"  # 替换为实际测试code
        logger.info(f"开始测试微信登录接口")
        login_result = client.test_wechat_login(test_code)
        logger.info(f"微信登录接口测试结果: {login_result}")
        
        # 如果登录成功，使用获取到的openid测试JSAPI支付
        if login_result.get("code") == 0 and login_result.get("data", {}).get("openid"):
            test_user_id = 1  # 替换为实际用户ID
            test_amount = 0.01  # 测试金额，单位为元
            test_openid = login_result["data"]["openid"]
            
            logger.info(f"开始测试JSAPI支付接口(使用获取的openid): 用户{test_user_id}, 金额{test_amount}, openid{test_openid}")
            pay_result = client.test_jsapi_pay(
                user_id=test_user_id,
                amount=test_amount,
                openid=test_openid,
                code=test_code
            )
            logger.info(f"JSAPI支付接口测试结果: {pay_result}")
    except Exception as e:
        logger.error(f"微信登录和JSAPI支付测试异常: {str(e)}")

    
    # # 测试请求处理
    # try:
    #     test_data = {
    #         "location": "北京",
    #         "interest": "历史景点"
    #     }
    #     client.test_process_request("test_user_001", "query_guide", test_data)
    # except Exception as e:
    #     logger.error(f"请求处理测试异常: {str(e)}")

    # 测试新建行程接口
    try:
        test_device_id = "device_test_001"
        test_scenic_name = "测试景区"
        test_deposit_amount = 100.0
        test_params = {"test_key": "test_value"}
        
        logger.info(f"开始测试新建行程接口: 设备ID={test_device_id}, 景区名称={test_scenic_name}")
        trip_result = client.test_new_trip(
            device_id=test_device_id,
            scenic_name=test_scenic_name,
            deposit_amount=test_deposit_amount,
            params=test_params
        )
        logger.info(f"新建行程接口测试结果: {trip_result}")
    except Exception as e:
        logger.error(f"新建行程接口测试异常: {str(e)}")