#!/usr/bin/env python3
"""
表情包后处理脚本
功能：缩放至240x240 -> 叠加文字（白字黑描边、居中、底部1/3）-> 压缩至<=500KB
用法：python3 postprocess.py --input <raw.png> --text "收到" --output <final.png>
"""

import argparse
import os
import sys
from typing import Optional

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    raise SystemExit(
        "Pillow is required. Install it with: "
        "python3 -m pip install -r requirements.txt"
    )

# 常见中文字体：macOS -> Windows -> Linux
FONT_CANDIDATES = [
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/opentype/smiley-sans/SmileySans-Oblique.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
    "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKtc-Bold.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]

# 输出规格
OUTPUT_SIZE = 240          # 240x240
MAX_FILE_BYTES = 500 * 1024  # 500KB
TEXT_FILL = (255, 255, 255, 255)       # 白色
TEXT_STROKE = (0, 0, 0, 255)          # 黑色描边
TEXT_STROKE_WIDTH = 2                 # 描边宽度（240px尺度下）
TEXT_Y_RATIO = 0.72                   # 文字Y位置占图片高度的比例（底部1/3区域）


def load_font(
    size: int, font_path: Optional[str] = None, require_unicode: bool = False
):
    """加载显式指定或系统常见字体，避免中文静默输出为方框。"""
    candidates = [font_path] if font_path else FONT_CANDIDATES
    for path in candidates:
        if not path:
            continue
        if os.path.exists(path):
            try:
                # .ttc 文件可能需要指定 index=0
                if path.endswith(".ttc"):
                    return ImageFont.truetype(path, size=size, index=0)
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    if font_path:
        raise RuntimeError(f"Unable to load font: {font_path}")
    if require_unicode:
        raise RuntimeError(
            "No compatible CJK font found. Use --font with a Chinese font file."
        )
    print("Warning: No compatible system font found, using Pillow default", file=sys.stderr)
    return ImageFont.load_default()


def resize_to_square(img: Image.Image, target: int = OUTPUT_SIZE) -> Image.Image:
    """居中裁剪为正方形后缩放到目标尺寸"""
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    cropped = img.crop((left, top, left + side, top + side))
    # 转为 RGBA 保证有 alpha 通道
    if cropped.mode != "RGBA":
        cropped = cropped.convert("RGBA")
    return cropped.resize((target, target), Image.LANCZOS)


def draw_text_centered(
    img: Image.Image, text: str, font_path: Optional[str] = None
) -> Image.Image:
    """在图片底部1/3区域居中绘制文字（白字黑描边）"""
    draw = ImageDraw.Draw(img)
    w, h = img.size

    # 自适应字号：根据文字长度和图片宽度
    base_size = int(h * 0.22)
    require_unicode = any(ord(char) > 127 for char in text)
    font = load_font(base_size, font_path, require_unicode)

    # 测量文字宽度，自适应缩小
    for _ in range(5):
        bbox = draw.textbbox((0, 0), text, font=font, stroke_width=TEXT_STROKE_WIDTH)
        text_w = bbox[2] - bbox[0]
        if text_w <= w * 0.85:
            break
        base_size = int(base_size * 0.85)
        font = load_font(base_size, font_path, require_unicode)

    # 重新测量
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=TEXT_STROKE_WIDTH)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    # 居中 + 底部1/3
    x = (w - text_w) // 2 - bbox[0]
    y = int(h * TEXT_Y_RATIO) - text_h // 2 - bbox[1]

    draw.text(
        (x, y),
        text,
        fill=TEXT_FILL,
        font=font,
        stroke_width=TEXT_STROKE_WIDTH,
        stroke_fill=TEXT_STROKE,
    )
    return img


def save_compressed(img: Image.Image, output_path: str, max_bytes: int = MAX_FILE_BYTES) -> str:
    """保存PNG，如超限则逐步降色压缩"""
    # 先尝试直接保存
    img.save(output_path, "PNG")
    size = os.path.getsize(output_path)

    if size <= max_bytes:
        print(f"Saved: {output_path} ({size/1024:.0f}KB)")
        return output_path

    # 超限：转为调色板模式（256色）再保存
    palette_img = img.convert("RGBA").quantize(colors=256, method=Image.FASTOCTREE)
    palette_img.save(output_path, "PNG")
    size = os.path.getsize(output_path)

    if size <= max_bytes:
        print(f"Saved (palette): {output_path} ({size/1024:.0f}KB)")
        return output_path

    # 仍然超限：进一步减少颜色
    for colors in [128, 64, 32]:
        palette_img = img.convert("RGBA").quantize(colors=colors, method=Image.FASTOCTREE)
        palette_img.save(output_path, "PNG")
        size = os.path.getsize(output_path)
        if size <= max_bytes:
            print(f"Saved ({colors} colors): {output_path} ({size/1024:.0f}KB)")
            return output_path

    # 最终兜底：存为JPEG（白底）再转PNG
    bg = Image.new("RGB", img.size, (255, 255, 255))
    bg.paste(img, mask=img.split()[3] if img.mode == "RGBA" else None)
    bg.save(output_path, "PNG")
    size = os.path.getsize(output_path)
    print(f"Saved (flatten): {output_path} ({size/1024:.0f}KB)")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="表情包后处理：缩放+文字叠加+压缩")
    parser.add_argument("--input", required=True, help="输入图片路径")
    parser.add_argument("--text", required=True, help="叠加文字（如：收到）")
    parser.add_argument("--output", required=True, help="输出图片路径")
    parser.add_argument("--font", help="可选：显式指定中文字体文件")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: input not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    # 确保输出目录存在
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Step 1: 打开并缩放为240x240
    img = Image.open(args.input)
    img = resize_to_square(img, OUTPUT_SIZE)
    print(f"Resized to {OUTPUT_SIZE}x{OUTPUT_SIZE}")

    # Step 2: 叠加文字
    try:
        img = draw_text_centered(img, args.text, args.font)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"Text overlay: '{args.text}'")

    # Step 3: 压缩保存
    save_compressed(img, args.output)

    # 校验
    final_size = os.path.getsize(args.output)
    status = "OK" if final_size <= MAX_FILE_BYTES else "WARN: still over 500KB"
    print(f"Final: {args.output} | {final_size/1024:.0f}KB | {status}")


if __name__ == "__main__":
    main()
