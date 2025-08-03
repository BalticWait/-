import cv2
import numpy as np
import os
import tkinter as tk
from tkinter import filedialog
import json
import re

# 创建一个隐藏的根窗口
root = tk.Tk()
root.withdraw()  # 隐藏根窗口

# 弹出文件选择对话框，让用户选择图片
image_path = filedialog.askopenfilename(
    title="请选择要处理的图片文件",
    filetypes=[
        ("Image files", "*.png *.jpg *.jpeg *.bmp *.tiff"),
        ("PNG files", "*.png"),
        ("JPEG files", "*.jpg *.jpeg"),
        ("BMP files", "*.bmp"),
        ("TIFF files", "*.tiff"),
        ("All files", "*.*")
    ]
)

# 如果用户没有选择文件，退出程序
if not image_path:
    print("未选择文件，程序退出。")
    exit()

# 读取用户选择的图像
image = cv2.imread(image_path)


# 检查图像是否成功加载
if image is None:
    print(f"错误：无法加载图像 '{image_path}'")
    print("请检查以下事项:")
    print("1. 图像文件是否存在")
    print("2. 文件路径是否正确")
    print("3. 文件格式是否支持 (png, jpg, jpeg, bmp, tiff等)")
    print(f"当前工作目录: {os.getcwd()}")
    print(f"目录中的文件: {os.listdir('.')}")
    exit()
else:
    print(f"成功加载图像: {image_path}")
    print(f"图像尺寸: {image.shape[1]} x {image.shape[0]} 像素")
    print(f"图像通道数: {image.shape[2] if len(image.shape) == 3 else 1}")

# 创建图像副本用于显示结果
result_image = image.copy()

# 转换为HSV色彩空间，更便于颜色检测
hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

# 定义绿色范围（HSV色彩空间）
# 如果检测不到绿色圆点，可以尝试调整这些值
lower_green = np.array([30, 50, 50])    # 进一步降低色调下限以检测更多绿色
upper_green = np.array([90, 255, 255])  # 提高色调上限

print(f"\n使用的绿色范围 (HSV):")
print(f"下限: {lower_green}")
print(f"上限: {upper_green}")

# 根据绿色范围创建掩码
mask = cv2.inRange(hsv, lower_green, upper_green)

# 可选：使用形态学操作清理掩码
kernel = np.ones((3,3), np.uint8)
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

# 查找轮廓并筛选圆形
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
circles = []
for cnt in contours:
    # 筛选面积小的圆点（避免误检大轮廓）
    area = cv2.contourArea(cnt)
    # 扩大检测范围以适应不同大小的圆点
    if 3 < area < 100:
        # 计算轮廓的圆形度
        perimeter = cv2.arcLength(cnt, True)
        if perimeter == 0:
            continue
        circularity = 4 * np.pi * area / (perimeter * perimeter)
        
        # 放宽圆形度判断条件
        if 0.5 < circularity < 1.5:
            # 最小外接圆，取圆心和半径
            (x, y), radius = cv2.minEnclosingCircle(cnt)
            center = (int(x), int(y))
            radius = int(radius)
            
            # 在结果图像上绘制圆点
            cv2.circle(result_image, center, radius, (0, 255, 0), 2)
            cv2.circle(result_image, center, 2, (0, 0, 255), -1)
            
            circles.append(center)
            print(f"检测到圆点: 中心({int(x)}, {int(y)}), 半径: {radius}, 面积: {area:.2f}, 圆形度: {circularity:.2f}")

print(f"\n总共检测到 {len(circles)} 个圆点")

# 打印坐标（排序后输出）
circles_sorted = sorted(circles, key=lambda p: p[1])  # 按y轴（垂直）排序
print("\n检测到的绿色圆点坐标（按y轴排序）:")
for i, point in enumerate(circles_sorted):
    print(f"点 {i+1}: ({point[0]}, {point[1]})")

# 从下到上计算相邻圆点之间的偏移量
if len(circles_sorted) >= 2:
    print("\n相邻圆点之间的偏移量（从下到上）:")
    # 从最后一个点开始，向上计算偏移量
    for i in range(len(circles_sorted) - 1, 0, -1):
        upper_point = circles_sorted[i-1]
        lower_point = circles_sorted[i]
        offset_x = lower_point[0] - upper_point[0]
        offset_y = lower_point[1] - upper_point[1]
        distance = np.sqrt(offset_x**2 + offset_y**2)
        print(f"点 {i+1} 相对于点 {i} 的偏移量: ({offset_x:+.1f}, {offset_y:+.1f}), 距离: {distance:.1f}")
else:
    print("\n提示: 检测到的圆点少于2个，无法计算偏移量。")

# 获取用户输入的射速
try:
    fire_rate = float(input("\n请输入枪械射速（发/分钟）: "))
    if fire_rate <= 0:
        print("射速必须大于0，使用默认值600发/分钟")
        fire_rate = 600
except ValueError:
    print("输入无效，使用默认值600发/分钟")
    fire_rate = 600

# 计算每次移动的间隔（以毫秒为单位）
interval_ms = 60000 / fire_rate  # 每发子弹之间的间隔（毫秒），一分钟有60000毫秒
move_interval_ms = 10  # 每次移动的间隔（毫秒）
points_per_move = move_interval_ms / interval_ms  # 每次移动需要应用的点数

print(f"\n压枪宏设置:")
print(f"射速: {fire_rate} 发/分钟")
print(f"每发间隔: {interval_ms:.2f} 毫秒")
print(f"移动间隔: {move_interval_ms} 毫秒")
print(f"每次移动应用 {points_per_move:.2f} 发子弹的偏移量")

# 生成压枪宏索引
if len(circles_sorted) >= 2:
    print(f"\n压枪宏索引 (每{move_interval_ms}ms移动一次):")
    
    # 计算每发子弹之间的相对偏移量
    relative_offsets = []
    for i in range(len(circles_sorted) - 1, 0, -1):
        upper_point = circles_sorted[i-1]
        lower_point = circles_sorted[i]
        offset_x = lower_point[0] - upper_point[0]
        offset_y = lower_point[1] - upper_point[1]
        relative_offsets.append((offset_x, offset_y))
    
    # 生成移动指令，使相邻节点移动尽量相同并整合相同移动量的节点
    time_ms = 0
    move_commands = []  # 存储移动指令 (move_x, move_y)
    
    # 生成移动指令 - 为每发子弹生成对应的移动指令
    # 第一发子弹射出后立即开始偏移，所以从第一个偏移量开始应用
    for i in range(len(relative_offsets)):
        offset_x, offset_y = relative_offsets[i]
        move_commands.append((offset_x, offset_y))
    
    # 根据射速和移动间隔整合移动指令
    # 计算每个移动间隔内需要处理多少发子弹
    bullets_per_move = move_interval_ms / interval_ms
    
    # 整合移动指令
    consolidated_commands = []
    current_bullet = 0.0
    
    # 限制只处理30发子弹的数据
    max_bullets = min(30, len(move_commands))
    
    while current_bullet < max_bullets:
        # 计算当前需要应用的偏移量
        integer_bullets = int(current_bullet)
        fractional_part = current_bullet - integer_bullets
        
        if integer_bullets < len(move_commands):
            move_x, move_y = move_commands[integer_bullets]
            
            # 如果有小数部分，需要考虑下一个偏移量的加权
            if integer_bullets + 1 < len(move_commands) and fractional_part > 0:
                next_move_x, next_move_y = move_commands[integer_bullets + 1]
                move_x = move_x * (1 - fractional_part) + next_move_x * fractional_part
                move_y = move_y * (1 - fractional_part) + next_move_y * fractional_part
            
            # 将整合后的移动指令添加到列表中
            if consolidated_commands and \
               round(move_x) == consolidated_commands[-1][0] and \
               round(move_y) == consolidated_commands[-1][1]:
                # 如果当前移动与上一个移动相同，则增加上一个指令的计数
                consolidated_commands[-1] = (round(move_x), round(move_y), consolidated_commands[-1][2] + 1)
            else:
                # 添加新的移动指令
                consolidated_commands.append((round(move_x), round(move_y), 1))
        
        current_bullet += bullets_per_move
    
    # 输出整合后的移动指令
    time_ms = 0
    total_count = 0
    for move_x, move_y, count in consolidated_commands:
        print(f"移动 ({move_x:+d}, {move_y:+d}) 持续 {count} 次")
        total_count += count
        time_ms += count * move_interval_ms
    
    print(f"\n总共生成 {total_count} 个移动指令，持续 {time_ms}ms")
    
    # 创建符合指定格式的数据结构
    gun_name = re.sub(r'\.[^.]*$', '', os.path.basename(image_path))  # 获取图片文件名（不含扩展名）
    output_data = {
        gun_name: []
    }
    
    # 添加移动指令到输出数据
    for move_x, move_y, count in consolidated_commands:
        output_data[gun_name].append({
            "number": count,
            "offset": [move_x, move_y]
        })
    
    # 生成输出文件名
    output_filename = f"{gun_name}_output.txt"
    
    # 将数据写入文本文件
    try:
        with open(output_filename, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=4, ensure_ascii=False)
        print(f"\n结果已保存到文件: {output_filename}")
    except Exception as e:
        print(f"无法保存结果到文件: {e}")
else:
    print("\n检测到的圆点少于2个，无法生成压枪宏。")

# 显示结果（添加错误处理）
try:
    cv2.imshow('Original Image', image)
    cv2.imshow('Mask', mask)
    cv2.imshow('Detected Circles', result_image)
    print("\n按任意键关闭图像窗口...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
except Exception as e:
    print(f"\n无法显示图像窗口: {e}")
    print("这可能是因为没有GUI环境或者显示设备不可用")

# 保存结果图像到文件
try:
    cv2.imwrite('result_output.png', result_image)
    print("结果图像已保存为 result_output.png")
except Exception as e:
    print(f"无法保存结果图像: {e}")