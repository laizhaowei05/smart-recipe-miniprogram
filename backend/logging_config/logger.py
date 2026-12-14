# -*- coding: utf-8 -*-
"""
日志配置模块
统一管理系统日志，同时输出到控制台和日志文件
支持按日期轮转、自动清理过期日志
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from config.settings import Config


def get_logger(name: str = 'ai_recipe') -> logging.Logger:
    """
    获取配置好的日志记录器
    - 同时输出到控制台和文件
    - 文件日志按大小轮转，单个文件最大 5MB，保留 3 个备份
    :param name: 日志记录器名称
    :return: 配置完成的 Logger 实例
    """
    logger = logging.getLogger(name)

    # 避免重复添加 Handler（多次调用 get_logger 时）
    if logger.handlers:
        return logger

    # 从配置中读取日志级别
    level = getattr(logging, Config.LOG_LEVEL.upper(), logging.INFO)
    logger.setLevel(level)

    # 日志格式：时间 | 级别 | 模块名 | 消息内容
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # ---------- 控制台 Handler ----------
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # ---------- 文件 Handler（按大小轮转）----------
    # 确保日志文件目录存在
    log_dir = os.path.dirname(Config.LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    file_handler = RotatingFileHandler(
        Config.LOG_FILE,
        maxBytes=5 * 1024 * 1024,   # 单个日志文件最大 5MB
        backupCount=3,               # 保留 3 个历史日志文件
        encoding='utf-8'
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
