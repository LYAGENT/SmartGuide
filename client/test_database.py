import requests
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, Any

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseTestClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        """初始化客户端

        Args:
            base_url: 服务器基础URL，默认为http://localhost:8000
        """
        self.base_url = base_url
        self.session = requests.Session()

    def test_user_create(self, user_id: str = None, username: str = None) -> Dict[str, Any]:
        """测试用户创建接口

        Args:
            user_id: 用户ID，默认为None（自动生成）
            username: 用户名，默认为None（自动生成）

        Returns:
            服务器响应
        """
        url = f"{self.base_url}/api/v1/process"
        logger.info(f"测试用户创建接口: {url}")

        # 生成测试数据
        if user_id is None:
            user_id = f"test_user_{uuid.uuid4().hex[:8]}"
        if username is None:
            username = f"测试用户_{uuid.uuid4().hex[:6]}"

        payload = {
            "user_id": user_id,
            "action": "user_create",
            "data": {
                "username": username,
                "avatar": "https://example.com/avatar.jpg",
                "phone": "13800138000",
                "email": f"{user_id}@example.com"
            }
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
            logger.info(f"用户创建测试成功: {result}")
            return result
        except Exception as e:
            logger.error(f"用户创建测试失败: {str(e)}")
            # 打印响应内容以便调试
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"响应状态码: {e.response.status_code}")
                logger.error(f"响应内容: {e.response.text}")
            raise

    def test_recharge(self, user_id: str, order_id: str = None, amount: float = 100.0) -> Dict[str, Any]:
        """测试充值接口

        Args:
            user_id: 用户ID
            order_id: 订单ID，默认为None（自动生成）
            amount: 充值金额，默认为100.0

        Returns:
            服务器响应
        """
        url = f"{self.base_url}/api/v1/process"
        logger.info(f"测试充值接口: {url}")

        # 生成测试数据
        if order_id is None:
            order_id = f"order_{uuid.uuid4().hex[:10]}"

        payload = {
            "user_id": user_id,
            "action": "recharge",
            "data": {
                "order_id": order_id,
                "amount": amount,
                "currency": "CNY",
                "payment_method": "wechat_pay"
            }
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
            logger.info(f"充值测试成功: {result}")
            return result
        except Exception as e:
            logger.error(f"充值测试失败: {str(e)}")
            # 打印响应内容以便调试
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"响应状态码: {e.response.status_code}")
                logger.error(f"响应内容: {e.response.text}")
            raise

    def test_user_create_and_recharge(self) -> Dict[str, Any]:
        """测试用户创建并充值的完整流程

        Returns:
            包含用户和充值信息的字典
        """
        logger.info("开始测试用户创建并充值流程")

        # 1. 创建用户
        user_result = self.test_user_create()
        user_id = user_result['result']['user_id']

        # 2. 为该用户充值
        recharge_result = self.test_recharge(user_id)

        logger.info("用户创建并充值流程测试完成")
        return {
            "user": user_result,
            "recharge": recharge_result
        }

if __name__ == "__main__":
    # 创建测试客户端实例
    test_client = DatabaseTestClient()

    # 测试用户创建
    try:
        test_client.test_user_create()
    except Exception as e:
        logger.error(f"用户创建测试异常: {str(e)}")

    # 测试用户创建并充值流程
    try:
        test_client.test_user_create_and_recharge()
    except Exception as e:
        logger.error(f"用户创建并充值流程测试异常: {str(e)}")