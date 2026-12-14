"""
测试图片识别的中英文映射功能
"""

from detection.yolo_detector import YOLODetector
from config.settings import Config

print("=" * 60)
print("AI食谱小程序 - 图片识别中英文映射测试")
print("=" * 60)

# 初始化检测器
detector = YOLODetector()

# 测试用例：使用之前截图中的 "Pork plum meat" 图片
test_image = "uploads/test_pork_plum.jpg"

print(f"\n测试图片: {test_image}")
print("-" * 60)

try:
    # 执行检测
    results = detector.detect(test_image)
    
    print(f"\n✅ 检测成功！")
    print(f"检测到 {len(results)} 个食材:\n")
    
    for i, item in enumerate(results, 1):
        print(f"【食材 {i}】")
        print(f"  名称: {item['name']}")
        print(f"  置信度: {item['confidence']:.2%}")
        print(f"  坐标: {item['bbox']}")
        
except FileNotFoundError:
    print(f"\n️  测试图片不存在: {test_image}")
    print("\n💡 提示: 请将测试图片放入 backend/uploads/ 目录，并命名为 test_pork_plum.jpg")
    print("   或者修改此脚本中的 test_image 变量指向实际存在的图片")
except Exception as e:
    print(f"\n❌ 检测失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
