"""
菜谱生成调试脚本
用于查看 LLM API 的完整请求和响应
"""

from generation.recipe_generator import RecipeGenerator
from config.settings import Config

print("=" * 60)
print("AI食谱小程序 - 菜谱生成调试")
print("=" * 60)

generator = RecipeGenerator()

# 测试用例
test_ingredients = ['番茄', '鸡蛋']
test_preferences = {
    'servings': 2,
    'taste': '不辣',
    'difficulty': '简单'
}

print(f"\n测试食材: {test_ingredients}")
print(f"用户偏好: {test_preferences}")
print("\n" + "-" * 60)

try:
    result = generator.generate_recipe(test_ingredients, test_preferences)
    
    print(f"\n✅ 生成成功！")
    print(f"数据来源: {result.get('source', 'unknown')}")
    print(f"菜谱数量: {len(result.get('recipes', []))}")
    
    for i, recipe in enumerate(result.get('recipes', []), 1):
        print(f"\n【菜谱 {i}】{recipe.get('name', '未知')}")
        print(f"  材料: {', '.join(recipe.get('ingredients', []))}")
        print(f"  步骤数: {len(recipe.get('steps', []))}")
        print(f"  提示: {recipe.get('tips', '')}")
        
except Exception as e:
    print(f"\n❌ 生成失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
