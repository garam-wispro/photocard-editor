# 테마 칩(왼쪽 패널의 작은 동그라미)에 넣는 대표 장식을 한 장으로 묶는다: keyring\tpl\chips.webp (칸 96px, 8열).
# 첫 화면에서 테마마다 큰 스티커를 따로 받지 않게 하려는 것(따로 받으면 약 1MB). 순서는 에디터 원본의 CHIPS와 같아야 한다 — 테마를 더하면 이 목록 끝에 붙이고 다시 돌린다.
import os
from PIL import Image
IDS = "dStraw,dCheck,k31,k17,k2,k23,k6,k9,k28,k8,k22,k33,k10,k30,k3,k7,k5,k20,k25,k16,k24,k4".split(",") + [f"q{i}" for i in range(1, 17)]
tpl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "keyring", "tpl"); C, COLS = 96, 8
S = Image.new("RGBA", (C * COLS, C * ((len(IDS) + COLS - 1) // COLS)), (0, 0, 0, 0))
for n, i in enumerate(IDS):
    im = Image.open(os.path.join(tpl, {"dStraw": "straw_bow", "dCheck": "ch_bow"}.get(i, i + "_1") + ".webp")).convert("RGBA"); im.thumbnail((C - 6, C - 6), Image.LANCZOS)
    S.paste(im, ((n % COLS) * C + (C - im.width) // 2, (n // COLS) * C + (C - im.height) // 2))
S.save(os.path.join(tpl, "chips.webp"), "WEBP", quality=82, method=6)
print(len(IDS), "개", os.path.getsize(os.path.join(tpl, "chips.webp")) // 1024, "KB"); print(",".join(IDS))
