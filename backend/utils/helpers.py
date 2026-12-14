# -*- coding: utf-8 -*-
"""
通用工具函数模块
封装接口统一响应格式、文件校验等公共逻辑
"""

from config.settings import Config


def success_response(data=None, message: str = '操作成功') -> dict:
    """
    构造统一的成功响应格式
    :param data: 返回的业务数据
    :param message: 提示信息
    :return: 标准化的成功响应字典
    """
    return {
        'code': 200,
        'message': message,
        'data': data or {}
    }


def error_response(message: str = '操作失败', code: int = 500, data=None) -> dict:
    """
    构造统一的错误响应格式
    :param message: 错误描述信息
    :param code: HTTP 状态码
    :param data: 附加的错误详情
    :return: 标准化的错误响应字典
    """
    return {
        'code': code,
        'message': message,
        'data': data or {}
    }


def allowed_file(filename: str) -> bool:
    """
    检查上传文件的后缀名是否在白名单内
    :param filename: 上传文件名
    :return: 文件后缀是否合法
    """
    return Config.is_allowed_file(filename)
