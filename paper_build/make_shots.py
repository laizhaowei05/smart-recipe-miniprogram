from PIL import Image
# 手机屏幕内容区域（去除机身边框、保留状态栏与导航栏）
box = (1016, 76, 1392, 916)

def crop(src, dst, scale=2):
    im = Image.open(src).convert("RGB").crop(box)
    w, h = im.size
    im = im.resize((w*scale, h*scale), Image.LANCZOS)
    im.save(dst, optimize=True)
    print(dst, im.size)

crop(r"_r4.png",  r"paper_assets/fig_5_2_detect.png")
crop(r"_r8.png",  r"paper_assets/fig_5_3_result.png")
crop(r"_r9.png",  r"paper_assets/fig_5_4_index.png")
crop(r"_r10.png", r"paper_assets/fig_5_5_voice.png")
