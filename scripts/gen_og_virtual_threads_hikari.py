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
f_domain = ImageFont.truetype(UNI, 30)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.rounded_rectangle([48, 44, W - 48, H - 44], radius=24, fill=CARD)

d.text((118, 92), "Spring Boot 4.2  \u00b7  Virtual Threads", font=f_eyebrow, fill=BLUE)

d.text((118, 158), "platform: 60/60 ok", font=f_title, fill=GREEN)
d.text((118, 226), "virtual:  8/60 ok, 52 timeout", font=f_title, fill=RED)

d.text((118, 322), "60 tasks  \u00b7  8 connections  \u00b7  JDK 21", font=f_sub, fill=GRAY)

d.text((118, 388), "maxPending  platform=3   virtual=57", font=f_code, fill=AMBER)
d.text((118, 430), "pool never grew; threads stopped being the limit", font=f_code, fill=GRAY)

d.text((118, 512), "aikitguides.com  \u00b7  2026", font=f_domain, fill=GRAY)

out = "/Users/zhouyao/Documents/GitHub/ai-kit-guides/public/og-spring-boot-virtual-threads-hikari.jpg"
img.save(out, "JPEG", quality=84, progressive=True, optimize=True)
print("saved", out)
