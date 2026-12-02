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
f_title = ImageFont.truetype(BOLD, 54)
f_sub = ImageFont.truetype(UNI, 32)
f_code = ImageFont.truetype(MONO, 27)
f_domain = ImageFont.truetype(UNI, 30)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.rounded_rectangle([48, 44, W - 48, H - 44], radius=24, fill=CARD)

d.text((118, 92), "Spring Boot 4.2  \u00b7  Redirects", font=f_eyebrow, fill=BLUE)

d.text((118, 158), "4.1.2: absolute URL", font=f_title, fill=WHITE)
d.text((118, 232), "4.2.0: /target", font=f_title, fill=GREEN)

d.text((118, 336), "8 cases  \u00b7  4.1.2 vs 4.2.0 GA", font=f_sub, fill=GRAY)

d.text((118, 400), "contract test  \u2192  pinned=false", font=f_code, fill=GREEN)
d.text((118, 442), "smoke test  \u2192  /target, still green", font=f_code, fill=RED)

d.text((118, 512), "aikitguides.com  \u00b7  2026", font=f_domain, fill=GRAY)

out = "/Users/forever/github/ai-kit-guides/public/og-spring-boot-4-2-relative-redirects.jpg"
img.save(out, "JPEG", quality=84, progressive=True, optimize=True)

for label, text, font in [
    ("eyebrow", "Spring Boot 4.2  \u00b7  Redirects", f_eyebrow),
    ("t1", "4.1.2: absolute URL", f_title),
    ("t2", "4.2.0: /target", f_title),
    ("sub", "8 cases  \u00b7  4.1.2 vs 4.2.0 GA", f_sub),
    ("code1", "contract test  \u2192  pinned=false", f_code),
    ("code2", "smoke test  \u2192  /target, still green", f_code),
]:
    print(label, round(d.textlength(text, font=font)))
