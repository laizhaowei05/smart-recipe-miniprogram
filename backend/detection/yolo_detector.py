# -*- coding: utf-8 -*-
"""
YOLO 目标检测模块
封装 YOLOv8 模型的加载、推理、结果后处理逻辑
支持食材/菜品的目标检测，输出标准化的检测结果
支持 .pt 和 .onnx 两种模型格式
"""

import os
import numpy as np
from ultralytics import YOLO
from config.settings import Config
from logging_config.logger import get_logger

# 获取模块日志记录器
logger = get_logger('detection')


class YOLODetector:
    """
    YOLO 目标检测器
    负责模型加载、图片推理、结果过滤和格式化输出
    """

    def __init__(self):
        """
        初始化检测器：加载 YOLO 模型权重
        模型在首次实例化时加载到内存，后续推理复用同一模型实例
        """
        self.model = None
        # 模型真实的类别名映射表 {class_id: 类名}
        # ONNX 导出时常丢失类别元数据（model.names 为 None），需要单独补全
        self.class_names = {}
        self.is_onnx = False
        self._load_model()
        # 加载后尝试补全类名表（解决 ONNX model.names=None 问题）
        self._load_class_names()

    def _load_model(self):
        """
        从配置文件指定的路径加载 YOLO 模型
        自动识别模型格式(.pt 或 .onnx)并采用对应加载方式
        加载失败时记录错误日志，但不抛出异常（允许后续降级处理）
        """
        model_path = Config.YOLO_MODEL_PATH
        try:
            if not os.path.exists(model_path):
                logger.warning(
                    f'模型文件不存在: {model_path}，请在配置中设置正确的模型路径'
                )
                return

            # 根据文件扩展名判断模型格式
            file_ext = os.path.splitext(model_path)[1].lower()
            
            if file_ext == '.onnx':
                logger.info(f'检测到 ONNX 模型格式: {model_path}')
                # 加载 ONNX 模型（ONNX 默认使用 CPU，无需额外设置）
                self.model = YOLO(model_path, task='detect')
                self.is_onnx = True  # 标记为 ONNX 模型
                logger.info(f'ONNX 模型加载成功（CPU模式）: {model_path}')
            elif file_ext in ['.pt', '.pth']:
                logger.info(f'检测到 PyTorch 模型格式: {model_path}')
                # 加载 PyTorch 模型
                self.model = YOLO(model_path)
                logger.info(f'PyTorch 模型加载成功: {model_path}')
            else:
                logger.warning(f'未知的模型格式: {file_ext}，尝试使用默认方式加载')
                self.model = YOLO(model_path)
                logger.info(f'模型加载成功: {model_path}')

        except Exception as e:
            logger.error(f'YOLO 模型加载失败: {str(e)}')
            self.model = None

    def _load_class_names(self):
        """
        补全模型真实的类别名映射表 {class_id: 类名}
        关键背景：ONNX 模型导出后，model.names 常为 None（丢失类别元数据），
        如果此时用"写死的类别表"按 class_id 取名，会因顺序不一致把多种不同食材
        映射成同一个名字，再被去重，最终只剩置信度最高的那一种。

        取名优先级：
        1. model.names（.pt 模型通常完整）
        2. ONNX 文件元数据 metadata_props['names']（导出时记录的真实类别顺序）
        3. 推理时结果对象 result.names（运行时再补，见 _resolve_name）
        """
        if self.model is None:
            return

        try:
            names = getattr(self.model, 'names', None)
            if isinstance(names, dict) and names:
                self.class_names = {int(k): v for k, v in names.items()}
                logger.info(f'从 model.names 读取到 {len(self.class_names)} 个类别')
                return
        except Exception:
            pass

        # ONNX 模型：model.names 为 None，直接解析文件元数据
        if self.is_onnx:
            try:
                import onnx
                model_path = Config.YOLO_MODEL_PATH
                m = onnx.load(model_path)
                props = {p.key: p.value for p in m.metadata_props}
                raw = props.get('names')
                if raw:
                    # 形如 "{0: 'Apple', 1: 'Avocado', ...}"，用 eval 安全解析
                    parsed = eval(raw, {'__builtins__': {}}, {})
                    self.class_names = {int(k): v for k, v in parsed.items()}
                    logger.info(f'从 ONNX 元数据解析到 {len(self.class_names)} 个类别')
                    return
            except Exception as e:
                logger.warning(f'解析 ONNX 元数据失败，将在推理时从结果对象补全: {e}')

        logger.warning('未能从模型读取类别名，将在首次推理时从结果对象补全')

    def _resolve_name(self, result, class_id: int) -> str:
        """
        解析单个 class_id 对应的食材类名
        优先级：结果对象 result.names（最准确）> 初始化时缓存的 class_names > unknown
        """
        try:
            names = getattr(result, 'names', None)
            if isinstance(names, dict) and names:
                return names.get(class_id) or names.get(str(class_id)) or f'unknown_{class_id}'
        except Exception:
            pass
        return self.class_names.get(class_id, f'unknown_{class_id}')

    def detect(self, image_path: str) -> list:
        """
        对指定图片执行目标检测，返回标准化的检测结果列表
        :param image_path: 待检测图片的本地文件路径
        :return: 检测结果列表，每项包含:
                 - ingredient: 食材名称（字符串）
                 - confidence: 置信度（0~1 浮点数）
                 - bbox: 检测框坐标 [x1, y1, x2, y2]
        """
        # 模型未加载时返回空列表
        if self.model is None:
            logger.error('模型未加载，无法执行检测')
            return []

        try:
            logger.info(f'开始检测图片: {image_path}')

            # ===== 第一步：整图检测 =====
            results = self.model(
                image_path,
                conf=Config.YOLO_CONFIDENCE_THRESHOLD,
                iou=Config.YOLO_NMS_IOU_THRESHOLD,
                imgsz=Config.YOLO_INPUT_SIZE,
                verbose=False,
                device='cpu'
            )
            detections = self._parse_results(results)

            # ===== 第二步：切块检测（补漏） =====
            # 触发条件：整图检出种类少，或检测框过大（说明模型在"猜整图"而非定位局部食材）
            # 切块后每块只有少量食材，模型能更准确地识别
            need_tiling = False
            if len(detections) <= 1:
                need_tiling = True
                logger.info(f'整图仅检出 {len(detections)} 种，触发切块补漏')
            elif detections:
                # 检查最大框面积占比：如果最大框超过全图面积的60%，说明模型在整图猜测
                try:
                    from PIL import Image
                    img_w, img_h = Image.open(image_path).size
                    img_area = img_w * img_h
                    max_box_ratio = max(
                        max(0, d['bbox'][2] - d['bbox'][0]) * max(0, d['bbox'][3] - d['bbox'][1])
                        for d in detections
                    ) / img_area
                    if max_box_ratio > 0.6:
                        need_tiling = True
                        logger.info(f'最大框占全图{max_box_ratio:.0%}，模型可能在整图猜测，触发切块补漏')
                except Exception:
                    pass

            if need_tiling:
                tiling_dets = self._detect_by_tiling(image_path)
                if tiling_dets:
                    # 比较整图与切块结果的质量来决定是否采用切块结果
                    # 整图结果是"全图猜测"时（框占比大）不可信，应优先采用切块结果
                    whole_avg_conf = (sum(d['confidence'] for d in detections) / len(detections)) if detections else 0
                    tiling_avg_conf = sum(d['confidence'] for d in tiling_dets) / len(tiling_dets)
                    logger.info(f'整图平均置信度{whole_avg_conf:.3f}，切块平均置信度{tiling_avg_conf:.3f}')

                    # 采用切块结果的条件：种类更多，或种类相同但切块置信度更高（说明定位更准）
                    if len(tiling_dets) > len(detections):
                        logger.info(f'切块检测发现更多食材: {len(tiling_dets)}种 vs 整图{len(detections)}种')
                        detections = tiling_dets
                    elif len(tiling_dets) == len(detections) and tiling_avg_conf > whole_avg_conf:
                        logger.info(f'切块检测置信度更高，采用切块结果替代整图猜测')
                        detections = tiling_dets

            logger.info(f'检测完成，共识别到 {len(detections)} 个目标')
            return detections

        except Exception as e:
            logger.error(f'目标检测执行异常: {str(e)}')
            return []

    def _detect_by_tiling(self, image_path: str) -> list:
        """
        切块检测：将图片切成网格，每块单独送模型检测，再把坐标映射回原图后合并去重。
        解决"多食材同框时模型只能猜出1种"的问题。

        :param image_path: 待检测图片路径
        :return: 合并去重后的检测结果列表
        """
        from PIL import Image

        try:
            img = Image.open(image_path).convert('RGB')
        except Exception as e:
            logger.warning(f'切块检测：无法读取图片 {e}')
            return []

        W, H = img.size
        # 动态计算切块数：目标每块约 200-280px，保证每个食材能在单块中完整呈现
        cols = min(max(2, W // 220), 5)
        rows = min(max(2, H // 220), 5)
        tile_w, tile_h = W // cols, H // rows

        # 切块太小（单食材都装不下）时不切
        if tile_w < 200 or tile_h < 200:
            logger.info('切块检测：图片太小，跳过切块')
            return []

        logger.info(f'切块检测：将图切成 {cols}x{rows}={cols*rows} 块，每块 {tile_w}x{tile_h}')

        all_detections = []
        for r in range(rows):
            for c in range(cols):
                # 计算切块区域（带少量重叠，避免边缘食材被切断）
                overlap_x = int(tile_w * 0.15)
                overlap_y = int(tile_h * 0.15)
                x1 = max(0, c * tile_w - overlap_x)
                y1 = max(0, r * tile_h - overlap_y)
                x2 = min(W, (c + 1) * tile_w + overlap_x)
                y2 = min(H, (r + 1) * tile_h + overlap_y)

                tile = img.crop((x1, y1, x2, y2))

                # 对切块做推理（使用整图阈值，配合后续投票机制抑制误检）
                results = self.model(
                    tile,
                    conf=Config.YOLO_CONFIDENCE_THRESHOLD,
                    iou=Config.YOLO_NMS_IOU_THRESHOLD,
                    imgsz=Config.YOLO_INPUT_SIZE,
                    verbose=False,
                    device='cpu'
                )

                tile_dets = self._parse_results(results)

                # 将切块内的 bbox 坐标映射回原图坐标
                for det in tile_dets:
                    bx1, by1, bx2, by2 = det['bbox']
                    det['bbox'] = [
                        round(bx1 + x1),
                        round(by1 + y1),
                        round(bx2 + x1),
                        round(by2 + y1)
                    ]
                    all_detections.append(det)

        # 合并：按食材名称分组，统计出现次数（投票）
        # 关键洞察：真食材在多个相邻切块里会被重复检出（票数≥2），
        # 而误检通常只在单个切块里偶发出现（票数=1），可据此去伪
        merged = self._merge_tiling_votes(all_detections)
        # 过滤掉面积过小的误检框
        merged = self._filter_by_area(merged)
        # 按置信度排序
        merged.sort(key=lambda d: d['confidence'], reverse=True)

        logger.info(f'切块检测完成：合并前{len(all_detections)}框，合并后{len(merged)}种食材')
        return merged

    @staticmethod
    def _merge_tiling_votes(all_detections: list) -> list:
        """
        按食材名称合并切块检测结果，并记录"投票数"。
        策略（宁多勿漏）：尽量保留更多食材，仅过滤极低置信度的纯噪点。
        误检由前端手动删除功能兜底（detect 页面支持 removeDetection）。

        :param all_detections: 所有切块的检测结果（坐标已映射回原图）
        :return: 合并去重后的检测结果列表
        """
        # 按食材名称分组
        groups = {}
        for det in all_detections:
            name = det['ingredient']
            groups.setdefault(name, []).append(det)

        merged = []
        for name, dets in groups.items():
            vote_count = len(dets)  # 该食材被多少个切块检出
            # 取该食材置信度最高的一条作为代表
            best = max(dets, key=lambda d: d['confidence'])
            best['vote_count'] = vote_count

            # 宁多勿漏：保留所有食材，仅丢弃置信度极低(<0.2)的纯噪点
            # （这些基本是无意义的随机猜测）
            if best['confidence'] >= 0.2:
                merged.append(best)

        return merged

        return merged

    @staticmethod
    def _filter_by_area(detections: list) -> list:
        """
        过滤面积过小的检测框（噪点/碎片误检）
        :param detections: 检测结果列表
        :return: 过滤后的列表
        """
        min_area = Config.YOLO_MIN_BOX_AREA
        return [d for d in detections
                if max(0, d['bbox'][2] - d['bbox'][0]) * max(0, d['bbox'][3] - d['bbox'][1]) >= min_area]

    def _parse_results(self, results) -> list:
        """
        解析 YOLO 推理原始结果，过滤低置信度目标
        将检测结果转换为标准化的字典列表格式
        :param results: YOLO 推理返回的原始结果对象
        :return: 标准化检测结果列表
        """
        # 中英文食材名称映射表（根据模型实际训练的类别调整）
        EN_TO_CN_MAP = {
            # 蔬菜类
            'tomato': '番茄',
            'potato': '土豆',
            'carrot': '胡萝卜',
            'onion': '洋葱',
            'garlic': '大蒜',
            'ginger': '生姜',
            'cucumber': '黄瓜',
            'eggplant': '茄子',
            'pepper': '辣椒',
            'green_pepper': '青椒',
            'capsicum': '甜椒',
            'broccoli': '西兰花',
            'cauliflower': '花菜',
            'cabbage': '白菜',
            'lettuce': '生菜',
            'spinach': '菠菜',
            'celery': '芹菜',
            'leek': '韭菜',
            'scallion': '葱',
            'mushroom': '蘑菇',
            'shiitake': '香菇',
            'enoki': '金针菇',
            'corn': '玉米',
            'pumpkin': '南瓜',
            'zucchini': '西葫芦',
            'asparagus_lettuce': '莴笋',
            'bok_choy': '小白菜',
            'water_spinach': '空心菜',
            'lotus_root': '莲藕',
            'bamboo_shoot': '竹笋',
            'bean_sprout': '豆芽',
            'okra': '秋葵',
            'bitter_gourd': '苦瓜',
            'loofah': '丝瓜',
            'wax_gourd': '冬瓜',
            'beans': '豆类',
            'cassava': '木薯',
            'chinese_cabbage': '大白菜',
            'chinese_yam': '山药',
            'chives': '韭菜',
            'bottle_gourd': '葫芦',
            'taro': '芋头',
            'sweet_potato': '红薯',
            'purple_sweet_potato': '紫薯',
            'raddish': '萝卜',
            'white_radish': '白萝卜',
            'turnip': '芜菁',
            'beetroot': '甜菜根',
            
            # 水果类
            'apple': '苹果',
            'banana': '香蕉',
            'orange': '橙子',
            'lemon': '柠檬',
            'grapes': '葡萄',
            'strawberry': '草莓',
            'blueberry': '蓝莓',
            'blackberry': '黑莓',
            'raspberry': '覆盆子',
            'watermelon': '西瓜',
            'papaya': '木瓜',
            'mango': '芒果',
            'pineapple': '菠萝',
            'kiwi': '猕猴桃',
            'peach': '桃子',
            'pear': '梨',
            'plum': '李子',
            'apricot': '杏',
            'cherry': '樱桃',
            'fig': '无花果',
            'guava': '番石榴',
            'dragonfruit': '火龙果',
            'rambutan': '红毛丹',
            'pomegranate': '石榴',
            'olive': '橄榄',
            'avocado': '牛油果',
            'dates': '枣',
            
            # 肉类
            'pork': '猪肉',
            'beef': '牛肉',
            'lamb': '羊肉',
            'chicken': '鸡肉',
            'duck': '鸭肉',
            'pork_belly': '五花肉',
            'pork_ribs': '排骨',
            'pork_tenderloin': '里脊肉',
            'pork_chop': '猪排',
            'pork_plum_meat': '梅花肉',
            'pork_scapula': '肩胛肉',
            'pork_spare_ribs': '肋排',
            'pork_tail': '猪尾',
            'pork_trotter': '猪蹄',
            'pork_lung': '猪肺',
            'pork_kidney': '猪肾',
            'pork_blood': '猪血',
            'pork_heart': '猪心',
            'beef_steak': '牛排',
            'beef_brisket': '牛腩',
            'beef_offal': '牛杂',
            'beef_hairy_tripe': '毛肚',
            'beef_fatty': '肥牛',
            'beef_bone': '牛骨',
            'lamb_chop': '羊排',
            'lamb_spine': '羊蝎子',
            'lamb_kidney': '羊肾',
            'pork_liver': '猪肝',
            'chicken_breast': '鸡胸肉',
            'chicken_cartilage': '鸡软骨',
            'chicken_drumlet': '小鸡腿',
            'chicken_drumstick': '鸡腿',
            'chicken_egg': '鸡蛋',
            'chicken_feet': '鸡爪',
            'chicken_heart': '鸡心',
            'chicken_neck': '鸡脖',
            'chicken_wing_mid': '鸡翅中',
            'chicken_wing_root': '鸡翅根',
            'chicken_wing_tip': '鸡翅尖',
            'beef_heart': '牛心',
            'pork_intestine': '猪肠',
            'beef_tripe': '牛肚',
            'beef_tripe_lace': '牛百叶',
            'pork_stomach': '猪肚',
            
            # 蛋类
            'egg': '鸡蛋',
            'duck_egg': '鸭蛋',
            'quail_egg': '鹌鹑蛋',
            'preserved_egg': '皮蛋',
            
            # 海鲜类
            'fish': '鱼',
            'shrimp': '虾',
            'crab': '螃蟹',
            'lobster': '龙虾',
            'oyster': '牡蛎',
            'scallop': '扇贝',
            'river_snail': '田螺',
            
            # 豆制品
            'tofu': '豆腐',
            'dried_tofu': '豆干',
            'bean_curd_skin': '腐竹',
            
            # 其他
            'rice': '大米',
            'noodle': '面条',
            'bread': '面包',
            'peanuts': '花生',
            'konjac': '魔芋',
            'snow_pea': '荷兰豆',
            'green_beans': '四季豆',
            'peas': '豌豆',
            'morel': '羊肚菌',
            'white_mushroom': '白蘑菇',
            'white_shimeji': '白玉菇',
            'garlic_scallion': '蒜苗',
            'garlic_scape': '蒜苔',
            'cilantro': '香菜',
            'bitter_chrysanthemum': '苦菊',
            'garland_chrysanthemum': '茼蒿',
            'paprika': '红椒粉',
            'jalapeno': '墨西哥辣椒',
            'chili_pepper': '干辣椒',
            'baby_pumpkin': '小南瓜',
            'sweetcorn': '甜玉米',
        }
        
        detections = []

        for result in results:
            # 获取检测框坐标、置信度和类别ID
            boxes = result.boxes
            if boxes is None:
                continue

            for i in range(len(boxes)):
                # 提取置信度并过滤低于阈值的结果
                confidence = float(boxes.conf[i].cpu().numpy())
                if confidence < Config.YOLO_CONFIDENCE_THRESHOLD:
                    continue

                # 获取类别名称（食材名称）
                # 关键：通过统一的 _resolve_name 取真实类名，绝不能用写死表
                # 否则 ONNX 下多个不同 class_id 会被映射成同名再被去重，塌缩成一种
                class_id = int(boxes.cls[i].cpu().numpy())
                ingredient_name = self._resolve_name(result, class_id)

                # 统一转小写后查中文映射（模型类名可能是首字母大写，如 'Green_pepper'）
                cn_name = EN_TO_CN_MAP.get(ingredient_name.lower(), ingredient_name)

                # 映射表中没有找到时，转为可读格式（下划线转空格）保留原名
                if cn_name == ingredient_name:
                    cn_name = ingredient_name.replace("_", " ")

                # 提取检测框坐标 [x1, y1, x2, y2]
                bbox = boxes.xyxy[i].cpu().numpy().tolist()
                # 四舍五入保留整数像素坐标
                bbox = [round(coord) for coord in bbox]

                # 过滤过小的检测框（噪点/碎片误检的主要来源）
                # min_area 可在 .env 配置，默认 1500 像素²（约占 640x640 的 0.37%）
                box_area = max(0, bbox[2] - bbox[0]) * max(0, bbox[3] - bbox[1])
                if box_area < Config.YOLO_MIN_BOX_AREA:
                    continue

                detections.append({
                    'ingredient': cn_name,
                    'confidence': round(confidence, 4),
                    'bbox': bbox
                })

        # 去重：同一食材只保留置信度最高的检测结果
        detections = self._deduplicate(detections)
        # 按置信度从高到低排序，保证展示和后续生成时主料在前
        detections.sort(key=lambda d: d['confidence'], reverse=True)
        return detections

    @staticmethod
    def _deduplicate(detections: list) -> list:
        """
        对检测结果去重：同一食材类别只保留置信度最高的一条
        :param detections: 原始检测结果列表
        :return: 去重后的检测结果列表
        """
        best_detections = {}
        for det in detections:
            name = det['ingredient']
            if name not in best_detections or det['confidence'] > best_detections[name]['confidence']:
                best_detections[name] = det

        return list(best_detections.values())

    def get_ingredient_names(self, image_path: str) -> list:
        """
        便捷方法：仅返回检测到的食材名称列表（不含坐标和置信度）
        适用于只需要食材名称、不需要详细检测信息的场景
        :param image_path: 待检测图片路径
        :return: 食材名称字符串列表
        """
        detections = self.detect(image_path)
        return [det['ingredient'] for det in detections]
