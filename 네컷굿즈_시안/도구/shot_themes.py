# 그림 꾸밈 틀을 에디터에서 골라 사진을 넣고 화면을 찍어 한 장으로 모은다. usage: python shot_themes.py 출력.jpg k31 k17 ...
import os, sys, json, re
from PIL import Image
from playwright.sync_api import sync_playwright
here = os.path.dirname(os.path.abspath(__file__)); U = "http://localhost:8770/keyring/"
cuts = [os.path.join(here, "tpl", f"c{i}.jpg") for i in range(1, 7)]
js = open(os.path.join(here, "..", "꾸밈틀_그림", "tpls20.js"), encoding="utf-8").read()
K = {k: json.loads(v) for k, v in re.findall(r'(k\d+):(\{.*?\})(?=,\n|\}\);)', js)}
outp, ids = sys.argv[1], sys.argv[2:]; shots = []; errs = []
with sync_playwright() as pw:
    b = pw.chromium.launch(); page = b.new_page(viewport={"width": 1400, "height": 1000}); page.on("pageerror", lambda e: errs.append(str(e)))
    page.route("**/script.google.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false}'))
    for k in ids:
        v = K[k]; q = "s" if "t" in v["on"] else "w"; n = v["grid"][0] * v["grid"][1] if "grid" in v else 1
        page.goto(U + f"?size={q}&side=1&set=1&ono=TEST&t=x{k}"); page.wait_for_timeout(900)
        page.click(f'#themeG .tk[data-t="{k}"]'); page.wait_for_timeout(300)
        page.set_input_files("#fileCards", cuts[:n]); page.wait_for_timeout(1500); page.keyboard.press("Escape"); page.wait_for_timeout(500)
        f = os.path.join(here, "pick", f"x_{k}.png"); page.screenshot(path=f, clip=page.locator("#cv").bounding_box()); shots.append(f)
    b.close()
ims = []
for f in shots:
    im = Image.open(f).convert("RGB"); bg = im.getpixel((5, 5)); px = im.load(); W, H = im.size
    xs = [x for x in range(W) if any(abs(sum(px[x, y]) - sum(bg)) > 40 for y in range(0, int(H * .9), 6))]; ys = [y for y in range(int(H * .9)) if any(abs(sum(px[x, y]) - sum(bg)) > 40 for x in range(0, W, 6))]
    im = im.crop((min(xs), min(ys), max(xs), max(ys))); ims.append(im.resize((int(im.width * 700 / im.height), 700)))
s = Image.new("RGB", (sum(i.width for i in ims) + 10 * len(ims) + 10, 720), "#ddd"); x = 10
for i in ims: s.paste(i, (x, 10)); x += i.width + 10
s.save(outp, quality=90); print("errors", errs)
