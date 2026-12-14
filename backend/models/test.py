"""
食材识别 + 菜谱生成 服务端
- 加载 YOLOv8 ONNX 模型进行食材识别
- 调用大模型 API 生成菜谱
- Flask 提供 HTTP 接口，手机微信小程序通过局域网 WiFi 访问
"""
import os
import io
import json
import socket
import logging
import requests
import numpy as np
from PIL import Image
from flask import Flask, request, jsonify
from flask_cors import CORS
from ultralytics import YOLO

# ========== 配置区 ==========
# ONNX 模型路径（训练完成后自动生成在项目根目录）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ONNX_MODEL_PATH = os.path.join(BASE_DIR, "food_yolov8.onnx")

# 服务端口
SERVER_PORT = 5000

# 置信度阈值
CONF_THRESHOLD = 0.5

# 大模型 API 配置（支持 OpenAI 兼容接口，可对接国内大模型如通义千问/文心一言/DeepSeek等）
LLM_API_URL = "https://api.deepseek.com/v1/chat/completions"  # 替换为你的大模型 API 地址
LLM_API_KEY = "your-api-key-here"                               # 替换为你的 API Key
LLM_MODEL_NAME = "deepseek-chat"                                # 模型名称

# 如果不需要大模型，设为 False 则只返回识别结果
USE_LLM = True
# ============================

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # 允许跨域请求（微信小程序需要）

# 全局模型对象
model = None


def load_model():
    """加载 YOLOv8 ONNX 模型"""
    global model
    if not os.path.exists(ONNX_MODEL_PATH):
        logger.error(f"ONNX 模型文件不存在: {ONNX_MODEL_PATH}")
        logger.error("请先运行 train.py 训练模型")
        return False

    logger.info(f"正在加载模型: {ONNX_MODEL_PATH}")
    model = YOLO(ONNX_MODEL_PATH)
    logger.info("模型加载成功！")
    return True


def detect_ingredients(image_bytes):
    """
    使用 YOLOv8 模型识别食材
    返回识别到的食材列表及置信度
    """
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    results = model.predict(
        source=image,
        conf=CONF_THRESHOLD,
        verbose=False,
    )

    ingredients = []
    for result in results:
        if result.boxes is not None:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                cls_name = result.names[cls_id]
                # 将英文类名转为可读格式（下划线转空格）
                readable_name = cls_name.replace("_", " ")
                ingredients.append({
                    "name": readable_name,
                    "name_raw": cls_name,
                    "confidence": round(conf, 4),
                    "box": box.xyxy[0].tolist() if box.xyxy is not None else [],
                })

    # 去重（同一食材只保留最高置信度）
    seen = {}
    for item in ingredients:
        key = item["name_raw"]
        if key not in seen or item["confidence"] > seen[key]["confidence"]:
            seen[key] = item

    unique_ingredients = sorted(seen.values(), key=lambda x: x["confidence"], reverse=True)
    return unique_ingredients


def generate_recipe(ingredients_list):
    """
    调用大模型 API 根据识别到的食材生成菜谱
    """
    if not ingredients_list:
        return "未检测到食材，请重新拍照。"

    ingredient_names = [item["name"] for item in ingredients_list]
    ingredients_str = "、".join(ingredient_names)

    prompt = f"""你是一个专业的中餐厨师和营养搭配师。
用户拍照识别到了以下食材：{ingredients_str}

请根据这些食材，推荐 2-3 道可以制作的菜品，每道菜请包含：
1. 菜名
2. 所需食材（从识别的食材中选取，可补充常见调味料）
3. 详细做法步骤
4. 小贴士

请用清晰的中文回复，格式美观易读。"""

    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": LLM_MODEL_NAME,
        "messages": [
            {"role": "system", "content": "你是一个专业的中餐厨师，擅长根据食材推荐菜谱，给出详细的做法步骤。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 2000,
    }

    try:
        response = requests.post(LLM_API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        result = response.json()
        recipe = result["choices"][0]["message"]["content"]
        return recipe
    except requests.exceptions.RequestException as e:
        logger.error(f"大模型 API 调用失败: {e}")
        return f"菜谱生成失败（API错误: {e}），但已识别到食材: {ingredients_str}"
    except (KeyError, IndexError) as e:
        logger.error(f"大模型返回解析失败: {e}")
        return f"菜谱解析失败，但已识别到食材: {ingredients_str}"


# ==================== API 路由 ====================

@app.route("/predict", methods=["POST"])
def predict():
    """
    主要接口：上传图片 -> 识别食材 -> 生成菜谱
    微信小程序通过 POST 上传图片到此接口

    请求方式: multipart/form-data
    参数: file - 图片文件
    返回: JSON { ingredients, recipe }
    """
    if model is None:
        return jsonify({"error": "模型未加载，请检查模型文件"}), 500

    if "file" not in request.files:
        return jsonify({"error": "请上传图片文件 (字段名: file)"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "文件名为空"}), 400

    try:
        image_bytes = file.read()
        logger.info(f"收到图片: {file.filename}, 大小: {len(image_bytes)} bytes")

        # 1. 识别食材
        ingredients = detect_ingredients(image_bytes)
        logger.info(f"识别到 {len(ingredients)} 种食材: {[i['name'] for i in ingredients]}")

        # 2. 生成菜谱
        recipe = ""
        if USE_LLM and ingredients:
            recipe = generate_recipe(ingredients)
            logger.info("菜谱生成完成")

        # 3. 返回结果
        return jsonify({
            "code": 200,
            "message": "识别成功",
            "data": {
                "ingredients": ingredients,
                "ingredient_names": [i["name"] for i in ingredients],
                "recipe": recipe,
            }
        })

    except Exception as e:
        logger.error(f"处理失败: {e}")
        return jsonify({"error": f"处理失败: {str(e)}"}), 500


@app.route("/detect_only", methods=["POST"])
def detect_only():
    """
    仅识别食材，不生成菜谱
    请求方式: multipart/form-data
    参数: file - 图片文件
    """
    if model is None:
        return jsonify({"error": "模型未加载"}), 500

    if "file" not in request.files:
        return jsonify({"error": "请上传图片文件"}), 400

    try:
        image_bytes = request.files["file"].read()
        ingredients = detect_ingredients(image_bytes)

        return jsonify({
            "code": 200,
            "data": {
                "ingredients": ingredients,
                "count": len(ingredients),
            }
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/health", methods=["GET"])
def health():
    """健康检查接口"""
    return jsonify({
        "status": "ok",
        "model_loaded": model is not None,
    })


def get_local_ip():
    """获取本机局域网 IP 地址"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


if __name__ == "__main__":
    # 加载模型
    if not load_model():
        exit(1)

    local_ip = get_local_ip()
    print("\n" + "=" * 60)
    print("  食材识别 + 菜谱生成 服务已启动")
    print("=" * 60)
    print(f"  本机 IP: {local_ip}")
    print(f"  服务地址: http://{local_ip}:{SERVER_PORT}")
    print(f"  识别接口: http://{local_ip}:{SERVER_PORT}/predict")
    print(f"  仅识别:   http://{local_ip}:{SERVER_PORT}/detect_only")
    print(f"  健康检查: http://{local_ip}:{SERVER_PORT}/health")
    print("=" * 60)
    print("  手机微信小程序请连接同一 WiFi 后访问上述地址")
    print("=" * 60 + "\n")

    app.run(host="0.0.0.0", port=SERVER_PORT, debug=False)
