"""App Store screenshots (6.9", 1320x2868, zh-Hant) for 麻將戰績.

Raw screens come from the web build with seeded demo data (scratch Playwright script):
raw/ at 440x956 @3x (iPhone 6.9"), raw-ipad/ at 1032x1376 @2x (iPad 13").
Output: zh-Hant/ (iPhone, 1320x2868) and zh-Hant-ipad/ (2064x2752), plus sheet*.png.
Usage: python3 marketing/store-screenshots/gen_store_shots.py
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
# name: (raw dir, out dir, canvas W, H, caption size, caption top, shot scale, shot top, corner radius)
DEVICES = {
    "iphone": ("raw", "zh-Hant", 1320, 2868, 124, 190, 0.68, 660, 64),
    "ipad": ("raw-ipad", "zh-Hant-ipad", 2064, 2752, 150, 170, 0.72, 640, 48),
}
PAPER = (244, 238, 225, 255)   # 米紙 --paper
INK = (32, 28, 24, 255)        # 墨 --ink
RED = (192, 57, 43, 255)       # 唯一的紅 --red
FONT = ("/System/Library/Fonts/Supplemental/Songti.ttc", 2)  # Songti TC Bold

# (raw file, line 1 in ink, line 2 in red[, devices]) — default: all devices
SHOTS = [
    ("1_calendar.png", "這個月手氣", "一眼看完"),
    ("2_stats.png", "勝率、連勝", "半年趨勢都清楚"),
    # iPad's stats page already shows 牌友同場統計 without scrolling, so this one is iPhone-only
    ("6_rivals.png", "跟誰同桌最常贏", "牌友勝率一目了然", {"iphone"}),
    ("4_add.png", "十秒記一局", "散場前就記好"),
    ("3_players.png", "自動備份＋匯出", "換機也帶得走"),
]


def load(size):
    return ImageFont.truetype(FONT[0], size, index=FONT[1])


# PIL silently draws a tofu box for characters the font lacks. Fail loudly instead.
def assert_glyphs(text):
    f = load(64)
    tofu = bytes(f.getmask("\U0010FFFD"))
    missing = [c for c in text if not c.isspace() and bytes(f.getmask(c)) == tofu]
    if missing:
        raise SystemExit(f"font {FONT[0]}#{FONT[1]} lacks {missing!r} in {text!r}")


_probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))


def make(dev, raw, l1, l2):
    raw_dir, _, W, H, fsize, y, sc, py, rad = DEVICES[dev]
    assert_glyphs(l1 + l2)
    cv = Image.new("RGBA", (W, H), PAPER)
    d = ImageDraw.Draw(cv)
    f = load(fsize)
    while f.size > 60 and max(_probe.textlength(t, font=f) for t in (l1, l2)) > W - 170:
        f = load(f.size - 4)
    for line, color in ((l1, INK), (l2, RED)):
        d.text(((W - _probe.textlength(line, font=f)) / 2, y), line, font=f, fill=color)
        y += int(f.size * 1.3)
    shot = Image.open(os.path.join(HERE, raw_dir, raw)).convert("RGBA")
    sw, sh = int(shot.width * sc), int(shot.height * sc)
    shot = shot.resize((sw, sh), Image.LANCZOS)
    x = (W - sw) // 2
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw, sh], rad, fill=255)
    shd = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shd).rounded_rectangle([x, py + 22, x + sw, py + sh + 22], rad, fill=(60, 45, 30, 105))
    cv = Image.alpha_composite(cv, shd.filter(ImageFilter.GaussianBlur(38)))
    # hairline border so the paper-coloured app edge separates from the paper background
    ImageDraw.Draw(cv).rounded_rectangle([x - 2, py - 2, x + sw + 1, py + sh + 1], rad + 2, outline=(216, 207, 188, 255), width=3)
    cv.paste(shot, (x, py), mask)
    return cv.convert("RGB")


for dev, (_, out, W, H, *_rest) in DEVICES.items():
    od = os.path.join(HERE, out)
    os.makedirs(od, exist_ok=True)
    imgs = []
    shots = [s[:3] for s in SHOTS if len(s) < 4 or dev in s[3]]
    for i, (raw, l1, l2) in enumerate(shots, 1):
        img = make(dev, raw, l1, l2)
        img.save(os.path.join(od, f"{i:02d}_{raw.split('_', 1)[1]}"))
        imgs.append(img)
    th = 760
    tw = int(W * th / H)
    sheet = Image.new("RGB", (tw * len(imgs), th), (255, 255, 255))
    for i, im in enumerate(imgs):
        sheet.paste(im.resize((tw, th)), (i * tw, 0))
    sheet.save(os.path.join(HERE, "sheet.png" if dev == "iphone" else f"sheet-{dev}.png"))
    print("done ->", od)
