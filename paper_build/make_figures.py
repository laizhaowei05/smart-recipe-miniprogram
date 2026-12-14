# -*- coding: utf-8 -*-
"""生成论文插图（纯 Pillow 绘制，4 倍超采样保证边缘平滑）

坐标以“绘图单位”计，输出时按 SS 倍超采样；字号统一乘以 FONT_SCALE，
使插图在 15 cm 宽的版面上达到约 8 pt 的可读字号。
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paper_assets")
os.makedirs(OUT, exist_ok=True)

SS = 4            # 超采样倍数
FONT_SCALE = 1.85  # 字号放大系数

# ---------------- 配色 ----------------
GREEN = (7, 193, 96)
GREEN_L = (232, 248, 239)
BLUE = (43, 92, 138)
BLUE_L = (233, 240, 247)
GRAY = (110, 118, 126)
GRAY_L = (245, 246, 248)
TEXT = (26, 26, 26)
WHITE = (255, 255, 255)
ORANGE = (214, 120, 40)
ORANGE_L = (253, 240, 228)


def F(size, bold=False):
    name = "msyhbd.ttc" if bold else "msyh.ttc"
    px = max(6, int(round(size * FONT_SCALE)))
    return ImageFont.truetype(os.path.join("C:/Windows/Fonts", name), px * SS)


class Canvas:
    def __init__(self, w, h, bg=WHITE):
        self.W, self.H = w, h
        self.img = Image.new("RGB", (w * SS, h * SS), bg)
        self.d = ImageDraw.Draw(self.img)

    def save(self, name):
        out = self.img.resize((self.W, self.H), Image.LANCZOS)
        path = os.path.join(OUT, name)
        out.save(path, dpi=(300, 300))
        print("saved", path, out.size)

    def measure(self, text, size, bold=False):
        bb = self.d.textbbox((0, 0), text, font=F(size, bold))
        return bb[2] - bb[0]

    def fit(self, lines, max_w, start, bold=False):
        s = start
        while s > 6:
            if max(self.measure(ln, s, bold) for ln in lines) <= max_w * SS:
                return s
            s -= 0.25
        return s

    # ---- 基本图元 ----
    def box(self, x, y, w, h, text="", fill=WHITE, outline=GRAY, width=1.5,
            size=14, bold=False, color=TEXT, radius=7, lh=1.4, pad=12):
        self.d.rounded_rectangle([x * SS, y * SS, (x + w) * SS, (y + h) * SS],
                                 radius=radius * SS, fill=fill,
                                 outline=outline, width=int(width * SS))
        if text:
            lines = text.split("\n")
            s = self.fit(lines, w - 2 * pad, size, bold)
            self.text(x + w / 2, y + h / 2, text, size=s, bold=bold, color=color, lh=lh)

    def band(self, x, y, w, h, fill, outline, width=1.5, radius=8):
        self.d.rounded_rectangle([x * SS, y * SS, (x + w) * SS, (y + h) * SS],
                                 radius=radius * SS, fill=fill,
                                 outline=outline, width=int(width * SS))

    def text(self, cx, cy, text, size=14, bold=False, color=TEXT, lh=1.4, anchor="mm"):
        f = F(size, bold)
        lines = text.split("\n")
        line_h = size * FONT_SCALE * SS * lh
        total = line_h * len(lines)
        y = cy * SS - total / 2 + line_h / 2
        for ln in lines:
            self.d.text((cx * SS, y), ln, font=f, fill=color, anchor="mm")
            y += line_h

    def label(self, x, y, text, size=13, bold=True, color=BLUE, anchor="lm"):
        self.d.text((x * SS, y * SS), text, font=F(size, bold), fill=color, anchor=anchor)

    def arrow(self, p1, p2, color=GRAY, width=1.6, head=8):
        (x1, y1), (x2, y2) = p1, p2
        dx, dy = x2 - x1, y2 - y1
        dist = (dx * dx + dy * dy) ** 0.5
        if dist == 0:
            return
        ux, uy = dx / dist, dy / dist
        base = (x2 - ux * head, y2 - uy * head)
        left = (base[0] - uy * head * 0.45, base[1] + ux * head * 0.45)
        right = (base[0] + uy * head * 0.45, base[1] - ux * head * 0.45)
        self.d.line([x1 * SS, y1 * SS, base[0] * SS, base[1] * SS],
                    fill=color, width=int(width * SS))
        self.d.polygon([(x2 * SS, y2 * SS), (left[0] * SS, left[1] * SS),
                        (right[0] * SS, right[1] * SS)], fill=color)

    def vline(self, x, y1, y2, color=GRAY, width=1.6):
        self.d.line([x * SS, y1 * SS, x * SS, y2 * SS], fill=color, width=int(width * SS))

    def hline(self, y, x1, x2, color=GRAY, width=1.6):
        self.d.line([x1 * SS, y * SS, x2 * SS, y * SS], fill=color, width=int(width * SS))

    def diamond(self, cx, cy, w, h, text, fill=ORANGE_L, outline=ORANGE, size=14, bold=False):
        pts = [(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)]
        self.d.polygon([(p[0] * SS, p[1] * SS) for p in pts], fill=fill,
                       outline=outline, width=int(1.5 * SS))
        lines = text.split("\n")
        s = self.fit(lines, w * 0.62, size, bold)
        self.text(cx, cy, text, size=s, bold=bold, lh=1.3)

    def node(self, x, y, w, h, title, sub, outline, title_size=14, sub_size=11):
        """带标题与说明的节点框，标题加粗，说明用小字，均自动适配宽度"""
        self.box(x, y, w, h, "", fill=WHITE, outline=outline)
        pad = 12
        t_s = self.fit([title], w - 2 * pad, title_size, True)
        s_lines = sub.split("\n")
        s_s = self.fit(s_lines, w - 2 * pad, sub_size)
        t_lh = t_s * FONT_SCALE * 1.35
        s_lh = s_s * FONT_SCALE * 1.45
        total = t_lh + 6 + s_lh * len(s_lines)
        top = y + (h - total) / 2
        self.text(x + w / 2, top + t_lh / 2, title, size=t_s, bold=True)
        self.text(x + w / 2, top + t_lh + 6 + s_lh * len(s_lines) / 2, sub,
                  size=s_s, color=GRAY, lh=1.45)

    def legend(self, items, right, y, sw=20, gap=7, spacing=22, size=11):
        """右对齐图例：items 为 (label, fill, outline) 列表"""
        widths = [self.measure(lbl, size) / SS + sw + gap for lbl, _, _ in items]
        total = sum(widths) + spacing * (len(items) - 1)
        x = right - total
        for (lbl, fill, outline), wid in zip(items, widths):
            self.d.rectangle([x * SS, (y - 7) * SS, (x + sw) * SS, (y + 7) * SS],
                             fill=fill, outline=outline, width=int(1.2 * SS))
            self.d.text(((x + sw + gap) * SS, y * SS), lbl, font=F(size),
                        fill=GRAY, anchor="lm")
            x += wid + spacing


# =========================================================
# 图 3.1 系统总体架构图
# =========================================================
def fig_arch():
    c = Canvas(1500, 1000)
    W = 1500
    LEFT = 215

    def layer(y, h, title, color, light, items, size=14, gap=14, right=40):
        c.band(20, y, W - 40, h, light, color)
        c.text(112, y + h / 2, title, size=13.5, bold=True, color=color, lh=1.45)
        n = len(items)
        avail = (W - right) - LEFT
        bw = (avail - gap * (n - 1)) / n
        bh = h - 26
        # 同一层内统一字号，避免大小不一
        s = size
        for item in items:
            s = min(s, c.fit(item.split("\n"), bw - 24, size))
        for i, item in enumerate(items):
            x = LEFT + i * (bw + gap)
            c.box(x, y + (h - bh) / 2, bw, bh, item, fill=WHITE, outline=color,
                  size=s, radius=5)

    layer(30, 146, "表现层\n微信\n小程序", GREEN, GREEN_L,
          ["首页\n食材与偏好", "图片识别页", "文字输入页", "语音输入页", "菜谱结果页"])
    c.arrow((140, 176), (140, 214), color=GREEN)
    c.label(150, 195, "wx.request / wx.uploadFile（HTTP）", size=11.5, bold=False, color=GRAY)

    layer(216, 112, "接口层\nFlask\n路由", BLUE, BLUE_L,
          ["/api/detect", "/api/voice_recognize\n/api/parse_text",
           "/api/generate_recipe\n/api/generate_shopping_list",
           "/api/config\n/api/health"], size=12)
    c.arrow((140, 328), (140, 366), color=BLUE)
    c.label(150, 347, "业务调用", size=11.5, bold=False, color=GRAY)

    layer(368, 196, "业务\n逻辑层", BLUE, BLUE_L, [
        "检测模块\nONNX 推理\n切块补漏\n投票合并",
        "结果整理\n类名解析\n面积过滤\n去重排序",
        "文本解析\n清洗拆分\n食材匹配",
        "语音识别\nWAV 重封装\n一句话识别",
        "菜谱生成\nPrompt 调用\nJSON 提取\n模板兜底"], size=14)
    c.arrow((140, 564), (140, 602), color=BLUE)
    c.label(150, 583, "读写", size=11.5, bold=False, color=GRAY)

    layer(604, 96, "支撑层", GRAY, GRAY_L,
          ["配置管理\n.env / settings.py", "日志记录\napp.log",
           "全局异常处理\n400/404/413/500", "前端全局状态\n与本地缓存"], size=12.5)
    c.arrow((140, 700), (140, 738), color=GRAY)
    c.label(150, 719, "依赖", size=11.5, bold=False, color=GRAY)

    layer(740, 126, "外部\n依赖", GRAY, GRAY_L, [
        "YOLOv8 检测模型\nfood_yolov8.onnx\n137 类 / 640×640",
        "腾讯云 ASR\n一句话识别\n16k_zh 引擎",
        "大语言模型 API\n通义千问 / DeepSeek\nOpenAI 兼容格式"], size=12.5)

    c.text(W / 2, 906, "手机与电脑处于同一 Wi-Fi，Flask 以 0.0.0.0:5000 监听，小程序经局域网 IP 直连",
           size=11.5, color=GRAY)
    c.text(W / 2, 944, "图片、文字、语音三通道共享 globalData.currentIngredients 与统一的菜谱生成接口",
           size=11.5, color=GRAY)
    c.save("fig_3_1_arch.png")


# =========================================================
# 图 4.1 切块补漏与投票合并流程图
# =========================================================
def fig_tiling():
    c = Canvas(1200, 1290)
    cx = 540
    w, h = 440, 52

    steps = [
        "开始：接收上传图片",
        "保存临时文件并送 ONNX 模型推理",
        "整图推理（conf=0.5，iou=0.45，imgsz=640）",
        "结果解析：类名解析→中英映射→面积过滤→去重",
        "网格切分：列数/行数 = 图像边长 ÷ 220（限 2～5）",
        "逐块裁剪（15% 重叠）后单独推理",
        "检测框坐标映射回原图坐标系",
        "按食材名称分组投票：保留最高置信度并记录票数",
        "过滤置信度 ＜ 0.2 与面积 ＜ 1500 像素² 的结果",
        "采用切块结果，按置信度降序输出",
        "结束：返回食材名称、置信度与 bbox",
    ]
    S = 13
    for t in steps:
        S = min(S, c.fit([t], w - 24, 13))

    def step(y, text, fill=WHITE, outline=BLUE):
        c.box(cx - w / 2, y, w, h, text, fill=fill, outline=outline, size=S, radius=5)

    def down(y1, y2):
        c.arrow((cx, y1), (cx, y2))

    y = 18
    step(y, steps[0], fill=GREEN_L, outline=GREEN)
    down(y + h, y + h + 28)
    y += h + 28
    step(y, steps[1])
    down(y + h, y + h + 28)
    y += h + 28
    step(y, steps[2])
    down(y + h, y + h + 28)
    y += h + 28
    step(y, steps[3])
    down(y + h, y + h + 42)
    y += h + 42

    # 判断 1
    c.diamond(cx, y + 48, 400, 96, "检出种类 ≤ 1 种，\n或最大框面积占比 ＞ 0.6？", size=S)
    c.label(cx + 250, y + 36, "否", size=12, bold=True, color=GRAY, anchor="mb")
    c.arrow((cx + 200, y + 48), (cx + 300, y + 48))
    c.box(cx + 300, y + 16, 190, 64, "按置信度排序后\n直接返回整图结果",
          fill=GREEN_L, outline=GREEN, size=S - 1, radius=5)

    c.label(cx - 10, y + 102, "是", size=12, bold=True, color=GRAY, anchor="rm")
    c.arrow((cx, y + 96), (cx, y + 140))
    y += 140
    step(y, steps[4])
    down(y + h, y + h + 24)
    y += h + 24
    step(y, steps[5])
    down(y + h, y + h + 24)
    y += h + 24
    step(y, steps[6])
    down(y + h, y + h + 24)
    y += h + 24
    step(y, steps[7])
    down(y + h, y + h + 24)
    y += h + 24
    step(y, steps[8])
    down(y + h, y + h + 42)
    y += h + 42

    # 判断 2
    c.diamond(cx, y + 48, 430, 96, "切块结果种类更多，或同种类\n且平均置信度高于整图结果？", size=S)
    c.label(cx - 250, y + 36, "否", size=12, bold=True, color=GRAY, anchor="mb")
    c.arrow((cx - 215, y + 48), (cx - 300, y + 48))
    c.box(cx - 500, y + 16, 190, 64, "沿用整图结果\n并结束",
          fill=GRAY_L, outline=GRAY, size=S - 1, radius=5)

    c.label(cx + 10, y + 102, "是", size=12, bold=True, color=GRAY, anchor="lm")
    c.arrow((cx, y + 96), (cx, y + 140))
    y += 140
    step(y, steps[9], fill=GREEN_L, outline=GREEN)
    down(y + h, y + h + 26)
    y += h + 26
    step(y, steps[10], fill=GREEN_L, outline=GREEN)

    c.save("fig_4_1_tiling.png")


# =========================================================
# 图 5.1 小程序页面结构与导航
# =========================================================
def fig_pages():
    c = Canvas(1180, 870)
    c.band(300, 18, 580, 52, GREEN_L, GREEN)
    c.text(590, 44, "tabBar：首页 / 文字输入 / 语音输入", size=13, bold=True, color=GREEN)

    bw, bh = 330, 136
    xs = [65, 425, 785]
    titles = ["首页 index", "文字输入 text-input", "语音输入 voice-input"]
    subs = ["食材标签、口味/难度/人数\n偏好设置、生成菜谱",
            "「我有什么食材」\n「我想吃什么菜」\n快捷标签、忌口、清单",
            "长按录音 ≤60 s\n16 kHz WAV\nASR 转写、文字可编辑"]
    y1 = 150
    for x, t, s in zip(xs, titles, subs):
        c.node(x, y1, bw, bh, t, s, GREEN, title_size=14, sub_size=10.5)
        c.arrow((x + bw / 2, 70), (x + bw / 2, y1), color=GREEN)

    # 图片识别页
    c.node(65, 356, bw, bh, "图片识别 detect", "拍照/相册 → 检测\n检测框、置信度、增删改",
           BLUE, title_size=14, sub_size=10.5)
    c.arrow((230, y1 + bh), (230, 356), color=BLUE)

    # 结果页
    ry = 572
    c.node(420, ry, 340, 122, "菜谱结果 result", "多菜品切换、材料用量、步骤\n小贴士、热量、采购清单",
           ORANGE, title_size=14, sub_size=10.5)

    # 汇聚箭头
    c.arrow((300, 492), (455, ry), color=BLUE)
    c.label(250, 532, "确认并生成", size=10.5, bold=False, color=BLUE, anchor="mm")
    c.arrow((350, 286), (490, ry), color=GRAY)
    c.arrow((555, y1 + bh), (570, ry), color=GRAY)
    c.arrow((905, y1 + bh), (740, ry), color=GRAY)

    # 全局状态
    c.band(65, 736, 1050, 108, GRAY_L, GRAY)
    c.text(590, 766, "app.globalData：currentIngredients（三通道合并去重）",
           size=12, bold=True, color=TEXT)
    c.text(590, 794, "preferences（口味/难度/人数/忌口）· wx.setStorageSync 本地持久化",
           size=11, color=GRAY)
    c.text(590, 820, "页面 onShow 时重新同步，实现图片、文字、语音三通道数据互通",
           size=11, color=GRAY)
    c.arrow((590, ry + 122), (590, 736), color=GRAY)
    c.save("fig_5_1_pages.png")


# =========================================================
# 图 6.1 各环节响应耗时
# =========================================================
def fig_latency():
    c = Canvas(1200, 630)
    ox, oy, ow, oh = 120, 76, 1000, 480
    c.hline(oy + oh, ox, ox + ow, color=GRAY, width=1.6)
    c.vline(ox, oy, oy + oh, color=GRAY, width=1.6)
    maxv = 10.0
    for v in range(0, 11, 2):
        y = oy + oh - v / maxv * oh
        c.hline(y, ox, ox + ow, color=(228, 232, 236), width=1)
        c.label(ox - 10, y, str(v), size=10.5, bold=False, color=GRAY, anchor="rm")
    c.label(ox - 72, oy + oh / 2, "耗时 / s", size=11, bold=True, color=GRAY)

    groups = [("图片识别\n（n=91）", [0.56, 3.0], GREEN),
              ("语音识别\n（n=65）", [1.68, 7.0], BLUE),
              ("菜谱生成\n（n=125）", [4.30, 8.0], ORANGE)]
    gw = ow / len(groups)
    bw = 66
    for i, (name, vals, color) in enumerate(groups):
        cxx = ox + gw * i + gw / 2
        for j, v in enumerate(vals):
            x = cxx - bw - 6 + j * (bw + 12)
            hgt = v / maxv * oh
            c.d.rounded_rectangle([x * SS, (oy + oh - hgt) * SS, (x + bw) * SS, (oy + oh) * SS],
                                  radius=3 * SS, fill=color if j == 0 else WHITE,
                                  outline=color, width=int(1.6 * SS))
            c.text(x + bw / 2, oy + oh - hgt - 16, f"{v:.2f}", size=11, bold=True, color=color)
        c.text(cxx, oy + oh + 38, name, size=12, bold=True, color=TEXT, lh=1.45)

    c.legend([("平均耗时", GREEN, GREEN), ("最大耗时", WHITE, GREEN)], ox + ow, oy - 26)
    c.save("fig_6_1_latency.png")


# =========================================================
# 图 6.2 切块补漏前后检出种类数分布
# =========================================================
def fig_tiling_effect():
    c = Canvas(1200, 640)
    ox, oy, ow, oh = 120, 76, 1000, 440
    c.hline(oy + oh, ox, ox + ow, color=GRAY, width=1.6)
    c.vline(ox, oy, oy + oh, color=GRAY, width=1.6)
    maxv = 30
    for v in range(0, 31, 10):
        y = oy + oh - v / maxv * oh
        c.hline(y, ox, ox + ow, color=(228, 232, 236), width=1)
        c.label(ox - 10, y, str(v), size=10.5, bold=False, color=GRAY, anchor="rm")

    cats = ["0 种", "1 种", "2 种", "3 种", "4 种", "5 种", "6 种", "8 种", "10 种"]
    whole = [6, 29, 9, 0, 0, 0, 0, 0, 0]
    tile = [0, 0, 2, 4, 18, 9, 4, 3, 4]

    gw = ow / len(cats)
    bw = 26
    for i in range(len(cats)):
        cxx = ox + gw * i + gw / 2
        for j, (vals, fill) in enumerate([(whole, (150, 158, 166)), (tile, GREEN)]):
            v = vals[i]
            hgt = v / maxv * oh
            x = cxx - bw - 2 + j * (bw + 4)
            c.d.rounded_rectangle([x * SS, (oy + oh - hgt) * SS, (x + bw) * SS, (oy + oh) * SS],
                                  radius=2 * SS, fill=fill)
            if v:
                c.text(x + bw / 2, oy + oh - hgt - 14, str(v), size=10.5, bold=True, color=GRAY)
        c.text(cxx, oy + oh + 24, cats[i], size=11.5, bold=False, color=TEXT)

    c.legend([("整图直接推理", (150, 158, 166), (150, 158, 166)), ("切块补漏后", GREEN, GREEN)],
             ox + ow, oy - 26)
    c.text(ox + ow / 2, oy + oh + 68, "横坐标为单张图片检出的食材种类数，纵坐标为样本图片数量（张）",
           size=11, color=GRAY)
    c.text(ox + ow / 2, oy + oh + 96,
           "统计范围为切块补漏判定生效、且采用切块结果的 44 张测试图片",
           size=11, color=GRAY)
    c.save("fig_6_2_tiling_effect.png")


if __name__ == "__main__":
    fig_arch()
    fig_tiling()
    fig_pages()
    fig_latency()
    fig_tiling_effect()
