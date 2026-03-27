#!/usr/bin/env python3
import os
import sys

# 尝试导入PIL库，如果不存在则安装
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("正在安装Pillow库...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "Pillow"])
    from PIL import Image, ImageDraw, ImageFont

# 计算生成大约20MB图片所需的尺寸
# 假设每个像素3字节（RGB），我们需要大约20MB = 20 * 1024 * 1024 = 20971520字节
# 20971520 / 3 ≈ 6990507 像素
# 使用3000 x 2330 像素 (约6990000像素)
width = 9000
height = 8330

# 创建一个白色背景的RGB图像
image = Image.new('RGB', (width, height), color='white')

# 创建绘图对象
draw = ImageDraw.Draw(image)

# 尝试加载字体
font = None
try:
    font = ImageFont.load_default()
    # 尝试使用更大的字体大小
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
    except:
        pass
except:
    pass

# 在图片上绘制一些内容
text = "20MB Test Image for Smart Tour Guide"
draw.text((100, 100), text, fill="black", font=font)

# 绘制一些彩色方块来增加文件大小
for i in range(0, width, 100):
    for j in range(0, height, 100):
        color = (i % 255, j % 255, (i + j) % 255)
        draw.rectangle([i, j, i + 90, j + 90], fill=color)

# 确保static目录存在
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

# 保存图片到static目录
image_path = os.path.join(static_dir, "large_test_image.jpg")
image.save(image_path, "JPEG", quality=95)  # 使用高画质以确保文件大小

# 检查生成的文件大小
file_size = os.path.getsize(image_path) / (1024 * 1024)  # 转换为MB

print(f"成功生成图片: {image_path}")
print(f"图片尺寸: {width}x{height}")
print(f"文件大小: {file_size:.2f} MB")