# 创建文件: backend/debug_detect.py
"""
AI食谱小程序 - 图片识别故障诊断脚本
用于排查 YOLO 模型和图片检测问题
"""

import os
import sys

print("=" * 60)
print("AI食谱小程序 - 图片识别故障诊断")
print("=" * 60)

# 1. 检查模型文件
print("\n[1] 检查模型文件...")
try:
    from config.settings import Config
    model_path = Config.YOLO_MODEL_PATH
    print(f"   模型路径配置: {model_path}")
    
    if os.path.exists(model_path):
        print(f"   ✅ 模型文件存在")
        file_size = os.path.getsize(model_path)
        print(f"   文件大小: {file_size / (1024*1024):.2f} MB")
    else:
        print(f"   ❌ 模型文件不存在！")
        print(f"   请确认文件位置: {os.path.abspath(model_path)}")
        sys.exit(1)
except Exception as e:
    print(f"   ❌ 读取配置失败: {e}")
    sys.exit(1)

# 2. 尝试加载模型
print("\n[2] 尝试加载 YOLO 模型...")
try:
    from ultralytics import YOLO
    model = YOLO(model_path)
    print(f"   ✅ 模型加载成功")
    
    # 显示模型支持的类别
    print(f"\n   模型支持的类别 ({len(model.names)} 个):")
    for idx, name in model.names.items():
        print(f"      {idx}: {name}")
        
except Exception as e:
    print(f"   ❌ 模型加载失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 3. 测试图片检测
print("\n[3] 测试图片检测...")

# 查找 uploads 文件夹中的图片
uploads_dir = 'uploads'
if os.path.exists(uploads_dir):
    images = [f for f in os.listdir(uploads_dir) 
              if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.webp'))]
    
    if images:
        test_image = os.path.join(uploads_dir, images[0])
        print(f"   使用测试图片: {test_image}")
        
        try:
            results = model.predict(source=test_image, verbose=False)
            detections = []
            
            for box in results[0].boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                class_name = model.names[cls_id]
                
                if conf >= Config.YOLO_CONFIDENCE_THRESHOLD:
                    detections.append({
                        'ingredient': class_name.replace('_', ' '),
                        'confidence': round(conf, 4),
                        'bbox': box.xyxy[0].tolist()
                    })
            
            if detections:
                print(f"   ✅ 检测成功！找到 {len(detections)} 个食材:")
                for i, det in enumerate(detections, 1):
                    print(f"      {i}. {det['ingredient']} (置信度: {det['confidence']:.2%})")
            else:
                print(f"   ⚠️  未检测到食材（置信度阈值: {Config.YOLO_CONFIDENCE_THRESHOLD}）")
                print(f"   建议: 降低 YOLO_CONFIDENCE_THRESHOLD 到 0.25")
                
        except Exception as e:
            print(f"   ❌ 检测过程出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print(f"   ⚠️  uploads 文件夹中没有图片")
        print(f"   请将一张包含食材的图片放到: backend/uploads/")
else:
    print(f"   ⚠️  uploads 文件夹不存在")

# 4. 检查配置
print("\n[4] 检查配置参数...")
print(f"   置信度阈值: {Config.YOLO_CONFIDENCE_THRESHOLD}")
print(f"   NMS IoU 阈值: {Config.YOLO_NMS_IOU_THRESHOLD}")
print(f"   输入尺寸: {Config.YOLO_INPUT_SIZE}")

if Config.YOLO_CONFIDENCE_THRESHOLD > 0.3:
    print(f"   ️  置信度阈值较高，可能导致漏检")
    print(f"   建议修改 .env 文件中的 YOLO_CONFIDENCE_THRESHOLD=0.25")

# 5. 检查 Flask 服务
print("\n[5] 检查 Flask 服务状态...")
try:
    import requests
    response = requests.get('http://localhost:5000/api/health', timeout=3)
    if response.status_code == 200:
        print(f"   ✅ Flask 服务正常运行")
        data = response.json()
        print(f"   服务信息: {data}")
    else:
        print(f"   ❌ Flask 服务异常 (状态码: {response.status_code})")
except Exception as e:
    print(f"   ❌ Flask 服务未启动或无法连接: {e}")
    print(f"   请先运行: python app.py")

# 6. 测试 API 接口
print("\n[6] 测试 API 接口...")
try:
    import requests
    
    # 测试健康检查
    response = requests.get('http://localhost:5000/api/health', timeout=3)
    print(f"   /api/health: {'✅' if response.status_code == 200 else '❌'}")
    
    # 测试配置获取
    response = requests.get('http://localhost:5000/api/config', timeout=3)
    if response.status_code == 200:
        data = response.json()
        print(f"   /api/config: ✅")
        print(f"      模型路径: {data['data']['model_path']}")
        print(f"      模型存在: {data['data']['model_exists']}")
    else:
        print(f"   /api/config: ❌ (状态码: {response.status_code})")
    
    # 测试文本解析
    payload = {"text": "番茄鸡蛋"}
    response = requests.post('http://localhost:5000/api/parse_text', 
                           json=payload, timeout=5)
    if response.status_code == 200:
        data = response.json()
        print(f"   /api/parse_text: ✅")
        print(f"      解析结果: {data['data']['ingredients']}")
    else:
        print(f"   /api/parse_text: ❌ (状态码: {response.status_code})")
        
except Exception as e:
    print(f"   ❌ API 测试失败: {e}")

print("\n" + "=" * 60)
print("诊断完成")
print("=" * 60)
print("\n💡 下一步操作:")
print("1. 如果模型加载成功但检测不到食材，请降低置信度阈值")
print("2. 修改 backend/.env 文件: YOLO_CONFIDENCE_THRESHOLD=0.25")
print("3. 重启后端服务: Ctrl+C 停止，然后 python app.py")
print("4. 在小程序中重新测试图片识别")