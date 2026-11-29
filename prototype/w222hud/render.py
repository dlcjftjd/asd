"""HUD 모형 그리기 (터미널 글자 / PNG).

순정 W222 HUD의 실제 그림이 아니라, 결정 결과를 눈으로 확인하는 용도의 모형이다.
실차 계기판은 자기 아이콘 세트로 그리므로 표현 가능한 화살표 종류는 벤치 시험에서
따로 확인해야 한다.
"""

from __future__ import annotations

import math
import os
import unicodedata
from pathlib import Path

from .navstate import Maneuver
from .policy import Decision, ShowGuidance

ASCII_ARROW = {
    Maneuver.STRAIGHT: "↑",
    Maneuver.DEPART: "↑",
    Maneuver.LEFT: "←",
    Maneuver.RIGHT: "→",
    Maneuver.SLIGHT_LEFT: "↖",
    Maneuver.SLIGHT_RIGHT: "↗",
    Maneuver.SHARP_LEFT: "↙",
    Maneuver.SHARP_RIGHT: "↘",
    Maneuver.UTURN: "↶",
    Maneuver.KEEP_LEFT: "⇖",
    Maneuver.KEEP_RIGHT: "⇗",
    Maneuver.RAMP_ON_LEFT: "⇖",
    Maneuver.RAMP_ON_RIGHT: "⇗",
    Maneuver.RAMP_OFF_LEFT: "⇖",
    Maneuver.RAMP_OFF_RIGHT: "⇗",
    Maneuver.ROUNDABOUT: "⟳",
    Maneuver.TOLLGATE: "⊓",
    Maneuver.WAYPOINT: "◆",
    Maneuver.DESTINATION: "⚑",
    Maneuver.DESTINATION_LEFT: "⚑",
    Maneuver.DESTINATION_RIGHT: "⚑",
    Maneuver.UNKNOWN: " ",
}

# 화살표 방향(도, 위=0, 시계방향+)
_ANGLE = {
    Maneuver.STRAIGHT: 0,
    Maneuver.DEPART: 0,
    Maneuver.LEFT: -90,
    Maneuver.RIGHT: 90,
    Maneuver.SLIGHT_LEFT: -45,
    Maneuver.SLIGHT_RIGHT: 45,
    Maneuver.SHARP_LEFT: -135,
    Maneuver.SHARP_RIGHT: 135,
    Maneuver.KEEP_LEFT: -25,
    Maneuver.KEEP_RIGHT: 25,
    Maneuver.RAMP_ON_LEFT: -30,
    Maneuver.RAMP_ON_RIGHT: 30,
    Maneuver.RAMP_OFF_LEFT: -30,
    Maneuver.RAMP_OFF_RIGHT: 30,
    Maneuver.TOLLGATE: 0,
    Maneuver.DESTINATION_LEFT: -90,
    Maneuver.DESTINATION_RIGHT: 90,
}


def ascii_frame(d: Decision, vehicle_speed: int | None = None) -> str:
    speed = f"{vehicle_speed:>3} km/h" if vehicle_speed is not None else "  -- km/h"
    if isinstance(d, ShowGuidance):
        arrow = ASCII_ARROW.get(d.maneuver, "?")
        if d.maneuver is Maneuver.ROUNDABOUT and d.roundabout_exit_clock:
            arrow += f"{d.roundabout_exit_clock}"
        line1 = f"{arrow:<3} {d.distance_text:<7} {speed}"
        line2 = d.road_text[:24]
        line3 = d.info_text[:24]
        tag = "SIM" if d.simulation_only else "INJ"
    else:
        line1, line2, line3, tag = f"    {'':<7} {speed}", "(순정 표시 유지)", d.reason[:24], "OEM"
    w = 30
    rows = [line1, line2, line3]
    out = ["┌" + "─" * w + "┐ " + tag]
    out += ["│" + _pad(r, w) + "│" for r in rows]
    out.append("└" + "─" * w + "┘")
    return "\n".join(out)


def _pad(s: str, w: int) -> str:
    # 한글은 터미널에서 두 칸을 차지한다
    width = sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in s)
    return s + " " * max(0, w - width)


_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansKR-Bold.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "C:/Windows/Fonts/malgunbd.ttf",
    "/usr/share/fonts/opentype/unifont/unifont.otf",
]


def _font(size: int, path: str | None):
    from PIL import ImageFont

    for p in [path] + _FONT_CANDIDATES if path else _FONT_CANDIDATES:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _draw_arrow(draw, cx: int, cy: int, size: int, m: Maneuver, color) -> None:
    if m is Maneuver.UTURN:
        r = size * 0.35
        draw.arc([cx - r, cy - r - size * 0.1, cx + r, cy + r - size * 0.1], 180, 360, fill=color, width=10)
        draw.line([cx + r, cy - size * 0.1, cx + r, cy + size * 0.45], fill=color, width=10)
        x = cx - r
        draw.line([x, cy - size * 0.1, x, cy + size * 0.25], fill=color, width=10)
        draw.polygon([(x - 18, cy + 0.2 * size), (x + 18, cy + 0.2 * size), (x, cy + 0.45 * size)], fill=color)
        return
    if m is Maneuver.ROUNDABOUT:
        r = size * 0.28
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=8)
        draw.line([cx, cy + r, cx, cy + size * 0.5], fill=color, width=10)
        return
    if m in (Maneuver.DESTINATION, Maneuver.WAYPOINT):
        draw.line([cx - 20, cy - size * 0.4, cx - 20, cy + size * 0.4], fill=color, width=8)
        draw.polygon([(cx - 20, cy - size * 0.4), (cx + 40, cy - size * 0.25), (cx - 20, cy - size * 0.1)], fill=color)
        return
    ang = math.radians(_ANGLE.get(m, 0))
    # 줄기(아래에서 중심까지) + 회전 방향 머리
    base = (cx, cy + size * 0.45)
    mid = (cx, cy)
    tip = (cx + math.sin(ang) * size * 0.42, cy - math.cos(ang) * size * 0.42)
    draw.line([base, mid], fill=color, width=12)
    draw.line([mid, tip], fill=color, width=12)
    hx, hy = math.sin(ang), -math.cos(ang)
    px, py = -hy, hx
    head = 22
    draw.polygon(
        [
            (tip[0] + hx * head, tip[1] + hy * head),
            (tip[0] + px * head, tip[1] + py * head),
            (tip[0] - px * head, tip[1] - py * head),
        ],
        fill=color,
    )


def png_frame(d: Decision, path: Path, vehicle_speed: int | None = None, font: str | None = None) -> Path:
    from PIL import Image, ImageDraw

    W, H = 640, 240
    img = Image.new("RGB", (W, H), (8, 10, 14))
    dr = ImageDraw.Draw(img)
    hud = (120, 220, 255)
    warn = (255, 196, 64)
    big, mid, small = _font(54, font), _font(30, font), _font(22, font)

    if vehicle_speed is not None:
        dr.text((W - 30, 24), f"{vehicle_speed}", font=big, fill=(235, 235, 235), anchor="ra")
        dr.text((W - 30, 86), "km/h", font=small, fill=(160, 160, 160), anchor="ra")

    if isinstance(d, ShowGuidance):
        _draw_arrow(dr, 100, 112, 150, d.maneuver, hud)
        if d.maneuver is Maneuver.ROUNDABOUT and d.roundabout_exit_clock:
            dr.text((100, 112), str(d.roundabout_exit_clock), font=small, fill=hud, anchor="mm")
        dr.text((200, 40), d.distance_text, font=big, fill=hud)
        dr.text((200, 112), d.road_text, font=mid, fill=(220, 220, 220))
        if d.info_text:
            dr.text((200, 166), d.info_text, font=mid, fill=warn)
        tag = "SIMULATION (미검증 매핑)" if d.simulation_only else "INJECT"
    else:
        dr.text((40, 70), "순정 표시 유지", font=mid, fill=(200, 200, 200))
        reason = d.reason if len(d.reason) <= 30 else d.reason[:29] + "…"
        dr.text((40, 120), reason, font=small, fill=(150, 150, 150))
        tag = "PASSTHROUGH"
    dr.text((12, H - 30), tag, font=small, fill=(110, 110, 110))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def contact_sheet(paths: list[Path], out: Path, cols: int = 3) -> Path:
    from PIL import Image

    if not paths:
        raise ValueError("no frames")
    ims = [Image.open(p) for p in paths]
    w, h = ims[0].size
    rows = math.ceil(len(ims) / cols)
    sheet = Image.new("RGB", (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6), (40, 40, 40))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    sheet.save(out)
    return out
