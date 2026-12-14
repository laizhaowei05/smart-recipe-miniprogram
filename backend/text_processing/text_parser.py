# -*- coding: utf-8 -*-
"""
文本处理模块
负责文本清洗、食材名称拆分、内容结构化
将用户输入的自然语言文本转换为标准化的食材列表
"""

import re
from config.settings import Config
from logging_config.logger import get_logger

# 获取模块日志记录器
logger = get_logger('text_processing')


class TextParser:
    """
    文本解析器
    处理用户通过文字输入或语音识别得到的原始文本
    执行清洗、分词、食材匹配等操作
    """

    # 常见分隔符正则（逗号、顿号、空格、换行、"和"字等）
    SEPARATOR_PATTERN = re.compile(r'[，,、。\n\r\s]+|和|还有|以及|另|加之')

    def parse_ingredients(self, text: str) -> list:
        """
        解析用户输入的文本，提取食材列表
        支持多种输入格式：
        - 逗号分隔："番茄，鸡蛋，土豆"
        - 自然语言："我家里有番茄和鸡蛋"
        - 逐行输入：每行一个食材
        :param text: 用户输入的原始文本
        :return: 解析后的食材名称列表
        """
        if not text or not text.strip():
            logger.warning('输入文本为空')
            return []

        logger.info(f'开始解析文本: {text}')

        # 第一步：文本清洗
        cleaned = self._clean_text(text)

        # 第二步：尝试按分隔符拆分
        parts = self._split_text(cleaned)

        # 第三步：匹配已知食材类别
        ingredients = self._match_ingredients(parts)

        logger.info(f'文本解析完成，识别到食材: {ingredients}')
        return ingredients

    def parse_dish_name(self, text: str) -> str:
        """
        从文本中提取菜品名称（用于"我想吃什么菜"模式）
        :param text: 用户输入文本
        :return: 提取的菜品名称
        """
        cleaned = self._clean_text(text)
        # 去除常见前缀词
        prefixes = ['我想吃', '我想做', '帮我做', '帮我查', '做', '吃', '想做', '想吃']
        for prefix in prefixes:
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix):]
                break

        # 去除常见后缀词
        suffixes = ['的做法', '怎么做', '怎么炒', '怎么煮', '怎么蒸', '怎么炖', '食谱', '菜谱']
        for suffix in suffixes:
            if cleaned.endswith(suffix):
                cleaned = cleaned[:-len(suffix)]
                break

        result = cleaned.strip()
        logger.info(f'提取菜品名称: {result}')
        return result

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        文本清洗：去除多余空白、特殊字符、语气词等
        :param text: 原始文本
        :return: 清洗后的文本
        """
        # 去除首尾空白
        text = text.strip()
        # 将多个连续空白字符替换为单个空格
        text = re.sub(r'\s+', ' ', text)
        # 去除常见语气词和无关词
        noise_words = ['嗯', '啊', '呢', '吧', '呀', '嘛', '哦', '好的', '那个', '这个',
                       '就是', '然后', '比如说', '比如说那个']
        for word in noise_words:
            text = text.replace(word, '')
        # 再次清理因删除产生的多余空格
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _split_text(self, text: str) -> list:
        """
        按分隔符拆分文本为多个片段
        :param text: 清洗后的文本
        :return: 拆分后的文本片段列表
        """
        # 使用预定义的分隔符正则拆分
        parts = self.SEPARATOR_PATTERN.split(text)
        # 过滤空字符串
        parts = [p.strip() for p in parts if p.strip()]
        return parts

    def _match_ingredients(self, parts: list) -> list:
        """
        将拆分后的文本片段与已知食材类别进行匹配
        支持精确匹配和模糊包含匹配
        :param parts: 文本片段列表
        :return: 匹配到的食材名称列表
        """
        matched = []
        known_categories = Config.INGREDIENT_CATEGORIES

        for part in parts:
            part_lower = part.lower().strip()

            # 精确匹配：片段完全等于某个食材类别
            if part_lower in known_categories:
                matched.append(part_lower)
                continue

            # 包含匹配：片段中包含某个食材名称
            found = False
            for category in known_categories:
                if category in part_lower or part_lower in category:
                    matched.append(category)
                    found = True
                    break

            # 未匹配到已知类别时，保留原始文本（可能是模型未覆盖的食材）
            if not found and part_lower:
                matched.append(part_lower)

        # 去重
        return list(dict.fromkeys(matched))
