# 인기 검색어 테마 스티커(꾸밈틀_그림\낱개kw\q<번호>_1~6.png)를 에디터용 keyring\tpl\q<번호>_n.webp로. to_webp.py와 같은 크기 규칙(1번 = 위 장식 380px, 나머지 190px)
import glob, os
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); src = os.path.join(here, "..", "꾸밈틀_그림", "낱개kw"); dst = os.path.join(here, "..", "..", "keyring", "tpl")
n = 0
for p in glob.glob(os.path.join(src, "q*_[1-6].png")):
    b = os.path.basename(p)[:-4]; im = Image.open(p); mx = 380 if b.endswith("_1") else 190; s = min(1, mx / max(im.size))
    if s < 1: im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    im.save(os.path.join(dst, b + ".webp"), "WEBP", quality=85, method=6); n += 1
print(n, "개", sum(os.path.getsize(f) for f in glob.glob(os.path.join(dst, "q*.webp"))) // 1024, "KB")
