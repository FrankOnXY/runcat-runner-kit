"""Draw the original Lens Monk animation from its pose and color definitions."""

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw


SCALE = 7
WIDTH, HEIGHT = 52, 36
TRANSPARENT_EDGE = 2
COUNT = 24
FRAME_MS = 32
SLUG = 'lens-monk-run'

INK = '#391E1B'
INK_DARK = '#181923'
GLASS = '#152F32'
GLASS_LIGHT = '#427980'
LENS_GLINT = '#D0F8E6'
SKIN = '#FFC98A'
SKIN_LIGHT = '#FFE0A7'
SKIN_DARK = '#E89254'
ORANGE = '#FA8A29'
ORANGE_LIGHT = '#FFB953'
ORANGE_DARK = '#BF4C20'
ROBE_SHADOW = '#81351F'
SASH = '#FFE5A9'

# One gait cycle per limb, with the opposite limbs half a cycle out of phase.
# A foot travels back on the ground before folding up under the robe.
LEGS = [
    (4.0, 4.0, 8.3, 8.7, 3.1, 0.3),
    (3.1, 4.5, 5.0, 9.0, 3.2, 0.1),
    (0.6, 4.6, 0.4, 9.0, 3.0, 0.1),
    (-3.0, 4.1, -5.1, 8.5, 2.9, 0.8),
    (-4.9, 3.0, -9.4, 6.9, 2.4, 1.9),
    (-4.1, 3.2, -8.1, 0.5, 2.4, -1.0),
    (4.2, 0.25, -1.5, 3.8, 2.8, -0.9),
    (6.0, 2.3, 5.1, 6.7, 3.1, -0.5),
]

ARMS = [
    (-5.8, 4.1, -10.3, 1.5),
    (-5.0, 4.7, -8.1, 1.9),
    (-3.3, 5.9, -3.1, 3.1),
    (-0.5, 5.0, 2.5, 1.5),
    (1.7, 3.9, 6.7, -1.0),
    (0.8, 4.7, 5.5, -0.3),
    (-1.9, 5.9, 0.7, 2.1),
    (-4.8, 4.7, -6.4, 2.3),
]


def gait(poses, phase):
    position = (phase % 1.0) * len(poses)
    index = math.floor(position)
    fraction = position - index
    first, start, end, last = (
        poses[(index + step) % len(poses)] for step in (-1, 0, 1, 2)
    )
    return tuple(
        0.5 * (2 * b + (-a + c) * fraction
               + (2 * a - 5 * b + 4 * c - d) * fraction**2
               + (-a + 3 * b - 3 * c + d) * fraction**3)
        for a, b, c, d in zip(first, start, end, last, strict=True)
    )


class Canvas:
    def __init__(self):
        self.image = Image.new('RGBA', (WIDTH * SCALE, HEIGHT * SCALE))
        self.draw = ImageDraw.Draw(self.image)

    @staticmethod
    def point(point):
        return tuple(round(axis * SCALE) for axis in point)

    def ellipse(self, x, y, rx, ry, color):
        self.draw.ellipse([self.point((x - rx, y - ry)),
                           self.point((x + rx, y + ry))], fill=color)

    def stroke(self, points, width, color):
        self.draw.line([self.point(p) for p in points], fill=color,
                       width=round(width * SCALE), joint='curve')
        for x, y in points:
            self.ellipse(x, y, width / 2, width / 2, color)

    def shape(self, points, fill, outline=None, width=0.95):
        polygon = [points[0]]
        for point in points[1:]:
            if len(point) == 2:
                polygon.append(point)
                continue
            start = polygon[-1]
            p1 = point[:2]
            p2 = point[2:4]
            end = point[4:]
            for i in range(1, 10):
                t = i / 9
                s = 1 - t
                polygon.append(tuple(
                    s**3 * a + 3 * s**2 * t * b + 3 * s * t**2 * c + t**3 * d
                    for a, b, c, d in zip(start, p1, p2, end, strict=True)
                ))
        if outline:
            self.stroke([*polygon, polygon[0]], width * 2, outline)
        self.draw.polygon([self.point(p) for p in polygon], fill=fill)

    def glass(self, x, y, face_width, face_height):
        self.draw.rounded_rectangle(
            [self.point((x, y)), self.point((x + face_width, y + face_height))],
            radius=round(2.0 * SCALE), fill=GLASS, outline=INK_DARK,
            width=round(SCALE * 0.75),
        )


def draw_leg(canvas, hip, phase, near):
    x, y = hip
    kx, ky, ax, ay, tx, ty = gait(LEGS, phase)
    knee = (x + kx, y + ky)
    ankle = (x + ax, min(y + ay, 33.25))
    toe = (ankle[0] + tx, min(ankle[1] + ty, 33.65))
    calf_color = '#F7AD69' if near else '#C97146'
    pants_color = '#BD4D24' if near else '#793728'
    canvas.stroke([hip, knee, ankle], 3.25, INK)
    canvas.stroke([hip, knee], 2.25, pants_color)
    canvas.stroke([knee, ankle], 1.85, calf_color)
    canvas.stroke([ankle, toe], 2.8, INK_DARK)
    canvas.stroke([ankle, toe], 1.7, '#7C5342' if near else '#6B4940')
    canvas.stroke([(ankle[0] + 0.9, ankle[1] + 0.6),
                   (toe[0] - 0.15, toe[1] + 0.45)], 0.65,
                  '#F4C88A' if near else '#BA9170')


def draw_arm(canvas, shoulder, phase, near):
    x, y = shoulder
    ex, ey, hx, hy = gait(ARMS, phase)
    elbow = (x + ex, y + ey)
    hand = (x + hx, y + hy)
    canvas.stroke([shoulder, elbow, hand], 4.15 if near else 3.7, INK)
    canvas.stroke([elbow, hand], 2.80 if near else 2.55,
                  SKIN if near else SKIN_DARK)
    canvas.stroke([shoulder, (elbow[0] * 0.9 + x * 0.1,
                              elbow[1] * 0.9 + y * 0.1)],
                  3.35 if near else 2.80, ORANGE_LIGHT if near else ORANGE_DARK)
    canvas.ellipse(*hand, 1.78, 1.53, INK)
    canvas.ellipse(hand[0] + 0.15, hand[1] - 0.12, 1.12, 0.86,
                   SKIN if near else SKIN_DARK)


def render(index):
    phase = index / COUNT
    angle = phase * math.tau
    # Two impacts and two aerial phases fit one complete stride.
    bob = 0.36 - 0.59 * math.cos(angle * 2 - 0.75)
    lateral = 0.32 * math.sin(angle)
    sway = math.sin(angle - 0.25)
    cx = lateral
    cy = bob
    canvas = Canvas()

    def body(points):
        return [tuple(value + (cx if i % 2 == 0 else cy)
                      for i, value in enumerate(point)) for point in points]

    draw_leg(canvas, (25.1 + cx, 23.1 + cy), phase + 0.5, False)
    draw_arm(canvas, (31.0 + cx, 16.9 + cy), phase + 0.5, False)
    draw_leg(canvas, (24.1 + cx, 23.65 + cy), phase, True)

    # The loose robe hem trails the stride. Its back edge moves independently
    # of the torso so the orange silhouette reads while the legs cross.
    ribbon = math.sin(angle - 0.95)
    canvas.shape(body([
        (25.0, 20.5), (21.5, 18.9, 18.4, 19.3 + ribbon, 14.5, 17.7 + 1.2 * ribbon),
        (15.6, 20.2 + ribbon), (18.5, 22.1 + ribbon, 22.0, 22.0, 25.0, 22.0),
    ]), SASH, INK, 0.56)
    canvas.shape(body([
        (27.4, 16.2), (25.2, 17.4, 22.9, 20.2, 21.6, 22.3),
        (19.6, 23.4, 17.2 + sway, 24.0 + 0.7 * sway, 15.3 + sway, 23.8 - sway),
        (16.0 + sway, 26.4, 18.9, 28.0, 21.4, 27.5),
        (22.7, 27.15, 23.3, 27.15, 24.7, 26.5),
        (26.1, 26.0, 28.0, 24.5, 28.3, 22.8), (27.4, 16.2),
    ]), ORANGE_DARK, INK, 0.75)
    canvas.shape(body([
        (30.7, 13.8), (35.2, 15.5, 34.9, 19.1, 30.9, 22.1),
        (29.2, 23.2, 28.9, 24.3, 28.4, 25.5),
        (25.8, 26.55, 22.2, 26.15, 20.1, 24.8),
        (21.3, 23.8, 22.35, 20.55, 24.6, 17.75),
        (26.3, 15.1, 28.4, 14.0, 30.7, 13.8),
    ]), ORANGE, INK, 0.85)
    canvas.shape(body([
        (30.6, 14.8), (28.9, 15.0, 27.5, 15.9, 26.7, 17.5),
        (25.8, 19.2), (28.5, 18.0), (29.65, 16.9), (31.75, 16.0),
    ]), SASH)
    canvas.stroke(body([(23.0, 23.3), (25.2, 24.1), (27.05, 24.1)]), 0.95, ORANGE_DARK)
    draw_arm(canvas, (28.6 + cx, 17.95 + cy), phase, True)

    # Oversized dark round glasses and a shaved head define Lens Monk at 1x.
    hx = cx + 0.28 * math.sin(angle * 2 - 0.5)
    hy = 0.82 * cy

    def head(points):
        return [tuple(value + (hx if i % 2 == 0 else hy)
                      for i, value in enumerate(point)) for point in points]

    canvas.shape(head([
        (25.7, 9.5), (25.7, 4.3, 29.05, 1.65, 33.0, 1.55),
        (37.2, 1.35, 40.1, 4.75, 40.0, 8.25),
        (40.15, 9.45, 41.55, 10.05, 41.45, 11.15),
        (41.4, 11.95, 40.2, 11.9, 39.85, 12.25),
        (39.55, 14.8, 37.55, 16.1, 35.45, 16.25),
        (32.2, 16.65, 28.75, 15.2, 27.1, 12.5),
        (26.1, 11.65, 25.65, 10.55, 25.7, 9.5),
    ]), SKIN, INK, 0.92)
    canvas.shape(head([
        (27.2, 8.0), (27.4, 5.7, 30.55, 2.85, 33.6, 2.65),
        (35.3, 2.5, 36.6, 3.25, 37.05, 3.8),
        (32.0, 3.45, 30.1, 6.65, 29.75, 8.05), (27.2, 8.0),
    ]), SKIN_LIGHT)
    canvas.shape(head([
        (27.2, 11.65), (29.7, 13.5, 32.45, 16.1, 36.7, 15.2),
        (35.5, 16.15, 33.4, 16.0, 31.5, 15.35),
        (28.9, 14.5, 28.1, 13.35, 27.2, 11.65),
    ]), SKIN_DARK)
    canvas.ellipse(27.15 + hx, 10.05 + hy, 1.85, 1.80, INK)
    canvas.ellipse(27.26 + hx, 9.98 + hy, 1.13, 1.08, SKIN)
    canvas.stroke(head([(27.95, 8.45), (31.0, 8.75)]), 1.25, INK_DARK)
    canvas.stroke(head([(34.3, 9.15), (36.55, 8.95)]), 1.3, INK_DARK)
    canvas.glass(29.8 + hx, 7.32 + hy, 5.65, 4.9)
    canvas.glass(36.35 + hx, 7.0 + hy, 5.0, 4.4)
    canvas.stroke(head([(30.85, 9.43), (32.0, 8.41), (33.3, 8.41)]), 0.86, LENS_GLINT)
    glint = 0.65 * max(0.0, math.cos(angle - 1.4)) ** 6
    canvas.stroke(head([(37.30, 8.75), (38.25, 7.94), (39.12 + glint, 7.94)]),
                  0.77, GLASS_LIGHT)
    canvas.stroke(head([(36.1, 13.15), (37.23, 13.5), (38.27, 13.04)]), 0.72, INK)
    frame = canvas.image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    # Remove near-transparent resampling halos while keeping anti-aliased edges.
    frame.putalpha(frame.getchannel("A").point(lambda value: value if value >= 12 else 0))
    return frame


def main(output):
    from runnerkit.archive import from_directory, preview

    runner_dir = output / SLUG
    frames_dir = runner_dir / "frames"
    frames_dir.mkdir(parents=True)
    frames = [render(index) for index in range(COUNT)]
    bounds = [frame.getchannel("A").getbbox() for frame in frames]
    left = max(0, min(bound[0] for bound in bounds) - TRANSPARENT_EDGE)
    right = min(WIDTH, max(bound[2] for bound in bounds) + TRANSPARENT_EDGE)

    for index, frame in enumerate(frames):
        frame.crop((left, 0, right, HEIGHT)).save(
            frames_dir / f"{SLUG}-frame-{index}.png", optimize=True
        )
    metadata = {
        "author": "Lens Monk (FrankIndie)",
        "displayName": {
            "en": "Lens Monk Run", "de": "Lens Monk läuft", "es": "Lens Monk corre",
            "fr": "Lens Monk en course", "ja": "走る鏡僧", "ko": "달리는 鏡僧",
            "ru": "Бегущий Lens Monk", "vi": "Lens Monk chạy bộ",
            "zh-Hans": "镜僧跑步", "zh-Hant": "鏡僧跑步",
        },
        "type": "color",
        "tags": ["human", "fitness"],
    }
    (runner_dir / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    runner = from_directory(runner_dir)
    preview(runner, runner_dir / "preview.png", FRAME_MS)
    print(f"{runner.images[0].width}x{HEIGHT}, {COUNT} frames, {FRAME_MS} ms per frame")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
