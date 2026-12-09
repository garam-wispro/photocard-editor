# 낱개 스티커(낱개20\<id>_1~6.png)를 에디터용 keyring\tpl\<id>_n.webp로(1번 = 위 장식은 380px, 나머지 190px — 600dpi 인쇄 크기에 맞춘 값)
import glob, os, sys
from PIL import Image
src = os.path.join(os.path.dirname(__file__), "..", "꾸밈틀_그림", "낱개20"); dst = os.path.join(os.path.dirname(__file__), "..", "..", "keyring", "tpl")
n = 0
for p in glob.glob(os.path.join(src, "k*_[1-6].png")):
    b = os.path.basename(p)[:-4]; im = Image.open(p); mx = 380 if b.endswith("_1") else 190; s = min(1, mx / max(im.size))
    if s < 1: im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    im.save(os.path.join(dst, b + ".webp"), "WEBP", quality=85, method=6); n += 1
print(n, "개", sum(os.path.getsize(f) for f in glob.glob(os.path.join(dst, "k*.webp"))) // 1024, "KB")
