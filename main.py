"""Eight Arms, One Ramen Pot.

Draws one square illustration with the standard library only: a focused
octopus chef in a headband running a busy ramen counter, every arm busy.
Writes /output/entry.png (1024x1024).
"""
import math
import struct
import zlib
from pathlib import Path

W = H = 1024
OUTPUT = Path("/output/entry.png")


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, color, alpha=1.0):
        # Clamp blending so callers can pass slightly loose values safely.
        alpha = max(0.0, min(1.0, alpha))
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - alpha) + color[k] * alpha)

    def vgrad(self, top, bottom, y0=0, y1=H):
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0 - 1)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            row = bytes(c) * W
            self.px[y * W * 3:(y + 1) * W * 3] = row

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                self.set(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            if ry == 0:
                continue
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            for x in range(int(cx - dx), int(cx + dx) + 1):
                self.set(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, r, width, color, alpha=1.0):
        for y in range(int(cy - r - width), int(cy + r + width) + 1):
            for x in range(int(cx - r - width), int(cx + r + width) + 1):
                d = math.hypot(x - cx, y - cy)
                if r - width / 2 <= d <= r + width / 2:
                    self.set(x, y, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    self.set(x, y, color, alpha)

    def capsule(self, x0, y0, x1, y1, width, color, alpha=1.0):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color, alpha)

    def curve(self, pts, width, color, alpha=1.0):
        # Catmull-Rom through pts, drawn as tapering capsules.
        ext = [pts[0]] + list(pts) + [pts[-1]]
        total = []
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i:i + 4]
            for j in range(24):
                t = j / 24
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                total.append((x, y))
        total.append(pts[-1])
        n = len(total)
        for i in range(n - 1):
            w = width * (1 - 0.45 * i / n)
            self.capsule(total[i][0], total[i][1], total[i + 1][0],
                         total[i + 1][1], w, color, alpha)

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(self.px[y * W * 3:(y + 1) * W * 3])
                       for y in range(H))

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 6))
               + chunk(b"IEND", b""))
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(png)


# palette
CREAM = (255, 243, 214)
WALL_TOP = (146, 64, 44)
WALL_BOT = (94, 38, 30)
WOOD = (122, 72, 40)
WOOD_D = (84, 46, 26)
RED = (198, 52, 44)
RED_D = (150, 34, 34)
SKIN = (238, 128, 116)
SKIN_D = (205, 92, 88)
SKIN_L = (252, 176, 150)
INK = (43, 30, 34)
BROTH = (240, 178, 84)
NOODLE = (250, 220, 150)
GREEN = (86, 160, 84)
WHITE = (255, 252, 246)


def steam(c, x, y, scale=1.0, alpha=0.55):
    for k, dx in enumerate((-26, 0, 26)):
        pts = [(x + dx * scale, y),
               (x + (dx - 16) * scale, y - 52 * scale),
               (x + (dx + 16) * scale, y - 104 * scale),
               (x + dx * scale, y - 156 * scale)]
        c.curve(pts, 13 * scale, WHITE, alpha * (0.75 + 0.12 * k))


def bowl(c, cx, cy, r, broth=BROTH):
    c.ellipse(cx, cy + r * 0.52, r * 0.55, r * 0.14, (0, 0, 0), 0.18)
    # body: half-ellipse bowl with rim
    for y in range(int(cy), int(cy + r * 0.78)):
        t = (y - cy) / (r * 0.78)
        dx = r * math.sqrt(max(0.0, 1 - t * t * 0.92))
        for x in range(int(cx - dx), int(cx + dx) + 1):
            shade = 0.82 + 0.18 * (1 - abs(x - cx) / max(1, dx))
            c.set(x, y, tuple(int(v * shade) for v in (44, 74, 110)))
    c.ellipse(cx, cy, r, r * 0.30, (58, 96, 140))
    c.ellipse(cx, cy, r * 0.92, r * 0.25, broth)
    # noodle swirls
    for k in range(5):
        a = k * 1.25
        c.ring(cx + math.cos(a) * r * 0.42, cy + math.sin(a) * r * 0.11,
               r * 0.20, 5, NOODLE, 0.9)
    # egg half and scallions
    c.ellipse(cx + r * 0.48, cy - r * 0.05, r * 0.20, r * 0.13, WHITE)
    c.ellipse(cx + r * 0.48, cy - r * 0.05, r * 0.10, r * 0.07, (245, 166, 35))
    for k in range(9):
        a = k * 2.4
        c.circle(cx - r * 0.45 + math.cos(a) * r * 0.2,
                 cy + math.sin(a) * r * 0.08, 5, GREEN)
    # foot
    c.rect(int(cx - r * 0.34), int(cy + r * 0.74), int(cx + r * 0.34),
           int(cy + r * 0.86), (34, 56, 86))


def tentacle(c, pts, width=44):
    c.curve([(x, y + 7) for x, y in pts], width, SKIN_D)
    c.curve(pts, width, SKIN)
    c.curve([(x - width * 0.16, y - width * 0.16) for x, y in pts],
            width * 0.42, SKIN_L, 0.75)
    # suckers near the tip
    tip = pts[-1]
    prev = pts[-2]
    for k in range(1, 5):
        t = k / 5
        x = tip[0] + (prev[0] - tip[0]) * t * 0.55
        y = tip[1] + (prev[1] - tip[1]) * t * 0.55
        c.circle(x, y + width * 0.18, width * (0.16 - 0.02 * k), CREAM, 0.9)


def draw():
    c = Canvas()
    c.vgrad(WALL_TOP, WALL_BOT, 0, 760)
    c.vgrad((70, 34, 28), (46, 22, 20), 760, H)
    # warm glow behind the chef
    for r in range(430, 60, -26):
        c.circle(512, 470, r, (255, 190, 110), 0.045)
    # noren curtain across the top
    for i in range(6):
        x0 = i * 172 - 8
        c.rect(x0, 0, x0 + 158, 150, (52, 78, 116))
        c.rect(x0, 138, x0 + 158, 150, (38, 58, 88))
        c.circle(x0 + 79, 74, 34, CREAM, 0.92)
        c.ring(x0 + 79, 74, 34, 6, RED, 0.9)
        c.circle(x0 + 79, 74, 12, RED)
    # hanging lanterns
    for lx in (118, 906):
        c.capsule(lx, 150, lx, 216, 5, INK)
        c.ellipse(lx, 278, 58, 66, (250, 196, 92))
        for k in (-36, -18, 0, 18, 36):
            c.curve([(lx + k, 218), (lx + k * 1.25, 278), (lx + k, 338)],
                    4, (214, 140, 54), 0.8)
        c.rect(lx - 24, 206, lx + 24, 222, RED_D)
        c.rect(lx - 24, 334, lx + 24, 350, RED_D)
        c.capsule(lx, 350, lx, 392, 5, RED)
    # shelf with jars behind
    c.rect(56, 452, 300, 470, WOOD_D)
    c.rect(724, 452, 968, 470, WOOD_D)
    for jx, jc in [(96, (222, 120, 60)), (160, (120, 170, 90)), (224, (200, 70, 60)),
                   (764, (200, 70, 60)), (828, (222, 160, 70)), (892, (110, 150, 180))]:
        c.rect(jx, 396, jx + 46, 452, jc)
        c.rect(jx - 3, 384, jx + 49, 398, WOOD)
        c.ellipse(jx + 23, 424, 14, 17, CREAM, 0.85)

    # ---- octopus body ----
    c.ellipse(512, 726, 238, 66, (0, 0, 0), 0.22)          # shadow
    # back arms first (behind body)
    tentacle(c, [(392, 600), (268, 540), (196, 430), (214, 330)], 46)   # lid arm
    tentacle(c, [(632, 600), (762, 528), (842, 428), (824, 322)], 46)   # towel arm
    # head dome
    c.ellipse(512, 512, 196, 212, SKIN)
    c.ellipse(512, 452, 168, 158, SKIN_L, 0.55)
    c.ellipse(428, 392, 62, 44, (255, 205, 185), 0.8)       # shine
    for sx, sy in [(382, 470), (404, 520), (640, 478), (618, 528), (512, 356)]:
        c.circle(sx, sy, 13, SKIN_D, 0.55)                  # spots
    # chef coat / apron
    c.polygon([(392, 640), (632, 640), (676, 800), (348, 800)], WHITE)
    c.polygon([(392, 640), (512, 724), (632, 640), (600, 612), (512, 676),
               (424, 612)], (238, 232, 222))
    c.capsule(512, 724, 512, 800, 6, (205, 196, 182))
    for by in (742, 772):
        c.circle(488, by, 7, INK)
        c.circle(536, by, 7, INK)
    c.rect(348, 786, 676, 800, RED)                          # apron strap
    # headband with knot and tails
    c.polygon([(322, 414), (702, 414), (712, 478), (312, 478)], RED)
    c.polygon([(322, 414), (702, 414), (706, 440), (318, 440)], (222, 84, 72))
    c.circle(512, 446, 30, CREAM)
    c.ring(512, 446, 30, 6, RED_D)
    c.circle(512, 446, 11, RED)
    c.polygon([(700, 430), (782, 386), (764, 462), (706, 472)], RED_D)
    c.polygon([(700, 452), (788, 452), (742, 518), (702, 480)], RED)
    # face: focused eyes, brows, cheeks, determined mouth
    for ex in (440, 584):
        c.ellipse(ex, 548, 34, 40, WHITE)
        c.circle(ex + (8 if ex < 512 else -8), 556, 17, INK)
        c.circle(ex + (14 if ex < 512 else -2), 548, 6, WHITE)
    c.capsule(398, 496, 478, 516, 13, INK)                   # brows angled in
    c.capsule(626, 496, 546, 516, 13, INK)
    c.ellipse(396, 606, 34, 20, (246, 140, 130), 0.85)
    c.ellipse(628, 606, 34, 20, (246, 140, 130), 0.85)
    c.curve([(478, 632), (512, 620), (546, 632)], 10, (150, 52, 52))
    c.circle(512, 592, 9, SKIN_D, 0.8)                       # nose bump

    # ---- front arms, each with a job ----
    # 1: ladle over the big pot (left)
    tentacle(c, [(404, 668), (300, 660), (232, 606), (238, 540)], 44)
    # 2: chopsticks lifting noodles (right, high)
    tentacle(c, [(620, 668), (724, 636), (788, 560), (776, 478)], 44)
    # 3: serving a bowl toward the viewer (left low)
    tentacle(c, [(420, 724), (318, 764), (252, 812)], 42)
    # 4: sprinkling scallions (right low)
    tentacle(c, [(604, 724), (706, 756), (782, 806)], 42)
    # 5 & 6: two arms on the counter edge, ready
    tentacle(c, [(452, 776), (420, 838), (448, 884)], 40)
    tentacle(c, [(572, 776), (604, 838), (576, 884)], 40)

    # props in the back arms: pot lid and towel
    c.ellipse(214, 318, 66, 26, (150, 156, 166))
    c.ellipse(214, 306, 40, 20, (186, 192, 202))
    c.circle(214, 292, 13, INK)
    c.polygon([(796, 322), (856, 322), (866, 446), (806, 446)], (240, 236, 226))
    c.rect(800, 356, 860, 372, (90, 140, 190))
    c.rect(803, 404, 863, 420, (90, 140, 190))

    # ---- counter ----
    c.rect(0, 812, W, 852, WOOD)
    c.rect(0, 812, W, 824, (158, 98, 56))
    c.rect(0, 852, W, H, WOOD_D)
    for gx in range(64, W, 128):
        c.rect(gx, 852, gx + 5, H, (66, 36, 20))
    # big stock pot on the left of the counter
    c.ellipse(238, 806, 128, 24, (0, 0, 0), 0.25)
    c.rect(126, 664, 350, 806, (120, 128, 140))
    c.rect(126, 664, 160, 806, (150, 158, 170))
    c.rect(316, 664, 350, 806, (92, 100, 114))
    c.ellipse(238, 664, 112, 30, (166, 174, 186))
    c.ellipse(238, 664, 98, 24, BROTH)
    for k in range(6):
        a = k * 1.05
        c.ring(238 + math.cos(a) * 52, 664 + math.sin(a) * 11, 20, 5, NOODLE, 0.9)
    c.ring(126, 724, 22, 10, (80, 88, 102))
    c.ring(350, 724, 22, 10, (80, 88, 102))
    steam(c, 238, 640, 1.05, 0.6)
    # ladle from arm 1 into the pot
    c.capsule(238, 540, 262, 648, 11, WOOD)
    c.ellipse(266, 660, 30, 16, (170, 176, 188))
    c.ellipse(266, 656, 24, 11, BROTH)

    # chopsticks + lifted noodles from arm 2
    c.capsule(776, 478, 700, 606, 9, (70, 44, 28))
    c.capsule(792, 492, 726, 612, 9, (70, 44, 28))
    for k in range(7):
        x = 700 + k * 5
        c.curve([(x, 604), (x - 8, 664), (x + 8, 724), (x, 776)], 6, NOODLE)
    bowl(c, 724, 800, 96)
    steam(c, 724, 772, 0.62, 0.45)

    # served bowl (arm 3) and scallion bowl (arm 4)
    bowl(c, 252, 884, 104)
    steam(c, 252, 852, 0.7, 0.5)
    bowl(c, 782, 884, 104)
    steam(c, 782, 852, 0.7, 0.5)
    for k in range(10):                                      # falling scallions
        c.circle(782 + (k % 5 - 2) * 22, 812 + (k // 5) * 26, 6, GREEN)
    # center bowl right in front of the chef
    bowl(c, 512, 902, 118)
    steam(c, 512, 866, 0.8, 0.55)
    # chopsticks resting on the center bowl
    c.capsule(596, 862, 700, 800, 8, (70, 44, 28))
    c.capsule(606, 876, 706, 818, 8, (70, 44, 28))
    # egg halves and chili oil dish on the counter
    c.ellipse(96, 902, 40, 18, (52, 84, 124))
    c.ellipse(84, 894, 18, 12, WHITE)
    c.circle(84, 894, 7, (245, 166, 35))
    c.ellipse(110, 896, 18, 12, WHITE)
    c.circle(110, 896, 7, (245, 166, 35))
    c.ellipse(928, 902, 40, 18, (52, 84, 124))
    c.ellipse(928, 898, 30, 12, (206, 64, 40))
    c.circle(918, 896, 5, (240, 120, 70))
    c.circle(938, 900, 5, (240, 120, 70))
    # sparkle of a busy, happy kitchen
    for sx, sy, sr in [(168, 250, 14), (856, 236, 16), (330, 196, 11),
                       (694, 196, 11), (96, 560, 12), (928, 560, 12)]:
        c.polygon([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28),
                   (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
                   (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28),
                   (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28)],
                  (255, 226, 150), 0.9)
    return c


def main():
    """Render the scene and save it to the entry output path."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    draw().save(OUTPUT)


if __name__ == "__main__":
    main()
