# -*- coding: utf-8 -*-
"""
后端接口测试脚本
用于快速验证各个API接口是否正常工作
"""

import requests
import json

# 后端服务地址
BASE_URL = "http://10.141.97.151:5000"

def test_health():
    """测试健康检查接口"""
    print("=" * 60)
    print("测试1: 健康检查接口")
    print("=" * 60)
    
    try:
        response = requests.get(f"{BASE_URL}/api/health")
        print(f"状态码: {response.status_code}")
        print(f"返回数据: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        print("✅ 健康检查通过\n")
        return True
    except Exception as e:
        print(f"❌ 健康检查失败: {e}\n")
        return False

def test_config():
    """测试配置获取接口"""
    print("=" * 60)
    print("测试2: 获取配置接口")
    print("=" * 60)
    
    try:
        response = requests.get(f"{BASE_URL}/api/config")
        print(f"状态码: {response.status_code}")
        data = response.json()
        if data['code'] == 200:
            print(f"食材类别: {data['data']['ingredient_categories']}")
            print(f"口味选项: {data['data']['taste_options']}")
            print(f"难度选项: {data['data']['difficulty_options']}")
            print("✅ 配置获取成功\n")
            return True
        else:
            print(f"❌ 配置获取失败: {data['message']}\n")
            return False
    except Exception as e:
        print(f"❌ 配置获取异常: {e}\n")
        return False

def test_text_parse():
    """测试文本解析接口"""
    print("=" * 60)
    print("测试3: 文本解析接口")
    print("=" * 60)
    
    try:
        payload = {
            "text": "番茄，鸡蛋，土豆",
            "mode": "ingredient"
        }
        response = requests.post(
            f"{BASE_URL}/api/parse_text",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        print(f"状态码: {response.status_code}")
        data = response.json()
        if data['code'] == 200:
            print(f"解析结果: {data['data']['ingredients']}")
            print("✅ 文本解析成功\n")
            return True
        else:
            print(f"❌ 文本解析失败: {data['message']}\n")
            return False
    except Exception as e:
        print(f"❌ 文本解析异常: {e}\n")
        return False

def test_recipe_generation():
    """测试菜谱生成接口"""
    print("=" * 60)
    print("测试4: 菜谱生成接口")
    print("=" * 60)
    
    try:
        payload = {
            "ingredients": ["番茄", "鸡蛋"],
            "preferences": {
                "taste": "不辣",
                "difficulty": "简单",
                "servings": 2
            }
        }
        response = requests.post(
            f"{BASE_URL}/api/generate_recipe",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=60
        )
        print(f"状态码: {response.status_code}")
        data = response.json()
        if data['code'] == 200:
            recipes = data['data'].get('recipes', [])
            print(f"生成菜谱数量: {len(recipes)}")
            print(f"数据来源: {data['data'].get('source', 'unknown')}")
            if recipes:
                print(f"第一道菜: {recipes[0].get('name', 'N/A')}")
            print("✅ 菜谱生成成功\n")
            return True
        else:
            print(f"❌ 菜谱生成失败: {data['message']}\n")
            return False
    except Exception as e:
        print(f"❌ 菜谱生成异常: {e}\n")
        return False

def main():
    """运行所有测试"""
    print("\n🚀 开始测试AI食谱后端接口\n")
    
    results = []
    results.append(("健康检查", test_health()))
    results.append(("配置获取", test_config()))
    results.append(("文本解析", test_text_parse()))
    results.append(("菜谱生成", test_recipe_generation()))
    
    # 统计结果
    print("=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")
    
    print(f"\n总计: {passed}/{total} 通过")
    print("=" * 60)
    
    if passed == total:
        print("\n🎉 所有测试通过！后端服务运行正常！")
    else:
        print(f"\n⚠️ 有 {total - passed} 个测试失败，请检查日志")

if __name__ == "__main__":
    main()
