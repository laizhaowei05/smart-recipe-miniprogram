"""
模板菜谱生成测试脚本
用于测试当 LLM API 失败时，模板兜底是否能生成合理的菜谱
"""

from generation.recipe_generator import RecipeGenerator

print("=" * 60)
print("AI食谱小程序 - 模板菜谱生成测试")
print("=" * 60)

generator = RecipeGenerator()

# 测试用例1：有模板匹配的食材组合
print("\n【测试1】番茄 + 鸡蛋（应该有精确匹配）")
print("-" * 60)
result = generator._generate_by_template(['番茄', '鸡蛋'], {})
print(f"菜谱数量: {len(result['recipes'])}")
for i, recipe in enumerate(result['recipes'], 1):
    print(f"\n菜谱{i}: {recipe['name']}")
    print(f"  材料: {', '.join(recipe['ingredients'])}")
    print(f"  难度: {recipe['difficulty']}")

# 测试用例2：海鲜类（虾）
print("\n\n【测试2】虾（海鲜类，应该有专门模板）")
print("-" * 60)
result = generator._generate_by_template(['虾'], {})
print(f"菜谱数量: {len(result['recipes'])}")
for i, recipe in enumerate(result['recipes'], 1):
    print(f"\n菜谱{i}: {recipe['name']}")
    print(f"  材料: {', '.join(recipe['ingredients'])}")
    print(f"  提示: {recipe['tips']}")

# 测试用例3：未知食材（应该使用智能模板）
print("\n\n【测试3】未知食材（应该使用智能通用模板）")
print("-" * 60)
result = generator._generate_by_template(['奇异果', '榴莲'], {})
print(f"菜谱数量: {len(result['recipes'])}")
for i, recipe in enumerate(result['recipes'], 1):
    print(f"\n菜谱{i}: {recipe['name']}")
    print(f"  材料: {', '.join(recipe['ingredients'])}")
    print(f"  提示: {recipe['tips']}")

# 测试用例4：混合食材
print("\n\n【测试4】土豆 + 牛肉（应该有土豆相关模板）")
print("-" * 60)
result = generator._generate_by_template(['土豆', '牛肉'], {})
print(f"菜谱数量: {len(result['recipes'])}")
for i, recipe in enumerate(result['recipes'], 1):
    print(f"\n菜谱{i}: {recipe['name']}")
    print(f"  材料: {', '.join(recipe['ingredients'])}")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
