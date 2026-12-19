#!/usr/bin/env python3
"""Generate the 7 emotion icons and the launcher icon for the app.

Run from anywhere:  python3 tools/make_icons.py
Needs Pillow (PIL).
"""
import math
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app", "res")

COLORS = {
    "happy": "#FFC83D",
    "sad": "#5B9BF0",
    "angry": "#F0564A",
    "fear": "#9B6DD6",
    "surprise": "#FF8A3D",
    "disgust": "#6FBF73",
    "neutral": "#A9B4C0",
}
DARK = (43, 43, 51, 255)


def shade(hex_color, factor):
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    if factor < 1:
        r, g, b = (int(v * factor) for v in (r, g, b))
    else:
        r, g, b = (int(v + (255 - v) * (factor - 1)) for v in (r, g, b))
    return (r, g, b, 255)


def draw_emotion(emotion, size=512):
    """Draw one flat emoji-style face on a transparent square."""
    S = size
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    color = COLORS[emotion]
    pad = int(0.04 * S)
    # soft drop shadow + main face circle
    d.ellipse((pad + int(0.02 * S), pad + int(0.035 * S), S - pad + int(0.02 * S), S - pad + int(0.035 * S)),
              fill=(0, 0, 0, 45))
    face = (pad, pad, S - pad, S - pad)
    d.ellipse(face, fill=color, outline=shade(color, 0.72), width=int(0.028 * S))
    # subtle top-left shine
    shine = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shine)
    ds.ellipse((int(0.14 * S), int(0.10 * S), int(0.52 * S), int(0.34 * S)), fill=(255, 255, 255, 36))
    img = Image.alpha_composite(img, shine)
    d = ImageDraw.Draw(img)

    lw = max(2, int(0.052 * S))          # stroke width for mouth/brows
    eye_x = [0.37 * S, 0.63 * S]
    eye_y = 0.43 * S
    er = 0.062 * S

    def dot(cx, cy, r, fill=DARK):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)

    def glint(cx, cy, r):
        dot(cx - r * 0.32, cy - r * 0.32, r * 0.28, (255, 255, 255, 220))

    def line(p1, p2, width=lw, fill=DARK):
        d.line((p1[0], p1[1], p2[0], p2[1]), fill=fill, width=width)
        for p in (p1, p2):
            r = width / 2.0
            d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=fill)

    def arc(box, start, end, width=lw):
        x0, y0, x1, y1 = box
        d.arc((x0, y0, x1, y1), start=start, end=end, fill=DARK, width=width)
        # round the arc ends for a friendlier look
        for ang in (start, end):
            a = math.radians(ang)
            cx = (x0 + x1) / 2 + (x1 - x0) / 2 * math.cos(a)
            cy = (y0 + y1) / 2 + (y1 - y0) / 2 * math.sin(a)
            r = width / 2.0
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=DARK)

    if emotion == "happy":
        for cx in eye_x:
            dot(cx, eye_y, er)
            glint(cx, eye_y, er)
        arc((0.29 * S, 0.44 * S, 0.71 * S, 0.80 * S), 18, 162)
        # soft brows
        arc((0.27 * S, 0.24 * S, 0.46 * S, 0.36 * S), 200, 340, int(lw * 0.7))
        arc((0.54 * S, 0.24 * S, 0.73 * S, 0.36 * S), 200, 340, int(lw * 0.7))

    elif emotion == "sad":
        for cx in eye_x:
            dot(cx, eye_y, er)
            glint(cx, eye_y, er)
        # sad angled eyebrows
        line((0.26 * S, 0.36 * S), (0.43 * S, 0.29 * S), int(lw * 0.9))
        line((0.74 * S, 0.36 * S), (0.57 * S, 0.29 * S), int(lw * 0.9))
        # frown
        arc((0.33 * S, 0.62 * S, 0.67 * S, 0.90 * S), 200, 340)
        # tear
        drop = (0.66 * S, 0.55 * S, 0.71 * S, 0.62 * S)
        d.ellipse(drop, fill=(190, 230, 255, 235))

    elif emotion == "angry":
        for cx in eye_x:
            dot(cx, eye_y + 0.015 * S, er * 0.92)
            glint(cx, eye_y + 0.015 * S, er * 0.92)
        # angry V-shaped eyebrows
        line((0.24 * S, 0.27 * S), (0.44 * S, 0.37 * S), int(lw * 1.05))
        line((0.76 * S, 0.27 * S), (0.56 * S, 0.37 * S), int(lw * 1.05))
        # open shouting mouth / frown
        arc((0.32 * S, 0.60 * S, 0.68 * S, 0.90 * S), 200, 340, int(lw * 1.05))
        # clenched teeth hint
        d.rectangle((0.41 * S, 0.74 * S, 0.59 * S, 0.80 * S), fill=(255, 255, 255, 235))
        line((0.41 * S, 0.77 * S), (0.59 * S, 0.77 * S), max(2, int(0.015 * S)), DARK)

    elif emotion == "fear":
        for cx in eye_x:
            dot(cx, eye_y, 0.082 * S, (255, 255, 255, 240))
            dot(cx, eye_y, 0.045 * S, DARK)
            dot(cx - 0.016 * S, eye_y - 0.016 * S, 0.014 * S, (255, 255, 255, 240))
        # raised worried brows
        arc((0.26 * S, 0.24 * S, 0.45 * S, 0.34 * S), 200, 340, int(lw * 0.8))
        arc((0.55 * S, 0.24 * S, 0.74 * S, 0.34 * S), 200, 340, int(lw * 0.8))
        # grimace
        d.rounded_rectangle((0.34 * S, 0.66 * S, 0.66 * S, 0.80 * S), radius=int(0.05 * S), fill=DARK)
        # teeth
        for i in range(4):
            x = 0.38 * S + i * 0.065 * S
            d.rectangle((x, 0.675 * S, x + 0.045 * S, 0.735 * S), fill=(255, 255, 255, 235))

    elif emotion == "surprise":
        for cx in eye_x:
            dot(cx, eye_y, 0.080 * S, (255, 255, 255, 240))
            dot(cx, eye_y, 0.043 * S, DARK)
            dot(cx - 0.015 * S, eye_y - 0.015 * S, 0.013 * S, (255, 255, 255, 240))
        # high raised eyebrows
        arc((0.27 * S, 0.20 * S, 0.45 * S, 0.31 * S), 200, 340, int(lw * 0.75))
        arc((0.55 * S, 0.20 * S, 0.73 * S, 0.31 * S), 200, 340, int(lw * 0.75))
        # O mouth
        d.ellipse((0.435 * S, 0.56 * S, 0.565 * S, 0.78 * S), fill=DARK)
        d.ellipse((0.465 * S, 0.66 * S, 0.535 * S, 0.745 * S), fill=(120, 45, 50, 255))

    elif emotion == "disgust":
        # narrowed eyes
        for cx in eye_x:
            line((cx - 0.07 * S, eye_y), (cx + 0.07 * S, eye_y), int(lw * 0.95))
            dot(cx, eye_y, 0.04 * S)
        # one brow raised, one lowered
        line((0.25 * S, 0.33 * S), (0.44 * S, 0.35 * S), int(lw * 0.85))
        line((0.56 * S, 0.29 * S), (0.75 * S, 0.26 * S), int(lw * 0.85))
        # wavy mouth
        pts = []
        for i in range(40):
            t = i / 39.0
            x = 0.32 * S + t * 0.36 * S
            y = 0.70 * S + math.sin(t * math.pi * 3) * 0.045 * S
            pts.append((x, y))
        d.line(pts, fill=DARK, width=lw, joint="curve")
        for p in (pts[0], pts[-1]):
            r = lw / 2.0
            d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=DARK)
        # tongue
        d.ellipse((0.50 * S, 0.735 * S, 0.60 * S, 0.81 * S), fill=(240, 120, 130, 255))

    else:  # neutral
        for cx in eye_x:
            dot(cx, eye_y, er * 0.95)
            glint(cx, eye_y, er * 0.95)
        line((0.27 * S, 0.34 * S), (0.43 * S, 0.34 * S), int(lw * 0.8))
        line((0.57 * S, 0.34 * S), (0.73 * S, 0.34 * S), int(lw * 0.8))
        line((0.37 * S, 0.71 * S), (0.63 * S, 0.71 * S))

    return img


def draw_launcher(size=512):
    S = size
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # rounded dark background
    d.rounded_rectangle((0, 0, S, S), radius=int(0.22 * S), fill=(28, 32, 44, 255))
    # subtle inner gradient bands
    for i in range(6):
        a = 10 + i * 3
        y0 = int(0.02 * S + i * 0.04 * S)
        d.rounded_rectangle((int(0.03 * S), y0, int(0.97 * S), y0 + int(0.34 * S)),
                            radius=int(0.18 * S), fill=(70, 90, 130, a))
    # camera frame corners hint
    col = (255, 255, 255, 230)
    m = int(0.105 * S)
    arm = int(0.10 * S)
    w = int(0.028 * S)
    for (x, y, dx, dy) in [(m, m, 1, 1), (S - m, m, -1, 1), (m, S - m, 1, -1), (S - m, S - m, -1, -1)]:
        d.line((x, y, x + dx * arm, y), fill=col, width=w)
        d.line((x, y, x, y + dy * arm), fill=col, width=w)
    face = draw_emotion("happy", size=int(0.66 * S))
    img.alpha_composite(face, (int(0.17 * S), int(0.17 * S)))
    return img


def main():
    os.makedirs(os.path.join(RES, "drawable-nodpi"), exist_ok=True)
    # emotion icons (192 px, used in the overlay)
    for emo in COLORS:
        icon = draw_emotion(emo, 512).resize((192, 192), Image.LANCZOS)
        icon.save(os.path.join(RES, "drawable-nodpi", f"emotion_{emo}.png"))
    # launcher icon for all densities
    master = draw_launcher(512)
    for name, px in [("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)]:
        folder = os.path.join(RES, f"mipmap-{name}")
        os.makedirs(folder, exist_ok=True)
        master.resize((px, px), Image.LANCZOS).save(os.path.join(folder, "ic_launcher.png"))
    print("Icons written to", RES)


if __name__ == "__main__":
    main()
