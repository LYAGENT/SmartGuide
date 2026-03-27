import requests
import json
import time

# 测试配置
BASE_URL = "http://localhost:8000"
TEST_TRIP_ID = "trip_01c95da0d9"

# 测试函数：测试写操作
def test_write_user_step():
    print("测试写操作...")
    url = f"{BASE_URL}/api/trip/client_cache"
    headers = {"Content-Type": "application/json"}

    # 第一次写入
    user_step_data = {"step": 1, "info": "开始行程"}
    data = {
        "trip_id": TEST_TRIP_ID,
        "update_type": "write",
        "user_step": user_step_data
    }

    response = requests.post(url, headers=headers, data=json.dumps(data))
    print(f"第一次写入响应: {response.status_code}")
    print(f"响应内容: {response.json()}\n")

    # 等待1秒
    time.sleep(1)

    # 第二次写入
    user_step_data = {"step": 2, "info": "到达景点A"}
    data = {
        "trip_id": TEST_TRIP_ID,
        "update_type": "write",
        "user_step": user_step_data
    }

    response = requests.post(url, headers=headers, data=json.dumps(data))
    print(f"第二次写入响应: {response.status_code}")
    print(f"响应内容: {response.json()}\n")

# 测试函数：测试读操作
def test_read_user_step():
    print("测试读操作...")
    url = f"{BASE_URL}/api/trip/client_cache"
    headers = {"Content-Type": "application/json"}

    data = {
        "trip_id": TEST_TRIP_ID,
        "update_type": "read"
    }

    response = requests.post(url, headers=headers, data=json.dumps(data))
    print(f"读取响应: {response.status_code}")
    print(f"响应内容: {response.json()}\n")

    # 验证结构是否正确
    if response.status_code == 200:
        user_step = response.json().get("data", {}).get("user_step", {})
        if "value" in user_step and "log" in user_step:
            print("验证通过: user_step包含value和log字段")
            print(f"value字段内容: {user_step['value']}")
            print(f"log字段内容: {user_step['log']}")
            print(f"log记录数量: {len(user_step['log'])}")
        else:
            print("验证失败: user_step缺少value或log字段")

if __name__ == "__main__":
    print("开始测试/api/trip/client_cache接口...\n")
    test_write_user_step()
    test_read_user_step()
    print("测试完成")