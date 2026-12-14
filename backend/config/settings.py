# -*- coding: utf-8 -*-
"""
应用配置模块
集中管理所有配置项，包括模型路径、API密钥、服务参数等
配置项优先从 .env 环境变量文件读取，未配置时使用默认值
"""

import os
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()


class Config:
    """
    全局配置类
    统一管理应用运行所需的全部配置参数
    """

    # ==================== Flask 服务配置 ====================
    # 服务监听端口，默认 5000
    FLASK_PORT = int(os.getenv('FLASK_PORT', 5000))
    # 是否开启调试模式（生产环境应关闭）
    FLASK_DEBUG = os.getenv('FLASK_DEBUG', 'True') == 'True'
    # 允许上传的最大文件大小（字节），默认 10MB
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 10 * 1024 * 1024))

    # ==================== YOLO 模型配置 ====================
    # YOLO 模型权重文件路径，需根据实际训练结果修改
    YOLO_MODEL_PATH = os.getenv('YOLO_MODEL_PATH', 'models/best.pt')
    # 目标检测置信度阈值，低于此值的检测结果将被过滤
    YOLO_CONFIDENCE_THRESHOLD = float(os.getenv('YOLO_CONFIDENCE_THRESHOLD', 0.5))
    # NMS（非极大值抑制）IoU 阈值，用于去除重复检测框
    YOLO_NMS_IOU_THRESHOLD = float(os.getenv('YOLO_NMS_IOU_THRESHOLD', 0.45))
    # 模型推理输入图片尺寸
    YOLO_INPUT_SIZE = int(os.getenv('YOLO_INPUT_SIZE', 640))
    # 检测框最小面积（像素²），小于此值的框视为噪点/碎片误检而丢弃
    # 640x640 图上 1500 像素² 约占 0.37%，可滤掉背景小噪点，保留真实食材
    YOLO_MIN_BOX_AREA = int(os.getenv('YOLO_MIN_BOX_AREA', 1500))

    # ==================== 大语言模型 API 配置 ====================
    # 大模型 API 密钥（严禁硬编码，必须通过环境变量配置）
    LLM_API_KEY = os.getenv('LLM_API_KEY', '')
    # 大模型 API 请求地址
    LLM_API_URL = os.getenv('LLM_API_URL', 'https://api.openai.com/v1/chat/completions')
    # 使用的模型名称
    LLM_MODEL_NAME = os.getenv('LLM_MODEL_NAME', 'gpt-3.5-turbo')
    # API 请求超时时间（秒）
    LLM_TIMEOUT = int(os.getenv('LLM_TIMEOUT', 30))

    # ==================== 语音识别（ASR）配置 ====================
    # 腾讯云 SecretId
    TENCENT_ASR_SECRET_ID = os.getenv('TENCENT_ASR_SECRET_ID', '')
    # 腾讯云 SecretKey
    TENCENT_ASR_SECRET_KEY = os.getenv('TENCENT_ASR_SECRET_KEY', '')
    # 语音识别 API 地域
    TENCENT_ASR_REGION = os.getenv('TENCENT_ASR_REGION', 'ap-guangzhou')

    # ==================== 文件存储配置 ====================
    # 上传图片临时存储目录
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'uploads')
    # 允许上传的图片文件后缀
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'webp'}

    # ==================== 业务配置 ====================
    # 支持的食材类别列表（与 YOLO 模型训练类别对应）
    INGREDIENT_CATEGORIES = [
        '番茄', '鸡蛋', '土豆', '胡萝卜', '青椒',
        '洋葱', '黄瓜', '茄子', '西兰花', '鸡胸肉'
    ]
    # 支持的口味选项
    TASTE_OPTIONS = ['不辣', '微辣', '中辣', '重辣', '酸甜', '清淡']
    # 支持的难度等级
    DIFFICULTY_OPTIONS = ['简单', '中等', '困难']

    # ==================== 日志配置 ====================
    # 日志文件路径
    LOG_FILE = os.getenv('LOG_FILE', 'app.log')
    # 日志级别：DEBUG / INFO / WARNING / ERROR
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

    @classmethod
    def is_allowed_file(cls, filename: str) -> bool:
        """
        校验文件后缀是否在允许上传的范围内
        :param filename: 上传文件名
        :return: 是否允许上传
        """
        return '.' in filename and \
            filename.rsplit('.', 1)[1].lower() in cls.ALLOWED_EXTENSIONS
