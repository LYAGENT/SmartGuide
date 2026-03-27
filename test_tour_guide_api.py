import requests

# 测试 /api/tour-guide 接口
def test_tour_guide_api():
    url = 'http://localhost:8000/api/tour-guide'
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        print(f"接口响应状态码: {response.status_code}")
        print(f"接口响应数据: {data}")
        
        # 验证数据格式是否正确
        if data.get('code') == 0 and isinstance(data.get('data'), list):
            print("测试成功: 接口返回了正确格式的数据")
            print(f"返回的导游信息数量: {len(data.get('data'))}")
            for i, guide in enumerate(data.get('data')):
                print(f"导游信息 {i+1}:")
                print(f"  标题: {guide.get('title')}")
                print(f"  描述: {guide.get('description')}")
                print(f"  封面图: {guide.get('coverImg')}")
        else:
            print("测试失败: 接口返回的数据格式不正确")
    except Exception as e:
        print(f"测试失败: {str(e)}")

if __name__ == "__main__":
    test_tour_guide_api()