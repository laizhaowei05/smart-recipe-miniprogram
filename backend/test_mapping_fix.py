"""
测试图片识别的中英文映射功能
验证修复后是否能正确将英文类别名转换为中文
"""

from detection.yolo_detector import YOLODetector
import os

print("=" * 60)
print("AI食谱小程序 - 图片识别中英文映射测试")
print("=" * 60)

# 初始化检测器
detector = YOLODetector()

# 查找 uploads 目录中的图片文件
upload_dir = "uploads"
if not os.path.exists(upload_dir):
    print(f"\n❌ uploads 目录不存在: {upload_dir}")
    exit(1)

image_files = [f for f in os.listdir(upload_dir) if f.lower().endswith(('.jpg', '.png', '.jpeg', '.bmp', '.webp'))]

if not image_files:
    print(f"\n❌ uploads 目录中没有图片文件")
    print("\n💡 提示: 请将测试图片放入 backend/uploads/ 目录")
    exit(1)

print(f"\n找到 {len(image_files)} 张图片:\n")
for i, img in enumerate(image_files, 1):
    print(f"  {i}. {img}")

# 选择第一张图片进行测试
test_image = os.path.join(upload_dir, image_files[0])
print(f"\n{'=' * 60}")
print(f"测试图片: {test_image}")
print("-" * 60)

try:
    # 执行检测
    results = detector.detect(test_image)
    
    print(f"\n✅ 检测成功！")
    print(f"检测到 {len(results)} 个食材:\n")
    
    all_chinese = True
    for i, item in enumerate(results, 1):
        ingredient_name = item['ingredient']
        confidence = item['confidence']
        bbox = item['bbox']
        
        # 检查是否包含英文字符（排除纯数字和标点）
        has_english = any(c.isascii() and c.isalpha() for c in ingredient_name)
        
        if has_english:
            all_chinese = False
            print(f"⚠️  【食材 {i}】❌ 包含英文")
        else:
            print(f"✅【食材 {i}】")
        
        print(f"  名称: {ingredient_name}")
        print(f"  置信度: {confidence:.2%}")
        print(f"  坐标: {bbox}")
        print()
    
    if all_chinese:
        print("\n🎉 所有食材名称都是中文！修复成功！")
    else:
        print("\n⚠️  部分食材名称仍为英文，需要继续检查映射表")
        
except Exception as e:
    print(f"\n❌ 检测失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
