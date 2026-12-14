# -*- coding: utf-8 -*-
"""
菜谱生成模块
对接大语言模型 API 生成结构化菜谱，API 不可用时使用规则模板兜底
图片、文字、语音三种输入共用同一套生成逻辑
"""

import json
import requests
from config.settings import Config
from logging_config.logger import get_logger

# 获取模块日志记录器
logger = get_logger('generation')


class RecipeGenerator:
    """
    菜谱生成器
    支持两种生成模式：
    1. 大模型 API 模式（优先）：调用 LLM 生成高质量结构化菜谱
    2. 规则模板模式（兜底）：API 不可用时使用预定义模板生成基础菜谱
    """

    # ==================== 统一 Prompt 模板 ====================
    # 图片/文字/语音三种输入共用此 Prompt，仅替换食材列表部分
    SYSTEM_PROMPT = """你是一个专业的中式菜谱生成助手。根据用户提供的食材信息，生成一份结构化的菜谱建议。

️ 重要规则（必须严格遵守）：
1. 【核心要求】生成的菜谱 MUST 使用用户提供的食材作为主要材料
2. 可以添加常见的调味料和辅料（如盐、油、蒜、姜等），但主料必须是用户提供的食材
3. 如果用户只提供了1-2种食材，可以推荐需要少量额外食材的菜品，但必须在 tips 中明确说明
4. 严禁生成与用户食材完全无关的菜谱

请严格按照以下 JSON 格式输出，不要包含任何其他文字说明：
{
    "recipes": [
        {
            "name": "菜名",
            "ingredients": ["材料1 用量", "材料2 用量"],
            "steps": ["步骤1", "步骤2", "步骤3"],
            "tips": "注意事项或小贴士，特别说明是否需要额外食材",
            "cooking_time": "预计烹饪时间",
            "difficulty": "简单/中等/困难",
            "total_calories": "约 350 kcal"
        }
    ]
}

要求：
1. 根据提供的食材推荐 1-3 道合适的菜品
2. 每道菜包含完整的材料清单（含用量）、详细步骤
3. 步骤要具体可操作，适合家庭烹饪
4. 在 tips 中说明是否需要额外购买其他食材
5. 为每道菜估算总热量（kcal），以"约 XXX kcal"格式填写在 total_calories 字段中，热量应基于食材用量合理估算"""

    def generate_recipe(self, ingredients: list, preferences: dict = None) -> dict:
        """
        根据食材列表和用户偏好生成菜谱
        :param ingredients: 食材名称列表，如 ['番茄', '鸡蛋', '土豆']
        :param preferences: 用户偏好配置（可选），支持字段:
                           - taste: 口味偏好
                           - difficulty: 难度要求
                           - servings: 用餐人数
                           - avoid: 忌口食材列表
        :return: 结构化的菜谱数据字典
        """
        if not ingredients:
            logger.warning('食材列表为空，无法生成菜谱')
            return {'recipes': [], 'source': 'empty'}

        # 合并用户偏好信息
        preferences = preferences or {}
        logger.info(f'开始生成菜谱，食材: {ingredients}，偏好: {preferences}')

        # 优先使用大模型 API 生成
        try:
            result = self._generate_by_llm(ingredients, preferences)
            if result and result.get('recipes'):
                result['source'] = 'llm'
                logger.info(f'大模型菜谱生成成功，共 {len(result["recipes"])} 道菜')
                return result
        except Exception as e:
            logger.warning(f'大模型 API 调用失败，降级使用模板生成: {str(e)}')

        # API 不可用时使用规则模板兜底
        result = self._generate_by_template(ingredients, preferences)
        result['source'] = 'template'
        logger.info(f'模板菜谱生成完成，共 {len(result.get("recipes", []))} 道菜')
        return result

    def generate_shopping_list(self, dish_name: str) -> dict:
        """
        根据菜品名称生成标准化采购清单
        适用于用户输入菜品名（如"番茄炒蛋"），系统返回所需全部食材
        :param dish_name: 菜品名称
        :return: 采购清单数据字典
        """
        logger.info(f'开始生成采购清单，菜品: {dish_name}')

        try:
            result = self._generate_shopping_list_by_llm(dish_name)
            if result:
                result['source'] = 'llm'
                logger.info('大模型采购清单生成成功')
                return result
        except Exception as e:
            logger.warning(f'大模型采购清单生成失败，使用模板兜底: {str(e)}')

        result = self._generate_shopping_list_by_template(dish_name)
        result['source'] = 'template'
        return result

    # ==================== 大模型 API 调用 ====================

    def _generate_by_llm(self, ingredients: list, preferences: dict) -> dict:
        """
        调用大语言模型 API 生成菜谱
        支持 OpenAI 格式和通义千问格式
        :param ingredients: 食材列表
        :param preferences: 用户偏好
        :return: 结构化菜谱字典，失败返回 None
        """
        if not Config.LLM_API_KEY:
            logger.warning('LLM API Key 未配置，跳过大模型生成')
            return None

        # 构建用户 Prompt，将食材和偏好信息拼接
        user_prompt = self._build_user_prompt(ingredients, preferences)

        try:
            # 判断是否为通义千问 API
            is_qwen = 'dashscope' in Config.LLM_API_URL
            
            if is_qwen:
                # 通义千问 API 格式
                headers = {
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {Config.LLM_API_KEY}'
                }
                payload = {
                    'model': Config.LLM_MODEL_NAME,
                    'input': {
                        'messages': [
                            {'role': 'system', 'content': self.SYSTEM_PROMPT},
                            {'role': 'user', 'content': user_prompt}
                        ]
                    },
                    'parameters': {
                        'temperature': 0.7,
                        'max_tokens': 2000
                    }
                }
            else:
                # OpenAI 兼容格式
                headers = {
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {Config.LLM_API_KEY}'
                }
                payload = {
                    'model': Config.LLM_MODEL_NAME,
                    'messages': [
                        {'role': 'system', 'content': self.SYSTEM_PROMPT},
                        {'role': 'user', 'content': user_prompt}
                    ],
                    'temperature': 0.7,
                    'max_tokens': 2000
                }

            # 发送请求（设置超时保护）
            response = requests.post(
                Config.LLM_API_URL,
                headers=headers,
                json=payload,
                timeout=Config.LLM_TIMEOUT
            )
            response.raise_for_status()

            # 解析 API 返回的 JSON
            result_data = response.json()
            
            # 根据 API 类型提取内容
            if is_qwen:
                # 通义千问返回格式
                content = result_data['output']['text']
            else:
                # OpenAI 格式
                content = result_data['choices'][0]['message']['content']

            # 从返回文本中提取 JSON（处理可能的 markdown 代码块包裹）
            recipe_json = self._extract_json(content)
            return recipe_json

        except requests.exceptions.Timeout:
            logger.error('大模型 API 请求超时')
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f'大模型 API 请求异常: {str(e)}')
            raise
        except (KeyError, json.JSONDecodeError) as e:
            logger.error(f'大模型返回内容解析失败: {str(e)}')
            raise

    def _generate_shopping_list_by_llm(self, dish_name: str) -> dict:
        """
        调用大模型生成采购清单
        支持 OpenAI 格式和通义千问格式
        :param dish_name: 菜品名称
        :return: 采购清单字典
        """
        if not Config.LLM_API_KEY:
            return None

        prompt = f"""请为菜品“{dish_name}”生成一份标准化的食材采购清单。
请按以下 JSON 格式输出：
{{
    "dish_name": "{dish_name}",
    "items": [
        {{"name": "食材名", "amount": "建议用量", "category": "蔬菜/肉类/调料/其他"}}
    ],
    "tips": "采购建议"
}}"""

        # 判断是否为通义千问 API
        is_qwen = 'dashscope' in Config.LLM_API_URL
        
        if is_qwen:
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {Config.LLM_API_KEY}'
            }
            payload = {
                'model': Config.LLM_MODEL_NAME,
                'input': {
                    'messages': [
                        {'role': 'system', 'content': '你是一个专业的食材采购清单生成助手。'},
                        {'role': 'user', 'content': prompt}
                    ]
                },
                'parameters': {
                    'temperature': 0.5,
                    'max_tokens': 1000
                }
            }
        else:
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {Config.LLM_API_KEY}'
            }
            payload = {
                'model': Config.LLM_MODEL_NAME,
                'messages': [
                    {'role': 'system', 'content': '你是一个专业的食材采购清单生成助手。'},
                    {'role': 'user', 'content': prompt}
                ],
                'temperature': 0.5,
                'max_tokens': 1000
            }

        response = requests.post(
            Config.LLM_API_URL,
            headers=headers,
            json=payload,
            timeout=Config.LLM_TIMEOUT
        )
        response.raise_for_status()

        result_data = response.json()
        
        # 根据 API 类型提取内容
        if is_qwen:
            content = result_data['output']['text']
        else:
            content = result_data['choices'][0]['message']['content']
        
        return self._extract_json(content)

    # ==================== Prompt 构建 ====================

    @staticmethod
    def _build_user_prompt(ingredients: list, preferences: dict) -> str:
        """
        根据食材列表和用户偏好构建发送给大模型的 Prompt
        :param ingredients: 食材名称列表
        :param preferences: 用户偏好字典
        :return: 拼接好的用户 Prompt 字符串
        """
        parts = [f'我现有的食材有：{", ".join(ingredients)}']
        
        # 强调必须使用这些食材
        parts.append('⚠️ 重要提示：请基于以上食材生成菜谱，主料必须是这些食材！')

        # 追加偏好条件
        if preferences.get('servings'):
            parts.append(f'用餐人数：{preferences["servings"]}人')
        if preferences.get('taste'):
            parts.append(f'口味偏好：{preferences["taste"]}')
        if preferences.get('difficulty'):
            parts.append(f'难度要求：{preferences["difficulty"]}')
        if preferences.get('avoid'):
            avoid_list = ', '.join(preferences['avoid'])
            parts.append(f'忌口食材：{avoid_list}')

        parts.append('请根据以上信息推荐合适的菜谱，输出 JSON 格式。')
        return '\n'.join(parts)

    # ==================== 规则模板兜底 ====================

    @staticmethod
    def _generate_by_template(ingredients: list, preferences: dict) -> dict:
        """
        基于预定义规则模板生成基础菜谱
        当大模型 API 不可用时作为降级方案使用
        内置常见食材组合的简易菜谱映射
        :param ingredients: 食材列表
        :param preferences: 用户偏好
        :return: 模板生成的菜谱字典
        """
        # 预定义的常见菜品模板映射
        template_map = {
            frozenset(['番茄', '鸡蛋']): {
                'name': '番茄炒蛋',
                'ingredients': ['番茄 2个', '鸡蛋 3个', '盐 适量', '糖 少许', '食用油 适量'],
                'steps': [
                    '番茄洗净切块，鸡蛋打散加少许盐搅匀',
                    '锅中热油，倒入蛋液炒至凝固盛出',
                    '锅中再加少许油，放入番茄块翻炒出汁',
                    '加入少许糖调味，倒回炒好的鸡蛋',
                    '翻炒均匀，加盐调味即可出锅'
                ],
                'tips': '番茄可以先用开水烫一下去皮，口感更好',
                'cooking_time': '15分钟',
                'difficulty': '简单',
                'total_calories': '约 200 kcal'
            },
            frozenset(['土豆', '青椒']): {
                'name': '青椒土豆丝',
                'ingredients': ['土豆 2个', '青椒 2个', '盐 适量', '食用油 适量', '蒜 2瓣'],
                'steps': [
                    '土豆去皮切丝，清水浸泡去除淀粉',
                    '青椒去籽切丝，蒜切末',
                    '锅中热油，爆香蒜末',
                    '放入土豆丝大火翻炒2分钟',
                    '加入青椒丝继续翻炒',
                    '加盐调味，炒至断生即可'
                ],
                'tips': '土豆丝切好后要泡水，炒出来更脆爽',
                'cooking_time': '10分钟',
                'difficulty': '简单',
                'total_calories': '约 180 kcal'
            },
            frozenset(['黄瓜', '鸡蛋']): {
                'name': '黄瓜炒蛋',
                'ingredients': ['黄瓜 1根', '鸡蛋 3个', '盐 适量', '食用油 适量'],
                'steps': [
                    '黄瓜洗净切片，鸡蛋打散',
                    '锅中热油，炒熟鸡蛋盛出',
                    '锅中加少许油，放入黄瓜片翻炒',
                    '倒回鸡蛋，加盐调味翻炒均匀'
                ],
                'tips': '黄瓜不宜炒太久，保持脆嫩口感',
                'cooking_time': '10分钟',
                'difficulty': '简单',
                'total_calories': '约 170 kcal'
            },
            frozenset(['茄子', '青椒']): {
                'name': '烧茄子',
                'ingredients': ['茄子 2根', '青椒 1个', '生抽 2勺', '蒜 3瓣', '食用油 适量'],
                'steps': [
                    '茄子洗净切滚刀块，青椒切块，蒜切末',
                    '锅中多放些油，将茄子煎至软盛出',
                    '锅留底油，爆香蒜末',
                    '放入茄子翻炒，加生抽调味',
                    '加入青椒块翻炒至断生即可'
                ],
                'tips': '茄子先煎后炒可以减少吸油量',
                'cooking_time': '20分钟',
                'difficulty': '中等',
                'total_calories': '约 250 kcal'
            },
            frozenset(['鸡胸肉', '西兰花']): {
                'name': '西兰花炒鸡胸肉',
                'ingredients': ['鸡胸肉 200g', '西兰花 1颗', '生抽 1勺', '盐 适量', '蒜 2瓣'],
                'steps': [
                    '鸡胸肉切丁，加生抽腌制10分钟',
                    '西兰花掰小朵，开水焯烫1分钟捞出',
                    '锅中热油，炒熟鸡丁盛出',
                    '锅中加油，爆香蒜末，放入西兰花翻炒',
                    '倒回鸡丁，加盐调味翻炒均匀'
                ],
                'tips': '鸡胸肉腌制后更嫩滑，西兰花不要焯太久',
                'cooking_time': '20分钟',
                'difficulty': '简单',
                'total_calories': '约 280 kcal'
            },
            # 海鲜类
            frozenset(['虾']): {
                'name': '清炒虾仁',
                'ingredients': ['虾 300g', '料酒 1勺', '盐 适量', '姜 3片', '葱 1根'],
                'steps': [
                    '虾去壳去虾线，洗净沥干',
                    '加入料酒、姜片腌制10分钟去腥',
                    '锅中热油，放入虾仁大火快炒',
                    '炒至虾仁变红卷曲，加盐调味',
                    '撒上葱花即可出锅'
                ],
                'tips': '虾仁要大火快炒，保持鲜嫩口感',
                'cooking_time': '15分钟',
                'difficulty': '简单',
                'total_calories': '约 200 kcal'
            },
            frozenset(['鱼']): {
                'name': '清蒸鱼',
                'ingredients': ['鱼 1条', '姜 5片', '葱 2根', '生抽 2勺', '料酒 1勺'],
                'steps': [
                    '鱼洗净，两面划几刀，抹上料酒和盐腌制10分钟',
                    '盘中铺姜片和葱段，放上鱼',
                    '水开后上锅蒸8-10分钟（根据鱼大小调整）',
                    '取出倒掉盘中汤汁，淋上生抽',
                    '撒上葱丝，浇上热油即可'
                ],
                'tips': '蒸鱼时间不宜过长，否则肉质会变老',
                'cooking_time': '20分钟',
                'difficulty': '中等',
                'total_calories': '约 250 kcal'
            },
            frozenset(['螃蟹']): {
                'name': '清蒸螃蟹',
                'ingredients': ['螃蟹 2只', '姜 5片', '醋 适量', '料酒 1勺'],
                'steps': [
                    '螃蟹刷洗干净，绑好蟹腿',
                    '锅中加水，放入姜片和料酒',
                    '水开后放入螃蟹，肚皮朝上',
                    '大火蒸15-20分钟至蟹壳变红',
                    '取出蘸姜醋汁食用'
                ],
                'tips': '蒸螃蟹时肚皮朝上，防止蟹黄流出',
                'cooking_time': '25分钟',
                'difficulty': '简单',
                'total_calories': '约 300 kcal'
            },
            # 单食材通用菜谱
            frozenset(['番茄']): {
                'name': '糖拌番茄',
                'ingredients': ['番茄 2个', '白糖 2勺'],
                'steps': [
                    '番茄洗净切片或切块',
                    '撒上白糖拌匀',
                    '放入冰箱冷藏10分钟口感更佳'
                ],
                'tips': '选择熟透的番茄，酸甜可口',
                'cooking_time': '10分钟',
                'difficulty': '简单',
                'total_calories': '约 90 kcal'
            },
            frozenset(['鸡蛋']): {
                'name': '水煮蛋',
                'ingredients': ['鸡蛋 3个', '水 适量'],
                'steps': [
                    '鸡蛋洗净放入锅中',
                    '加入冷水没过鸡蛋',
                    '大火煮开后转小火煮8分钟',
                    '捞出放入冷水中浸泡片刻，剥壳即可'
                ],
                'tips': '煮好后泡冷水更容易剥壳',
                'cooking_time': '15分钟',
                'difficulty': '简单',
                'total_calories': '约 210 kcal'
            },
            frozenset(['土豆']): {
                'name': '烤土豆',
                'ingredients': ['土豆 2个', '盐 适量', '黑胡椒 适量', '橄榄油 适量'],
                'steps': [
                    '土豆洗净切块',
                    '加入橄榄油、盐、黑胡椒拌匀',
                    '烤箱预热200度，烤25-30分钟至金黄',
                    '取出即可食用'
                ],
                'tips': '土豆块大小要均匀，保证受热一致',
                'cooking_time': '40分钟',
                'difficulty': '简单',
                'total_calories': '约 300 kcal'
            }
        }

        # 根据输入的食材匹配模板
        ingredient_set = set(ingredients)
        matched_recipes = []

        for key, recipe in template_map.items():
            # 食材交集不为空则匹配成功
            if key & ingredient_set:
                matched_recipes.append(recipe)

        # 未匹配到任何模板时，生成智能提示
        if not matched_recipes:
            # 根据食材类型生成更合适的菜谱名称
            first_ingredient = ingredients[0]
            
            # 判断食材类型
            seafood_keywords = ['虾', '鱼', '螃蟹', '龙虾', '牡蛎', '扇贝', '田螺']
            meat_keywords = ['猪肉', '牛肉', '羊肉', '鸡肉', '鸭肉', '排骨', '五花肉']
            veggie_keywords = ['番茄', '土豆', '胡萝卜', '黄瓜', '茄子', '白菜', '菠菜']
            
            if any(keyword in first_ingredient for keyword in seafood_keywords):
                dish_name = f'清蒸{first_ingredient}'
                tips = f'{first_ingredient}适合清蒸或红烧，保持原汁原味'
            elif any(keyword in first_ingredient for keyword in meat_keywords):
                dish_name = f'红烧{first_ingredient}'
                tips = f'{first_ingredient}适合红烧或炒制，注意火候控制'
            elif any(keyword in first_ingredient for keyword in veggie_keywords):
                dish_name = f'清炒{first_ingredient}'
                tips = f'{first_ingredient}适合清炒或凉拌，保留营养成分'
            else:
                dish_name = f'{first_ingredient}家常做法'
                tips = f'建议搭配其他食材一起烹饪，口感更佳'
            
            matched_recipes.append({
                'name': dish_name,
                'ingredients': [f'{item} 适量' for item in ingredients],
                'steps': [
                    f'将{first_ingredient}清洗干净，切成合适大小',
                    '根据食材特性选择合适的烹饪方式（炒/蒸/煮）',
                    '加入适量调味料，烹饪至熟即可',
                    '装盘后可根据喜好撒上葱花或香菜点缀'
                ],
                'tips': tips,
                'cooking_time': '约20分钟',
                'difficulty': '简单',
                'total_calories': '约 200 kcal'
            })

        return {'recipes': matched_recipes}

    @staticmethod
    def _generate_shopping_list_by_template(dish_name: str) -> dict:
        """
        模板方式生成采购清单（兜底方案）
        :param dish_name: 菜品名称
        :return: 采购清单字典
        """
        return {
            'dish_name': dish_name,
            'items': [
                {'name': '请根据菜品查询具体食材', 'amount': '-', 'category': '其他'}
            ],
            'tips': f'请搜索"{dish_name}"的做法获取详细食材清单'
        }

    # ==================== JSON 解析工具 ====================

    @staticmethod
    def _extract_json(text: str) -> dict:
        """
        从大模型返回的文本中提取 JSON 内容
        处理可能的 markdown 代码块包裹（```json ... ```）
        :param text: 大模型返回的原始文本
        :return: 解析后的字典
        """
        # 尝试直接解析
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 尝试提取 markdown 代码块中的 JSON
        if '```json' in text:
            start = text.index('```json') + 7
            end = text.index('```', start)
            return json.loads(text[start:end].strip())
        elif '```' in text:
            start = text.index('```') + 3
            end = text.index('```', start)
            return json.loads(text[start:end].strip())

        # 尝试找到第一个 { 和最后一个 } 之间的内容
        start = text.index('{')
        end = text.rindex('}') + 1
        return json.loads(text[start:end])
