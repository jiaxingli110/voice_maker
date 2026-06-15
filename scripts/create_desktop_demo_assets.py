from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "video_outputs" / "desktop_app_demo" / "edit" / "assets"
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
SIZE = (1920, 1080)


def font(path, size):
    return ImageFont.truetype(str(path), size)


def centered(draw, text, y, text_font, fill):
    box = draw.textbbox((0, 0), text, font=text_font)
    x = (SIZE[0] - (box[2] - box[0])) // 2
    draw.text((x, y), text, font=text_font, fill=fill)


def card(path, title, subtitle, footer):
    image = Image.new("RGB", SIZE)
    pixels = image.load()
    for y in range(SIZE[1]):
        blend = y / (SIZE[1] - 1)
        color = (
            int(17 + 13 * blend),
            int(28 + 28 * blend),
            int(45 + 35 * blend),
        )
        for x in range(SIZE[0]):
            pixels[x, y] = color
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((250, 250, 1670, 830), radius=34, fill=(30, 49, 66), outline=(83, 190, 185), width=3)
    draw.rectangle((250, 250, 267, 830), fill=(49, 189, 178))
    centered(draw, title, 390, font(FONT_BOLD, 82), "white")
    centered(draw, subtitle, 535, font(FONT_REGULAR, 38), (199, 226, 231))
    centered(draw, footer, 725, font(FONT_REGULAR, 25), (139, 173, 183))
    image.save(path)


def caption(path, text):
    image = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    caption_font = font(FONT_BOLD, 42)
    box = draw.textbbox((0, 0), text, font=caption_font)
    width = box[2] - box[0]
    x1 = (SIZE[0] - width) // 2 - 46
    x2 = (SIZE[0] + width) // 2 + 46
    draw.rounded_rectangle((x1, 930, x2, 1012), radius=22, fill=(10, 22, 34, 220), outline=(70, 200, 188, 225), width=2)
    centered(draw, text, 945, caption_font, "white")
    image.save(path)


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    card(ASSETS / "title.png", "个人声音生成器", "用自己的声音，快速生成中文语音", "真实桌面程序演示")
    card(ASSETS / "end.png", "个人声音生成器", "角色管理 · 文字合成 · 结果试听", "本地桌面应用")
    captions = {
        "cap_desktop.png": "桌面应用，本地完成语音生成操作",
        "cap_roles.png": "支持管理人物角色与参考声音",
        "cap_input.png": "输入文字，选择角色，即可开始生成",
        "cap_generate.png": "自动加载模型、处理参考音频并生成结果",
        "cap_play.png": "生成完成，立即试听真实合成效果",
        "cap_output.png": "生成的 WAV 文件保存到专用输出目录",
    }
    for name, text in captions.items():
        caption(ASSETS / name, text)


if __name__ == "__main__":
    main()
