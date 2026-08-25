#!/usr/bin/env python3
"""
表情包打包脚本
功能：将多张表情包PNG打包为zip + 生成2行3列网格预览图
用法：python3 package.py --input-dir /workspace/emoji_output --output-dir /workspace/emoji_output
"""

import argparse
import os
import sys
import zipfile

try:
    from PIL import Image
except ImportError:
    print("Pillow not installed. Installing...", file=sys.stderr)
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "Pillow", "--break-system-packages"])
    from PIL import Image

# 网格预览图参数
CELL_SIZE = 240        # 每格240px（与表情包尺寸一致）
GAP = 12               # 格间距
PADDING = 16           # 外边距
BG_COLOR = (245, 245, 245)  # 浅灰背景
CELL_BG = (255, 255, 255, 255)  # 每格白底


def compute_cols(n):
    """根据图片数量自动计算列数，横向优先（列数>=行数）"""
    if n <= 5:
        return n
    if n <= 10:
        return 5
    if n <= 20:
        return 5  # 5列4行
    if n <= 30:
        return 6
    return 8


def create_grid_preview(image_paths, output_path, cols=None):
    """将多张表情包排列为横向网格预览图"""
    n = len(image_paths)
    if n == 0:
        print("No images to package!", file=sys.stderr)
        return None

    if cols is None:
        cols = compute_cols(n)
    rows = (n + cols - 1) // cols
    grid_w = PADDING * 2 + cols * CELL_SIZE + (cols - 1) * GAP
    grid_h = PADDING * 2 + rows * CELL_SIZE + (rows - 1) * GAP

    grid = Image.new("RGB", (grid_w, grid_h), BG_COLOR)

    for i, img_path in enumerate(image_paths):
        if not os.path.exists(img_path):
            print(f"Warning: skip missing file {img_path}", file=sys.stderr)
            continue

        img = Image.open(img_path)
        if img.mode != "RGBA":
            img = img.convert("RGBA")

        # 贴到白底上（保证不透明）
        cell = Image.new("RGBA", (CELL_SIZE, CELL_SIZE), CELL_BG)
        # 居中粘贴
        iw, ih = img.size
        if iw != CELL_SIZE or ih != CELL_SIZE:
            img = img.resize((CELL_SIZE, CELL_SIZE), Image.LANCZOS)
        cell.paste(img, (0, 0), img if img.mode == "RGBA" else None)

        row = i // cols
        col = i % cols
        x = PADDING + col * (CELL_SIZE + GAP)
        y = PADDING + row * (CELL_SIZE + GAP)
        grid.paste(cell.convert("RGB"), (x, y))

    grid.save(output_path, "PNG")
    size = os.path.getsize(output_path)
    print(f"Grid preview: {output_path} ({size/1024:.0f}KB, {n} stickers, {rows}x{cols})")
    return output_path


def create_zip(file_paths, output_path):
    """将多个文件打包为zip"""
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in file_paths:
            if os.path.exists(f):
                arcname = os.path.basename(f)
                zf.write(f, arcname)
            else:
                print(f"Warning: skip missing file {f}", file=sys.stderr)

    size = os.path.getsize(output_path)
    n = len([f for f in file_paths if os.path.exists(f)])
    print(f"Zip package: {output_path} ({size/1024:.0f}KB, {n} files)")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="表情包打包：zip + 网格预览图")
    parser.add_argument("--input-dir", required=True, help="表情包PNG所在目录")
    parser.add_argument("--output-dir", required=True, help="输出目录（zip和预览图存放位置）")
    args = parser.parse_args()

    if not os.path.isdir(args.input_dir):
        print(f"Error: input dir not found: {args.input_dir}", file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.output_dir, exist_ok=True)

    # 收集所有PNG（排除已有的zip和预览图）
    pngs = sorted(
        os.path.join(args.input_dir, f)
        for f in os.listdir(args.input_dir)
        if f.endswith(".png") and f != "preview_grid.png"
    )

    if not pngs:
        print("No PNG files found in input directory!", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(pngs)} stickers:")
    for p in pngs:
        print(f"  {os.path.basename(p)} ({os.path.getsize(p)/1024:.0f}KB)")

    # 创建zip
    zip_path = os.path.join(args.output_dir, "sticker_pack.zip")
    create_zip(pngs, zip_path)

    # 创建网格预览图
    preview_path = os.path.join(args.output_dir, "preview_grid.png")
    create_grid_preview(pngs, preview_path)

    print(f"\n=== Package complete ===")
    print(f"ZIP: {zip_path}")
    print(f"Preview: {preview_path}")


if __name__ == "__main__":
    main()
