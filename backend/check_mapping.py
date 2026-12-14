"""
检查中英文映射完整性
找出模型中所有类别，检查哪些还没有中文映射
"""

from ultralytics import YOLO
from config.settings import Config

print("=" * 60)
print("检查中英文映射完整性")
print("=" * 60)

# 加载模型
model = YOLO(Config.YOLO_MODEL_PATH, task='detect')

# 获取所有类别
all_classes = model.names
print(f"\n模型共有 {len(all_classes)} 个类别:\n")

# 当前已有的映射（从 yolo_detector.py 中提取）
existing_map = {
    # 蔬菜类
    'tomato', 'potato', 'carrot', 'onion', 'garlic', 'ginger',
    'cucumber', 'eggplant', 'pepper', 'green_pepper', 'capsicum',
    'broccoli', 'cauliflower', 'cabbage', 'lettuce', 'spinach',
    'celery', 'leek', 'scallion', 'mushroom', 'shiitake', 'enoki',
    'corn', 'pumpkin', 'zucchini', 'asparagus_lettuce', 'bok_choy',
    'water_spinach', 'lotus_root', 'bamboo_shoot', 'bean_sprout',
    'okra', 'bitter_gourd', 'loofah', 'wax_gourd', 'bottle_gourd',
    'taro', 'sweet_potato', 'purple_sweet_potato', 'raddish',
    'white_radish', 'turnip', 'beetroot',
    'beans', 'cassava', 'chinese_cabbage', 'chinese_yam', 'chives',
    
    # 水果类
    'apple', 'banana', 'orange', 'lemon', 'grapes', 'strawberry',
    'blueberry', 'blackberry', 'raspberry', 'watermelon', 'papaya',
    'mango', 'pineapple', 'kiwi', 'peach', 'pear', 'plum', 'apricot',
    'cherry', 'fig', 'guava', 'dragonfruit', 'rambutan', 'pomegranate',
    'olive', 'avocado', 'dates',
    
    # 肉类
    'pork', 'beef', 'lamb', 'chicken', 'duck',
    'pork_belly', 'pork_ribs', 'pork_tenderloin', 'pork_chop',
    'pork_plum_meat', 'pork_scapula', 'pork_spare_ribs', 'pork_tail',
    'pork_trotter', 'pork_lung', 'pork_kidney', 'pork_blood', 'pork_heart',
    'beef_steak', 'beef_brisket', 'beef_offal', 'beef_hairy_tripe',
    'beef_fatty', 'beef_bone',
    'lamb_chop', 'lamb_spine', 'lamb_kidney',
    'pork_liver', 'beef_heart', 'pork_intestine', 'beef_tripe',
    'beef_tripe_lace', 'pork_stomach',
    'chicken_breast', 'chicken_cartilage', 'chicken_drumlet', 'chicken_drumstick',
    'chicken_egg', 'chicken_feet', 'chicken_heart', 'chicken_neck',
    'chicken_wing_mid', 'chicken_wing_root', 'chicken_wing_tip',
    
    # 蛋类
    'egg', 'duck_egg', 'quail_egg', 'preserved_egg',
    
    # 海鲜类
    'fish', 'shrimp', 'crab', 'lobster', 'oyster', 'scallop', 'river_snail',
    
    # 豆制品
    'tofu', 'dried_tofu', 'bean_curd_skin',
    
    # 其他
    'rice', 'noodle', 'bread', 'peanuts', 'konjac',
    'snow_pea', 'green_beans', 'peas', 'morel',
    'white_mushroom', 'white_shimeji', 'garlic_scallion', 'garlic_scape',
    'cilantro', 'bitter_chrysanthemum', 'garland_chrysanthemum',
    'paprika', 'jalapeno', 'chili_pepper', 'baby_pumpkin', 'sweetcorn',
}

# 检查哪些类别没有映射
missing_classes = []
for idx, class_name in all_classes.items():
    # 使用小写比较，因为 yolo_detector.py 中使用 .lower() 进行查找
    if class_name.lower() not in existing_map:
        missing_classes.append((idx, class_name))

if missing_classes:
    print(f"⚠️  发现 {len(missing_classes)} 个类别缺少中文映射:\n")
    for idx, class_name in missing_classes:
        print(f"  {idx:3d}: {class_name}")
    
    print("\n💡 建议: 将这些类别添加到 EN_TO_CN_MAP 中")
else:
    print("✅ 所有类别都有中文映射！")

print("\n" + "=" * 60)
