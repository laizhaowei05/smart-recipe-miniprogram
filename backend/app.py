# -*- coding: utf-8 -*-
"""
Flask 主应用模块
定义全部 API 路由，协调各业务模块完成请求处理
路由覆盖：图片检测、文本解析、语音识别、菜谱生成、采购清单生成
"""

import os
import uuid
from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename

# ==================== 导入业务模块 ====================
from config.settings import Config
from logging_config.logger import get_logger
from detection.yolo_detector import YOLODetector
from generation.recipe_generator import RecipeGenerator
from asr.voice_recognizer import VoiceRecognizer
from text_processing.text_parser import TextParser
from utils.helpers import success_response, error_response, allowed_file

# ==================== 初始化 ====================
# 创建 Flask 应用实例
app = Flask(__name__)
# 加载配置
app.config.from_object(Config)
# 设置文件上传存储目录
app.config['UPLOAD_FOLDER'] = Config.UPLOAD_FOLDER

# 创建上传目录（不存在时自动创建）
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

# 初始化日志记录器
logger = get_logger('app')

# 初始化各业务模块（全局单例，避免重复加载模型）
yolo_detector = YOLODetector()
recipe_generator = RecipeGenerator()
voice_recognizer = VoiceRecognizer()
text_parser = TextParser()


# ==================== 跨域支持（CORS）====================
@app.after_request
def add_cors_headers(response):
    """
    为所有响应添加 CORS 头，允许小程序跨域访问
    局域网自测模式下允许所有来源
    """
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    return response


# ==================== 健康检查接口 ====================
@app.route('/api/health', methods=['GET'])
def health_check():
    """
    服务健康检查接口
    用于前端确认后端服务是否正常运行
    :return: 服务状态信息
    """
    return jsonify(success_response(
        data={'status': 'running', 'version': '1.0.0'},
        message='AI食谱后端服务运行中'
    ))


# ==================== 图片识别接口 ====================
@app.route('/api/detect', methods=['POST'])
def detect_ingredients():
    """
    图片食材识别接口
    接收前端上传的图片，调用 YOLO 模型进行目标检测
    返回检测到的食材列表（名称、置信度、检测框坐标）

    请求格式: multipart/form-data
    参数: image - 图片文件

    返回格式:
    {
        "code": 200,
        "message": "识别成功",
        "data": {
            "ingredients": [
                {"ingredient": "番茄", "confidence": 0.95, "bbox": [x1,y1,x2,y2]}
            ]
        }
    }
    """
    logger.info('===== 收到图片识别请求 =====')

    # 校验请求中是否包含文件
    if 'image' not in request.files:
        logger.warning('请求中未找到图片文件')
        return jsonify(error_response('未找到上传的图片', 400)), 400

    file = request.files['image']

    # 校验文件名是否为空
    if file.filename == '':
        logger.warning('上传的文件名为空')
        return jsonify(error_response('文件名为空', 400)), 400

    # 校验文件后缀是否合法
    if not allowed_file(file.filename):
        logger.warning(f'不支持的文件格式: {file.filename}')
        return jsonify(error_response('不支持的图片格式，请上传 JPG/PNG/BMP/WEBP', 400)), 400

    try:
        # 生成唯一文件名，避免文件名冲突
        filename = secure_filename(file.filename)
        unique_name = f'{uuid.uuid4().hex}_{filename}'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)

        # 保存上传文件到本地
        file.save(filepath)
        logger.info(f'图片已保存: {filepath}')

        # 调用 YOLO 检测器执行目标检测
        detections = yolo_detector.detect(filepath)

        # 保留上传图供问题排查（复制到 debug_uploads，原始临时文件可删）
        try:
            debug_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'debug_uploads')
            os.makedirs(debug_dir, exist_ok=True)
            import shutil
            shutil.copy2(filepath, os.path.join(debug_dir, unique_name))
        except Exception as e:
            logger.warning(f'调试图保留失败: {str(e)}')

        # 清理临时文件（检测完成后删除）
        try:
            os.remove(filepath)
            logger.info(f'临时文件已清理: {filepath}')
        except OSError as e:
            logger.warning(f'临时文件清理失败: {str(e)}')

        if not detections:
            logger.warning('未检测到任何食材')
            return jsonify(success_response(
                data={'ingredients': []},
                message='未检测到食材，请更换图片或尝试文字输入'
            ))

        logger.info(f'检测完成，识别到 {len(detections)} 个食材')
        return jsonify(success_response(
            data={'ingredients': detections},
            message=f'识别成功，共检测到 {len(detections)} 种食材'
        ))

    except Exception as e:
        logger.error(f'图片识别异常: {str(e)}')
        return jsonify(error_response(f'识别过程出错: {str(e)}', 500)), 500


# ==================== 文本输入解析接口 ====================
@app.route('/api/parse_text', methods=['POST'])
def parse_text():
    """
    文本解析接口
    接收用户手动输入的食材文本，解析为结构化食材列表
    支持逗号分隔、自然语言等多种输入格式

    请求格式: application/json
    参数:
    {
        "text": "番茄，鸡蛋，土豆",
        "mode": "ingredient"  // ingredient=我有什么食材, dish=我想吃什么菜
    }

    返回格式:
    {
        "code": 200,
        "data": {
            "ingredients": ["番茄", "鸡蛋", "土豆"]
        }
    }
    """
    logger.info('===== 收到文本解析请求 =====')

    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify(error_response('缺少文本内容', 400)), 400

    text = data['text'].strip()
    mode = data.get('mode', 'ingredient')  # 默认食材模式

    if not text:
        return jsonify(error_response('输入文本为空', 400)), 400

    logger.info(f'解析模式: {mode}，文本: {text}')

    try:
        if mode == 'dish':
            # 菜品模式：提取菜品名称
            dish_name = text_parser.parse_dish_name(text)
            return jsonify(success_response(
                data={'dish_name': dish_name},
                message='菜品名称提取成功'
            ))
        else:
            # 食材模式：解析食材列表
            ingredients = text_parser.parse_ingredients(text)
            return jsonify(success_response(
                data={'ingredients': ingredients},
                message=f'解析完成，共识别 {len(ingredients)} 种食材'
            ))

    except Exception as e:
        logger.error(f'文本解析异常: {str(e)}')
        return jsonify(error_response(f'文本解析失败: {str(e)}', 500)), 500


# ==================== 语音识别接口 ====================
@app.route('/api/voice_recognize', methods=['POST'])
def voice_recognize():
    """
    语音识别接口
    接收前端上传的语音文件，调用 ASR 服务转为文字
    同时解析文字内容提取食材信息

    请求格式: multipart/form-data
    参数:
    - audio: 语音文件
    - format: 音频格式（默认 wav）

    返回格式:
    {
        "code": 200,
        "data": {
            "text": "识别出的文字内容",
            "ingredients": ["番茄", "鸡蛋"]
        }
    }
    """
    logger.info('===== 收到语音识别请求 =====')

    # 校验是否包含音频文件
    if 'audio' not in request.files:
        logger.error('请求中未找到 audio 字段')
        return jsonify(error_response('未找到语音文件', 400)), 400

    audio_file = request.files['audio']
    audio_format = request.form.get('format', 'wav')
    
    logger.info(f'音频文件名: {audio_file.filename}, 格式参数: {audio_format}')

    if audio_file.filename == '':
        logger.error('音频文件名为空')
        return jsonify(error_response('语音文件为空', 400)), 400

    try:
        # 读取音频二进制数据
        audio_data = audio_file.read()
        logger.info(f'语音数据大小: {len(audio_data)} 字节，格式: {audio_format}')
        
        # 检查音频数据是否为空
        if len(audio_data) == 0:
            logger.error('音频数据为空')
            return jsonify(error_response('音频数据为空', 400)), 400

        # 调用语音识别服务
        text = voice_recognizer.recognize(audio_data, audio_format)
        
        logger.info(f'语音识别结果: "{text}" (长度: {len(text)})')

        if not text:
            return jsonify(success_response(
                data={'text': '', 'ingredients': []},
                message='语音识别未返回结果，请重试或手动输入'
            ))

        # 识别成功后，解析文本提取食材
        ingredients = text_parser.parse_ingredients(text)
        logger.info(f'解析出的食材: {ingredients}')

        return jsonify(success_response(
            data={'text': text, 'ingredients': ingredients},
            message='语音识别成功'
        ))

    except Exception as e:
        logger.error(f'语音识别异常: {str(e)}')
        import traceback
        logger.error(traceback.format_exc())
        return jsonify(error_response(f'语音识别失败: {str(e)}', 500)), 500


# ==================== 菜谱生成接口 ====================
@app.route('/api/generate_recipe', methods=['POST'])
def generate_recipe():
    """
    菜谱生成接口
    根据食材列表和用户偏好，调用大模型生成结构化菜谱
    图片/文字/语音三种输入方式最终都调用此接口

    请求格式: application/json
    参数:
    {
        "ingredients": ["番茄", "鸡蛋", "土豆"],
        "preferences": {
            "taste": "不辣",
            "difficulty": "简单",
            "servings": 2,
            "avoid": ["青椒"]
        }
    }

    返回格式:
    {
        "code": 200,
        "data": {
            "recipes": [...],
            "source": "llm"
        }
    }
    """
    logger.info('===== 收到菜谱生成请求 =====')

    data = request.get_json()
    if not data or 'ingredients' not in data:
        return jsonify(error_response('缺少食材列表', 400)), 400

    ingredients = data['ingredients']
    preferences = data.get('preferences', {})

    if not ingredients:
        return jsonify(error_response('食材列表为空，请先录入食材', 400)), 400

    logger.info(f'食材: {ingredients}，偏好: {preferences}')

    try:
        # 调用菜谱生成器
        result = recipe_generator.generate_recipe(ingredients, preferences)

        return jsonify(success_response(
            data=result,
            message='菜谱生成成功'
        ))

    except Exception as e:
        logger.error(f'菜谱生成异常: {str(e)}')
        return jsonify(error_response(f'菜谱生成失败: {str(e)}', 500)), 500


# ==================== 采购清单生成接口 ====================
@app.route('/api/generate_shopping_list', methods=['POST'])
def generate_shopping_list():
    """
    采购清单生成接口
    根据菜品名称生成标准化的食材采购清单

    请求格式: application/json
    参数:
    {
        "dish_name": "番茄炒蛋"
    }
    """
    logger.info('===== 收到采购清单生成请求 =====')

    data = request.get_json()
    if not data or 'dish_name' not in data:
        return jsonify(error_response('缺少菜品名称', 400)), 400

    dish_name = data['dish_name'].strip()
    if not dish_name:
        return jsonify(error_response('菜品名称为空', 400)), 400

    try:
        result = recipe_generator.generate_shopping_list(dish_name)
        return jsonify(success_response(
            data=result,
            message='采购清单生成成功'
        ))

    except Exception as e:
        logger.error(f'采购清单生成异常: {str(e)}')
        return jsonify(error_response(f'采购清单生成失败: {str(e)}', 500)), 500


# ==================== 获取配置信息接口 ====================
@app.route('/api/config', methods=['GET'])
def get_config():
    """
    获取前端所需的配置信息（食材类别、口味选项等）
    用于前端页面初始化下拉选项、标签等
    """
    return jsonify(success_response(data={
        'ingredient_categories': Config.INGREDIENT_CATEGORIES,
        'taste_options': Config.TASTE_OPTIONS,
        'difficulty_options': Config.DIFFICULTY_OPTIONS
    }))


# ==================== 全局异常处理 ====================
@app.errorhandler(404)
def not_found(error):
    """处理 404 未找到路由的请求"""
    return jsonify(error_response('接口不存在', 404)), 404


@app.errorhandler(413)
def request_entity_too_large(error):
    """处理上传文件超过大小限制的请求"""
    return jsonify(error_response('上传文件过大，请压缩后重试', 413)), 413


@app.errorhandler(500)
def internal_error(error):
    """处理服务器内部错误"""
    logger.error(f'服务器内部错误: {str(error)}')
    return jsonify(error_response('服务器内部错误', 500)), 500


# ==================== 启动入口 ====================
if __name__ == '__main__':
    logger.info('=' * 50)
    logger.info('AI食谱后端服务启动中...')
    logger.info(f'监听端口: {Config.FLASK_PORT}')
    logger.info(f'调试模式: {Config.FLASK_DEBUG}')
    logger.info(f'YOLO模型路径: {Config.YOLO_MODEL_PATH}')
    logger.info('=' * 50)

    # 启动 Flask 开发服务器
    # host='0.0.0.0' 允许局域网内其他设备（手机）访问
    app.run(
        host='0.0.0.0',
        port=Config.FLASK_PORT,
        debug=Config.FLASK_DEBUG
    )
