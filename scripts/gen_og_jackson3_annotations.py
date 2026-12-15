from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
BG = (15, 23, 42)
CARD = (30, 41, 59)
BLUE = (96, 165, 250)
WHITE = (248, 250, 252)
GRAY = (148, 163, 184)
GREEN = (74, 222, 128)
AMBER = (251, 191, 36)
RED = (248, 113, 113)

BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
MONO = "/System/Library/Fonts/SFNSMono.ttf"
UNI = "/Library/Fonts/Arial Unicode.ttf"

f_eyebrow = ImageFont.truetype(BOLD, 30)
f_title = ImageFont.truetype(BOLD, 50)
f_sub = ImageFont.truetype(UNI, 30)
f_code = ImageFont.truetype(MONO, 26)
f_domain = ImageFont.truetype(UNI, 28)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.rounded_rectangle([48, 44, W - 48, H - 44], radius=24, fill=CARD)

d.text((118, 92), "Spring Boot 4  \u00b7  Jackson 3", font=f_eyebrow, fill=BLUE)

d.text((118, 158), "J2 annotation compiles,", font=f_title, fill=WHITE)
d.text((118, 222), "J3 mapper ignores it", font=f_title, fill=RED)

d.text((118, 322), "7-case probe  \u00b7  Boot 4.2.0", font=f_sub, fill=GRAY)

d.text((118, 392), "@JsonNaming  \u2192  unitPrice (not unit_price)", font=f_code, fill=AMBER)
d.text((118, 436), "@JsonSerialize  \u2192  bean internals leak", font=f_code, fill=AMBER)
d.text((118, 480), "smoke test  \u2192  still GREEN", font=f_code, fill=GREEN)

d.text((118, 548), "aikitguides.com  \u00b7  2026", font=f_domain, fill=GRAY)

out = "/Users/zhouyao/Documents/GitHub/ai-kit-guides/public/og-jackson3-annotations-silent.jpg"
img.save(out, "JPEG", quality=82, progressive=True, optimize=True)

import os
print("saved:", out, os.path.getsize(out), "bytes")
for label, text, font in [
    ("t1", "J2 annotation compiles,", f_title),
    ("t2", "J3 mapper ignores it", f_title),
    ("c1", "@JsonNaming  \u2192  unitPrice (not unit_price)", f_code),
    ("c2", "@JsonSerialize  \u2192  bean internals leak", f_code),
]:
    print(label, round(d.textlength(text, font=font)))
