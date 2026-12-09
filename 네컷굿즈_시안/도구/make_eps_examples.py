# 모양별 EPS 제작 예시: 에디터(localhost:8770)로 모양마다 만들어 내려받고(접수 전송 막음), EPS와 그림(PNG)·한눈에 보기 판을 만든다
import os, io, zipfile, subprocess
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont
here = os.path.dirname(os.path.abspath(__file__)); outd = os.path.join(os.path.dirname(here), "EPS_예시"); os.makedirs(outd, exist_ok=True)
GS = r"C:\Program Files\gs\gs10.08.0\bin\gswin64c.exe"; photos = [os.path.join(here, "tpl", f"c{i}.jpg") for i in range(1, 7)]
# (파일 이름, size, side, 고르기 카드 k, 틀 id, 배경색, 뒷면 사진 여부)
cases = [("01_작게_사진그대로", "s", 1, "T", "", None, False), ("02_작게_네컷", "s", 1, "T", "s4", None, False), ("03_작게_세컷_분홍", "s", 1, "T", "s3", "#fce7f3", False),
         ("04_작게_두컷", "s", 1, "T", "s2", None, False), ("05_크게_한컷글씨", "l", 1, "T", "p1", "#fce7f3", False), ("06_크게_테두리한컷", "l", 1, "T", "b1", None, False),
         ("07_작게_네컷_양면", "s", 2, "T", "s4", None, True),
         ("08_넓게_사진그대로", "w", 1, "W", "", None, False), ("09_넓게_네컷2x2", "w", 1, "W", "g4", None, False), ("10_넓게_6컷", "w", 1, "W", "g6", None, False),
         ("11_넓게_뮤직", "w", 1, "W", "music", None, False), ("12_넓게_인스타", "w", 1, "W", "insta", None, False), ("13_넓게_배경화면", "w", 1, "W", "lock", None, False),
         ("14_넓게가로_두컷", "wl", 1, "W", "s2", None, False), ("15_넓게가로_한컷글씨", "wl", 1, "W", "p1", "#fce7f3", False), ("16_넓게가로_테두리한컷", "wl", 1, "W", "b1", None, False)]
made = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for nm, size, side, k, t, bg, back in cases:
        ctx = b.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True); page = ctx.new_page()
        page.route("**/script.google.com/**", lambda r: r.abort())
        page.on("pageerror", lambda e: print("오류", nm, e)); page.on("dialog", lambda d: (print("알림창", nm, d.message), d.accept()))
        page.goto(f"http://localhost:8770/keyring/?size={size}&side={side}&set=1&ono=EX-{nm[:2]}"); page.wait_for_timeout(1000)
        page.click(f'#pick .pk[data-k="{k}"][data-t="{t}"]'); page.wait_for_timeout(400)
        page.set_input_files("#fileCards", photos if t else photos[:1]); page.wait_for_timeout(2000)
        if bg:
            try: page.click(f'#tplBg button[data-b="{bg}"]', timeout=3000); page.wait_for_timeout(300); page.keyboard.press("Escape")
            except Exception as e: print("배경색 못 바꿈", nm)
        if back:
            page.click('#sideSeg button[data-side="back"]'); page.wait_for_timeout(400)
            page.set_input_files("#fileCards", [photos[4]]); page.wait_for_timeout(1500)
        page.click("#saveBtn"); page.wait_for_timeout(800); page.click("#pvOk"); page.wait_for_timeout(300); page.fill("#oname", "예시")
        with page.expect_download(timeout=120000) as dl: page.click("#expAll")
        z = zipfile.ZipFile(io.BytesIO(open(dl.value.path(), "rb").read()))
        for n in sorted(z.namelist()):
            if not n.endswith(".eps"): continue
            face = "앞면" if "앞면" in n else "뒷면"; fn = os.path.join(outd, f"{nm}_{face}.eps"); open(fn, "wb").write(z.read(n, pwd=b"123123"))
            png = fn[:-4] + "_사진칼선.png"; wpng = fn[:-4] + "_화이트판.png"; tmp = os.path.join(outd, "_tmp.eps")
            open(tmp, "wb").write(open(fn, "rb").read().replace(b"fill grestore", b"newpath grestore", 1))  # 화이트 판만 빼고 그린 확인용
            gs = lambda src, dst: subprocess.run([GS, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-dEPSCrop", "-sDEVICE=png16m", "-r200", f"-sOutputFile={dst}", src], capture_output=True, text=True)
            r = gs(tmp, png); gs(fn, wpng); os.remove(tmp)
            print(nm, face, os.path.getsize(fn)//1024, "KB", "렌더" if r.returncode == 0 else "렌더 실패 " + r.stderr[:100]); made.append((f"{nm[3:]} {face}" if back else nm[3:], png))
        ctx.close()
    b.close()
# 한눈에 보기 판(그림 사이 여백, 이름 표시) — 검토용
font = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 22); ims = [(l, Image.open(p).convert("RGB")) for l, p in made]
cols, gap, lab = 6, 40, 40; rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
W = max(sum(im.width for _, im in r) + gap * (len(r) + 1) for r in rows); H = sum(max(im.height for _, im in r) + lab + gap for r in rows) + gap
sheet = Image.new("RGB", (W, H), (236, 236, 240)); d = ImageDraw.Draw(sheet); y = gap
for r in rows:
    x = gap; rh = max(im.height for _, im in r)
    for l, im in r: d.text((x, y), l.replace("_", " "), fill=(30, 30, 30), font=font); sheet.paste(im, (x, y + lab)); x += im.width + gap
    y += rh + lab + gap
sheet.save(os.path.join(outd, "00_한눈에보기.png")); print("판", sheet.size, len(made), "장")
