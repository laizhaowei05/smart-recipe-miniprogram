from PIL import Image

def pair(a, b, dst, gap=36, bg=(255,255,255)):
    A = Image.open(a).convert("RGB")
    B = Image.open(b).convert("RGB")
    h = max(A.height, B.height)
    W = A.width + gap + B.width
    canvas = Image.new("RGB", (W, h), bg)
    canvas.paste(A, (0, (h - A.height)//2))
    canvas.paste(B, (A.width + gap, (h - B.height)//2))
    canvas.save(dst, optimize=True)
    print(dst, canvas.size)

pair(r"paper_assets/fig_5_2_detect.png", r"paper_assets/fig_5_3_result.png", r"paper_assets/fig_5_2_ui.png")
pair(r"paper_assets/fig_5_4_index.png",  r"paper_assets/fig_5_5_voice.png",  r"paper_assets/fig_5_3_ui.png")
