"""生成 se-manager 应用图标（纸卡 + 「库」+ 黄铜细框，光栅版）。

只在需要调整图标时手动运行，产物已随仓库提交：

    python packaging/icons/make_icons.py

依赖 Pillow（不在仓库依赖里，需要时自装）：pip install pillow。
SVG 母版在 frontend/public/icon.svg，本脚本负责位图 / ICO 那一侧。
"""

from __future__ import annotations

import argparse
import contextlib
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ICON_DIR = Path(__file__).resolve().parent
WEB_PUBLIC = ICON_DIR.parents[1] / "frontend" / "public"

CANVAS = 1024
RADIUS = 230
PAPER_TOP = (252, 247, 236)
PAPER_BOTTOM = (240, 229, 205)
INK = (34, 31, 25)
BRASS = (154, 107, 34)
FRAME_INSET = 60
FRAME_RADIUS = 172
FRAME_WIDTH = 7
GLYPH = "库"
RULE_BOX = (422, 800, 602, 828)

ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)
FAVICON_SIZES = (16, 32, 48)

FONT_CANDIDATES = (
    "C:/Windows/Fonts/NotoSerifSC-VF.ttf",
    "C:/Windows/Fonts/SourceHanSerifSC-Bold.otf",
    "C:/Windows/Fonts/simsun.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
)


def pick_font() -> Path:
    for candidate in FONT_CANDIDATES:
        path = Path(candidate)
        if path.is_file():
            return path
    raise SystemExit("找不到中文字体，请在 FONT_CANDIDATES 里补一条本地路径")


def vertical_gradient(size: int) -> Image.Image:
    """一像素列竖条纹再放大，避免逐像素循环。"""
    column = Image.new("RGB", (1, size))
    draw = ImageDraw.Draw(column)
    for y in range(size):
        t = y / (size - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(PAPER_TOP, PAPER_BOTTOM, strict=True))
        draw.point((0, y), fill=color)
    return column.resize((size, size), Image.BILINEAR).convert("RGBA")


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def glyph_layer(height: int, weight: int, probe: int, font_path: Path) -> Image.Image:
    """把字符渲染成按墨迹裁切的位图。

    probe 是超采样倍数：大尺寸靠它抹平边缘锯齿；16-24px 直接按目标尺寸出图，
    缩小反而会把笔画糊成一团灰。
    """
    font = ImageFont.truetype(str(font_path), max(height * probe, 8))
    with contextlib.suppress(OSError):  # 静态字体没有可变轴，用默认字重
        font.set_variation_by_axes([weight])
    canvas = Image.new("RGBA", (height * probe * 2, height * probe * 2), (0, 0, 0, 0))
    ImageDraw.Draw(canvas).text(
        (canvas.width / 2, canvas.height / 2), GLYPH, font=font, fill=INK, anchor="mm"
    )
    ink = canvas.crop(canvas.getbbox())
    return ink.resize(
        (max(1, round(ink.width / probe)), max(1, round(ink.height / probe))), Image.LANCZOS
    )


def size_treatment(size: int) -> tuple[float, int, int, int, bool]:
    """返回 (字面高度占比, 字重, 超采样倍数, 细框透明度, 是否加下款横杠)。

    小尺寸放大字面、加重字重，并保留细框把纸卡从浅色背景里拎出来；
    「库」笔画密，16px 必须独占字面才认得出，横杠只能在 ≥64 出现。
    """
    if size <= 24:
        return 0.55, 680, 1, 150, False
    if size <= 63:
        return 0.46, 650, 2, 108, False
    return 0.42, 650, 8, 108, True


def render(size: int, font_path: Path) -> Image.Image:
    unit = size / CANVAS
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    image.paste(vertical_gradient(size), (0, 0), rounded_mask(size, round(RADIUS * unit)))

    ratio, weight, probe, alpha, with_rule = size_treatment(size)
    inset = max(1, round(FRAME_INSET * unit))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        [inset, inset, size - 1 - inset, size - 1 - inset],
        radius=max(1, round(FRAME_RADIUS * unit)),
        outline=(*BRASS, alpha),
        width=max(1, round(FRAME_WIDTH * unit)),
    )

    glyph = glyph_layer(round(size * ratio), weight, probe, font_path)
    center_y = size * (0.486 if with_rule else 0.5)
    image.alpha_composite(
        glyph,
        (round(size / 2 - glyph.width / 2), round(center_y - glyph.height / 2)),
    )

    if with_rule:
        draw = ImageDraw.Draw(image)
        left, top, right, bottom = (round(value * unit) for value in RULE_BOX)
        draw.rounded_rectangle(
            [left, top, right, bottom], radius=max(1, round(14 * unit)), fill=BRASS
        )
    return image


def save_ico(path: Path, sizes: tuple[int, ...], font_path: Path) -> None:
    images = [render(size, font_path) for size in sizes]
    images[-1].save(
        path,
        format="ICO",
        sizes=[(image.width, image.height) for image in images],
        append_images=images[:-1],
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="生成 se-manager 图标位图与 ICO")
    parser.add_argument("--font", help="中文字体路径，默认自动查找")
    args = parser.parse_args(argv)

    font_path = Path(args.font) if args.font else pick_font()
    WEB_PUBLIC.mkdir(parents=True, exist_ok=True)
    save_ico(ICON_DIR / "se-manager.ico", ICO_SIZES, font_path)
    render(1024, font_path).save(ICON_DIR / "se-manager-1024.png")
    render(256, font_path).save(ICON_DIR / "se-manager-256.png")
    save_ico(WEB_PUBLIC / "favicon.ico", FAVICON_SIZES, font_path)
    print("已生成图标: " + str(ICON_DIR / "se-manager.ico") + " （字体 " + font_path.name + "）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
