# EPS 저장 시험: 접수 전송을 막고 내려받은 ZIP을 풀어 EPS를 Ghostscript로 그림으로 만든다. 사용: python test_eps.py
import os, sys, zipfile, subprocess, io
from playwright.sync_api import sync_playwright
here = os.path.dirname(os.path.abspath(__file__)); outd = os.path.join(here, "eps_test")
GS = r"C:\Program Files\gs\gs10.08.0\bin\gswin64c.exe"
cases = [("s", "T", ""), ("l", "T", ""), ("w", "W", "b1"), ("wl", "W", "b1")]
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for size, k, t in cases:
        ctx = b.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True); page = ctx.new_page()
        page.route("**/script.google.com/**", lambda r: r.abort())
        page.on("pageerror", lambda e: print("오류", e)); page.on("dialog", lambda d: (print("알림창:", d.message), d.accept()))
        page.goto(f"http://localhost:8770/keyring/?size={size}&side=1&set=1&ono=EPS-{size}"); page.wait_for_timeout(1000)
        page.click(f'#pick .pk[data-k="{k}"][data-t="{t}"]'); page.wait_for_timeout(400)
        page.set_input_files("#fileCards", [os.path.join(here, "tpl", "c1.jpg")]); page.wait_for_timeout(1200)
        page.click("#saveBtn"); page.wait_for_timeout(700); page.click("#pvOk"); page.wait_for_timeout(300)
        page.fill("#oname", "시험")
        with page.expect_download(timeout=90000) as dl:
            page.click("#expAll")
        data = open(dl.value.path(), "rb").read()
        z = zipfile.ZipFile(io.BytesIO(data))
        for n in z.namelist():
            if n.endswith(".eps"):
                eb = z.read(n, pwd=b"123123"); fn = os.path.join(outd, f"{size}_{n}")
                open(fn, "wb").write(eb)
                png = fn[:-4] + ".png"
                r = subprocess.run([GS, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-dEPSCrop", "-sDEVICE=png16m", "-r150", f"-sOutputFile={png}", fn], capture_output=True, text=True)
                print(size, n, len(eb)//1024, "KB", "gs", r.returncode, (r.stderr or "")[:200])
                print("   ", [l for l in eb[:900].decode("latin1").splitlines() if "BoundingBox" in l])
        ctx.close()
    b.close()
