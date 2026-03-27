#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试客户端日志文件上传接口
"""

import requests
import os
import tempfile
import uuid

# 服务器基础URL
BASE_URL = "http://localhost:8000"
UPLOAD_ENDPOINT = f"{BASE_URL}/api/upload-client-log"


def test_client_log_upload():
    """测试客户端日志文件上传接口"""
    print("=== 开始测试客户端日志文件上传接口 ===")
    
    try:
        # 1. 创建一个临时测试日志文件
        test_content = f"这是一个测试日志文件，生成时间: {uuid.uuid4()}\n测试内容行2\n测试内容行3"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
            f.write(test_content)
            temp_file_path = f.name
            temp_file_name = os.path.basename(temp_file_path)
        
        print(f"✓ 创建临时测试文件: {temp_file_path}")
        print(f"文件内容: {test_content}")
        
        try:
            # 2. 准备测试数据
            test_trip_id = f"test_trip_{uuid.uuid4().hex[:8]}"
            print(f"测试trip_id: {test_trip_id}")
            
            # 3. 构造请求数据
            files = {
                'file': (temp_file_name, open(temp_file_path, 'rb'), 'text/plain')
            }
            data = {
                'trip_id': test_trip_id
            }
            
            # 4. 发送POST请求
            print(f"\n✓ 发送请求到: {UPLOAD_ENDPOINT}")
            response = requests.post(UPLOAD_ENDPOINT, files=files, data=data)
            
            # 5. 检查响应
            print(f"✓ 收到响应，状态码: {response.status_code}")
            print(f"响应内容: {response.text}")
            
            # 6. 解析响应
            response_data = response.json()
            if response.status_code == 200 and response_data.get('code') == 0:
                print("\n🎉 测试成功！")
                print(f"上传的文件名: {response_data.get('data', {}).get('filename')}")
                return True
            else:
                print(f"\n❌ 测试失败！错误信息: {response_data.get('message')}")
                return False
                
        finally:
            # 清理临时文件
            os.unlink(temp_file_path)
            print(f"✓ 清理临时文件: {temp_file_path}")
            
    except Exception as e:
        print(f"\n❌ 测试过程中发生异常: {str(e)}")
        return False


if __name__ == "__main__":
    test_client_log_upload()