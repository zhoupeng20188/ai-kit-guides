from PIL import Image, ImageDraw, ImageFont
import os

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
f_code = ImageFont.truetype(MONO, 25)
f_domain = ImageFont.truetype(UNI, 28)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.rounded_rectangle([48, 44, W - 48, H - 44], radius=24, fill=CARD)

d.text((118, 92), "AGENTS.md  \u00b7  Claude Code  \u00b7  Spring Boot 4.2", font=f_eyebrow, fill=BLUE)

d.text((118, 158), "Stale AGENTS.md:", font=f_title, fill=WHITE)
d.text((118, 222), "agent shipped camelCase", font=f_title, fill=RED)

d.text((118, 318), "12 headless runs  \u00b7  1 drift  \u00b7  all tests green", font=f_sub, fill=GRAY)

d.text((118, 386), "GET /orders/42          \u2192  order_id", font=f_code, fill=WHITE)
d.text((118, 428), "GET /orders/42/summary  \u2192  customerName", font=f_code, fill=AMBER)
d.text((118, 470), "mvn test                \u2192  BUILD SUCCESS", font=f_code, fill=GREEN)

d.text((118, 548), "aikitguides.com  \u00b7  2026", font=f_domain, fill=GRAY)

out = "/Users/zhouyao/Documents/GitHub/ai-kit-guides/public/og-stale-agents-md-claude-code.jpg"
img.save(out, "JPEG", quality=82, progressive=True, optimize=True)
print("saved:", out, os.path.getsize(out), "bytes")
for label, text, font in [
    ("t1", "Stale AGENTS.md:", f_title),
    ("t2", "agent shipped camelCase", f_title),
    ("s1", "12 headless runs  \u00b7  1 drift  \u00b7  all tests green", f_sub),
    ("c1", "GET /orders/42          \u2192  order_id", f_code),
    ("c2", "GET /orders/42/summary  \u2192  customerName", f_code),
    ("c3", "mvn test                \u2192  BUILD SUCCESS", f_code),
]:
    print(label, round(d.textlength(text, font=font)))
