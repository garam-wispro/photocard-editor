# Generate images in web ChatGPT (agent Chrome on 9333), one prompt at a time, save each as PNG.
# usage: python gpt_img.py <out_dir> <name1>=<prompt_file1> [<name2>=<prompt_file2> ...]
import base64, os, sys, time
from playwright.sync_api import sync_playwright

out_dir = sys.argv[1]
jobs = [(a.split("=") + [""])[:3] for a in sys.argv[2:]]
os.makedirs(out_dir, exist_ok=True)

JS_IMGS = """() => [...document.querySelectorAll('main img')]
  .filter(i => i.naturalWidth >= 900 && /^(생성된 이미지|Generated image)/.test(i.alt || ''))   // 생성된 그림만(첨부한 그림은 alt가 '사용자 첨부 파일'이나 파일 이름)
  .map(i => i.src)"""
JS_FETCH = """async (src) => { const r = await fetch(src); const b = await r.blob();
  return await new Promise(res => { const f = new FileReader(); f.onload = () => res(f.result.split(',')[1]); f.readAsDataURL(b); }); }"""

with sync_playwright() as pw:
    ctx = pw.chromium.connect_over_cdp("http://127.0.0.1:9333").contexts[0]
    page = ctx.new_page()
    page.goto("https://chatgpt.com/", wait_until="domcontentloaded")
    time.sleep(7)
    for name, pfile, att in jobs:
        prompt = open(pfile, encoding="utf-8-sig").read().strip()
        if os.environ.get("NEWCHAT"):   # 장마다 새 대화(같은 대화에서 이어 만들면 앞 그림을 새 그림으로 잘못 집는 일이 있었음)
            page.goto("https://chatgpt.com/", wait_until="domcontentloaded"); time.sleep(7)
        before = set(page.evaluate(JS_IMGS))
        if att:
            files = att.split(";")   # 여러 장이면 여러 장을 받는 입력칸을 고른다(첫 칸은 '사진 찍기'라 한 장만 받음)
            page.locator('input[type="file"][multiple]' if len(files) > 1 else 'input[type="file"]').first.set_input_files(files); time.sleep(9)
        box = page.locator('div.ProseMirror[contenteditable="true"]:visible, #prompt-textarea:visible').first
        box.click(); box.fill(prompt); time.sleep(1)
        sb = page.locator('button[data-testid="send-button"], button[aria-label*="보내기"], button[aria-label*="Send"]')
        sb.first.click() if sb.count() else page.keyboard.press("Enter")
        t0, got, stable = time.time(), None, 0
        while time.time() - t0 < 420:
            time.sleep(6)
            new = [s for s in page.evaluate(JS_IMGS) if s not in before]
            busy = page.locator('button[data-testid="stop-button"]').count() > 0
            if new and not busy and time.time() - t0 > 30:
                stable += 1
                if stable >= 2:
                    got = new[-1]; break
            else:
                stable = 0
        if not got:
            tail = page.locator("main").inner_text()[-400:].replace("\n", " ")
            print("FAIL", name, "|", tail); continue
        try:
            data = base64.b64decode(page.evaluate(JS_FETCH, got))
        except Exception:
            data = ctx.request.get(got).body()
        path = os.path.join(out_dir, name + ".png")
        open(path, "wb").write(data)
        print("OK", name, len(data), round(time.time() - t0), "s")
    print("URL", page.url)
