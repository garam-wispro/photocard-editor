# 초록 배경(#00FF00) 스티커 모음 그림에서 장식을 낱개로 잘라 배경 투명 PNG로 저장한다.
# usage: python cut_stickers.py <sheet.png> <out_dir> <prefix> [3x2]
# 결과: <prefix>_01.png … 와 번호를 적은 한눈에 보기(<prefix>_번호.jpg)
import sys, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

src, out, pre = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
im = Image.open(src).convert("RGB"); a = np.asarray(im).astype(np.float32)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
gx = g - np.maximum(r, b)                      # 초록이 얼마나 강한가
alpha = np.clip(1 - (gx - 40) / 90, 0, 1)      # 40 이하 = 장식, 130 이상 = 배경, 사이는 반투명
# 초록 번짐 지우기: 초록을 빨강·파랑 중 큰 값으로 누른다
g2 = np.minimum(g, np.maximum(r, b) + 10)
rgb = np.stack([r, g2, b], -1)
mask = alpha > .5
mask = ndimage.binary_opening(mask, iterations=2)
lab, n = ndimage.label(ndimage.binary_dilation(mask, iterations=6))
objs = ndimage.find_objects(lab)
H, W = mask.shape; kept = []
for i, sl in enumerate(objs):
    ys, xs = sl; area = (lab[sl] == i + 1).sum()
    if area < 400: continue
    y0, y1, x0, x1 = max(ys.start - 4, 0), min(ys.stop + 4, H), max(xs.start - 4, 0), min(xs.stop + 4, W)
    sel = (lab[y0:y1, x0:x1] == i + 1)
    al = (alpha[y0:y1, x0:x1] * sel * 255).astype(np.uint8)
    rgba = np.dstack([rgb[y0:y1, x0:x1].astype(np.uint8), al])
    kept.append(((y0 + y1) / 2, (x0 + x1) / 2, rgba, (x0, y0, x1, y1)))
if len(sys.argv) > 4:   # 격자 모드(예: 3x2): 칸마다 조각을 하나로 묶어 칸 순서(왼쪽 위부터)로 번호를 매긴다
    gc, gr = map(int, sys.argv[4].split("x")); cells = {}
    for cy, cx, rgba, box in kept:
        k = int(cy * gr // H) * gc + int(cx * gc // W); cells.setdefault(k, []).append(box)
    kept = []
    for k in sorted(cells):
        x0 = min(b[0] for b in cells[k]); y0 = min(b[1] for b in cells[k]); x1 = max(b[2] for b in cells[k]); y1 = max(b[3] for b in cells[k])
        al = (alpha[y0:y1, x0:x1] * (lab[y0:y1, x0:x1] > 0) * 255).astype(np.uint8)
        kept.append((k + 1, 0, np.dstack([rgb[y0:y1, x0:x1].astype(np.uint8), al]), (x0, y0, x1, y1)))  # 첫 칸 = 칸 번호
else: kept.sort(key=lambda k: (round(k[0] / 120), k[1]))
sheet = im.copy(); d = ImageDraw.Draw(sheet)
for j, (c0, _, rgba, box) in enumerate(kept, 1):
    if len(sys.argv) > 4: j = c0
    Image.fromarray(rgba).save(os.path.join(out, f"{pre}_{j}.png" if len(sys.argv) > 4 else f"{pre}_{j:02d}.png"))
    d.rectangle(box, outline=(0, 0, 0), width=3); d.text((box[0] + 6, box[1] + 4), str(j), fill=(0, 0, 0))
sheet.save(os.path.join(out, f"{pre}_번호.jpg"), quality=88)
print(pre, len(kept), [k[2].shape[:2] for k in kept])
