import re
# 변환된 키링 에디터의 '모양 고르기 창'과 결제 옵션 고정(크기·단면/양면·1개/2개 세트·주문 수량)을 화면에서 눌러 본다.
# 미리보기 서버(8770)가 떠 있어야 하고, 시험 사진은 tpl\c1~c6.jpg 를 쓴다.
import io, os, zipfile
from PIL import Image
from playwright.sync_api import sync_playwright

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, "pick"); os.makedirs(out, exist_ok=True)
cuts = [os.path.join(here, "tpl", f"c{i}.jpg") for i in range(1, 7)]
U = "http://localhost:8770/keyring/"
N = {"": 1, "s4": 4, "s3": 3, "s2": 2, "g4": 4, "g6": 6, "music": 1, "insta": 1, "lock": 1, "p1": 1, "b1": 1, "dStraw": 4, "dStar": 4, "dClassic": 4, "dButter": 1, "dCheck": 4, "dPola": 1, "dNap": 6}
errs, res = [], []
def ok(name, cond, extra=""):
    res.append((name, bool(cond))); print(("통과 " if cond else "실패 ") + name, extra)

with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
    page = ctx.new_page(); page.on("pageerror", lambda e: errs.append(str(e))); page.on("dialog", lambda d: (errs.append("alert: " + d.message), d.accept()))
    page.route("**/script.google.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false}'))
    vis = lambda: page.locator("#pick").is_visible()
    msg = lambda: page.locator("#pickMsg").inner_text()
    now = lambda: page.locator("#shapeNow").inner_text()
    pk = lambda k, t: page.click(f'#pick .pk[data-k="{k}"][data-t="{t}"]')
    chip = lambda g, s: page.click(f'#pickG button[data-g="{g}"][data-s="{s}"]')
    setq = lambda q: page.click(f'#pickQ button[data-q="{q}"]')
    go = lambda q: (page.goto(U + q), page.wait_for_timeout(900))
    photo = lambda n=1: (page.set_input_files("#fileCards", cuts[:n]), page.wait_for_timeout(1100))
    dis = lambda sel: page.locator(sel).is_disabled()
    note = lambda: page.locator("#paidNote").inner_text()

    # 1) 옵션이 없는 링크: 창이 먼저 뜨고, 옵션(크기·면·구성)을 다 고르기 전에는 못 고른다
    go("?ono=TEST&t=a")
    ok("처음에 고르기 창이 뜬다", vis()); ok("카드 23장", page.locator("#pick .pk").count() == 23)
    ok("옵션 단추 6개 + 구성 2개", page.locator("#pickG button").count() == 6 and page.locator("#pickQ .pq button").count() == 2)
    ok("닫기 단추 없음(처음)", not page.locator("#pickClose").is_visible())
    page.screenshot(path=os.path.join(out, "1_처음.png"))
    pk("W", "music"); ok("옵션 먼저 안내", "먼저" in msg() and vis(), msg())
    chip("W", 2); ok("띠 카드가 흐려진다", page.locator('#pick .pk.dim').count() == 10)
    pk("W", "music"); ok("구성(1개·2개 세트)도 골라야 한다", "먼저" in msg() and vis(), msg())
    setq(1); pk("T", "s4"); ok("다른 크기 모양은 안 골라진다", "작게" in msg() and vis(), msg())
    pk("W", "music"); page.wait_for_timeout(400)
    ok("고르면 창이 닫힌다", not vis()); ok("모양 표시: 넓게·양면·1개·뮤직", all(x in now() for x in ("넓게", "양면", "1개", "뮤직")), now())
    ok("양면: 앞·뒷면 단추 보임", page.locator("#sideSeg").is_visible() and page.locator("#commonBack").is_visible())
    ok("가로 단추 잠김(뮤직)", dis('#rotSeg button[data-o="wideL"]') and page.locator("#rotNote").is_visible())
    photo(); page.screenshot(path=os.path.join(out, "2_뮤직.png"))
    ok("1개: 수량 표시", "결제 수량 1개" in note() and "지금 1개" in note(), note())
    ok("1개: 수량 더하기·키링 추가 잠김", dis("#qPlus") and dis("#cAdd") and dis("#qMinus"))
    # 다시 열기: 고른 카드·옵션 표시, 닫기 단추
    page.click("#pickOpen"); ok("다시 열면 고른 카드 표시", page.locator('#pick .pk.on').count() == 1 and page.locator('#pick .pk.on').get_attribute("data-t") == "music")
    ok("다시 열면 고른 옵션 표시", page.locator("#pickG button.on").get_attribute("data-s") == "2" and page.locator("#pickQ .pq button.on").get_attribute("data-q") == "1")
    ok("닫기 단추 보임", page.locator("#pickClose").is_visible()); pk("W", "g6"); page.wait_for_timeout(400)
    ok("6컷으로 바뀜", "6컷" in now(), now()); ok("가로 단추 풀림", not dis('#rotSeg button[data-o="wideL"]'))
    page.click('#rotSeg button[data-o="wideL"]'); page.wait_for_timeout(300); ok("가로 60×40", "60×40" in now(), now())
    page.click("#pickOpenH"); pk("W", "g4"); page.wait_for_timeout(300); ok("가로를 지킨다(2×2)", "60×40" in now() and "2×2" in now(), now())
    page.click("#pickOpen"); pk("W", "insta"); page.wait_for_timeout(300); ok("세로만 되는 틀은 세로로", "40×60" in now() and "인스타" in now(), now())
    # 주문 수량 3으로: 수량을 3까지 올릴 수 있고, 덜 만들면 제작확정이 막힌다
    page.click("#pickOpen"); page.click('#pickQ button[data-n="1"]'); page.click('#pickQ button[data-n="1"]'); pk("W", "insta"); page.wait_for_timeout(300)
    ok("주문 수량 3: 표시", "×3" in now() and "결제 수량 3개" in note(), now() + " / " + note())
    page.click("#qPlus"); page.wait_for_timeout(200); ok("수량 2까지", page.input_value("#qty") == "2" and not dis("#qPlus"))
    page.click("#pvBtn"); page.wait_for_timeout(600); w = page.locator("#pvWarn").inner_text()
    ok("덜 만들면 제작확정 막힘", page.locator("#pvWarn").is_visible() and dis("#pvOk") and "3개" in w and "2개" in w, w); page.click("#pvClose")
    page.click("#qPlus"); page.wait_for_timeout(200); ok("수량 3에서 더하기 잠김", page.input_value("#qty") == "3" and dis("#qPlus") and dis("#cAdd"))
    page.click("#pvBtn"); page.wait_for_timeout(600); ok("맞추면 제작확정 풀림", not page.locator("#pvWarn").is_visible() and not dis("#pvOk")); page.click("#pvClose")
    # 뒷면에 사진을 넣은 뒤 단면으로 바꾸면 뒷면이 비워지고 뒷면 단추가 사라진다
    page.click('#sideSeg button[data-side="back"]'); photo(); ok("양면으로 집계", "양면 3개" in page.locator("#sum").inner_text(), page.locator("#sum").inner_text())
    page.click("#pickOpen"); chip("L", 1); pk("T", "s3"); page.wait_for_timeout(400); ok("옵션 바꿔 고르기(크게·단면·세컷)", all(x in now() for x in ("35×105", "단면", "세컷")), now())
    ok("단면: 뒷면 단추·공통 뒷면 숨김", not page.locator("#sideSeg").is_visible() and not page.locator("#commonBack").is_visible())
    ok("단면: 뒷면 비워짐", "단면 3개" in page.locator("#sum").inner_text(), page.locator("#sum").inner_text())
    ok("단면: 목록의 뒷면 칸 숨김", page.locator('#thumbs canvas[data-s="back"]').first.is_hidden())
    # 2개 세트로 바꾸면 수량이 2개 단위가 된다(3 → 4), 결제 6개
    page.click("#pickOpen"); setq(2); pk("T", "s3"); page.wait_for_timeout(300)
    ok("2개 세트: 수량이 2개 단위", page.input_value("#qty") == "4" and "결제 수량 6개" in note(), page.input_value("#qty") + " / " + note())
    page.click("#qMinus"); page.wait_for_timeout(200); ok("2개 세트: 2개씩 줄어든다", page.input_value("#qty") == "2")
    page.screenshot(path=os.path.join(out, "2b_단면.png"))

    # 2) 옵션이 모두 실린 링크: 그 옵션으로 고정
    for q, g, mm, good, bad in [("l", "L", "35×105", ("T", "s4"), ("W", "lock")), ("w", "W", "40×60", ("W", "lock"), ("T", "s2")), ("s", "S", "25×75", ("T", ""), ("W", "g6")), ("wl", "W", "60×40", ("W", "g6"), ("T", "s4"))]:
        go(f"?size={q}&side=2&set=1&ono=TEST&t=k{q}")
        d = page.locator("#pickG button:disabled").count(); on = page.locator("#pickG button.on").get_attribute("data-g")
        ok(f"size={q}: 다른 옵션 잠김", d == 5 and on == g and dis('#pickQ button[data-q="2"]') and page.locator('#pickQ button[data-q="1"].on').count() == 1, (d, on))
        pk(*bad); ok(f"size={q}: 다른 크기 모양 거절", vis() and "결제하신 크기" in msg(), msg()[:40])
        if q == "l": page.screenshot(path=os.path.join(out, "3_고정_크게.png"))
        pk(*good); page.wait_for_timeout(400); ok(f"size={q}: 고른 모양 적용", (not vis()) and mm in now(), now())
        ok(f"size={q}: '모든 키링을 이 크기로' 숨김", not page.locator("#orientAll").is_visible())

    # 2b) 단면 고정 / 크기만 실린 링크 / 양면인데 뒷면이 빈 경우
    go("?size=w&side=1&set=1&ono=TEST&t=s1"); ok("단면 고정: 켜진 옵션", page.locator("#pickG button.on").get_attribute("data-s") == "1")
    pk("W", "g4"); page.wait_for_timeout(300); ok("단면 고정: 뒷면 단추 없음", not page.locator("#sideSeg").is_visible() and "단면" in now(), now())
    go("?size=w&ono=TEST&t=s0"); ok("크기만 실린 링크: 나머지는 고름", page.locator("#pickG button:disabled").count() == 4 and page.locator("#pickG button.on").count() == 0 and page.locator("#pickQ .pq button.on").count() == 0)
    pk("W", "g4"); ok("크기만 실린 링크: 옵션 먼저 안내", vis() and "먼저" in msg(), msg())
    chip("W", 2); setq(1); pk("W", "music"); photo()
    page.click("#pvBtn"); page.wait_for_timeout(600); t = page.locator("#pvGrid h3").first.inner_text(); ok("양면인데 뒷면이 비면 경고", "뒷면 비어 있음" in t, t); page.click("#pvClose")

    # 2c) 2개 세트 고정: 수량 2로 시작하고 바꿀 수 없다. 접수 내역에 결제 옵션이 적힌다
    go("?size=l&side=1&set=2&ono=TEST&t=q2"); ok("2개 세트 고정: 구성 잠김, 주문 수량은 고름", dis('#pickQ button[data-q="1"]') and not dis('#pickQ button[data-n="1"]'))
    page.screenshot(path=os.path.join(out, "3b_2개세트.png"))
    pk("T", "s2"); photo(2)
    ok("2개 세트 고정: 수량 2, 바꿀 수 없음", page.input_value("#qty") == "2" and dis("#qPlus") and dis("#qMinus") and dis("#cAdd") and "2개 세트" in now(), page.input_value("#qty") + " / " + now())
    page.click("#pvBtn"); page.wait_for_timeout(600); page.click("#pvOk"); page.fill("#oname", "시험")
    with page.expect_download(timeout=60000) as dl: page.click("#expAll")
    zp = os.path.join(out, "exp2.zip"); dl.value.save_as(zp); z = zipfile.ZipFile(zp)
    txt = z.read([n for n in z.namelist() if n.endswith(".txt")][0], pwd=b"123123").decode("utf-8-sig"); line = [l for l in txt.splitlines() if l.startswith("결제 옵션")]
    ok("접수 내역에 결제 옵션", bool(line) and all(x in line[0] for x in ("크게 35×105mm", "단면", "2개 세트", "총 2개")), line)
    ok("파일 이름에 2개", "_2개" in dl.value.suggested_filename, dl.value.suggested_filename)
    # 2d) 2개 세트를 두 번 주문(n=2): 디자인 2종까지, 종마다 2개
    go("?size=s&side=1&set=2&n=2&ono=TEST&t=q4"); ok("주문 수량 고정", dis('#pickQ button[data-n="1"]') and dis('#pickQ button[data-n="-1"]'))
    pk("T", "s4"); photo(4); ok("n=2: 결제 4개, 키링 추가 가능", "결제 수량 4개" in note() and not dis("#cAdd"), note())
    page.click("#cAdd"); page.wait_for_timeout(300); photo(1); ok("n=2: 둘째 키링도 2개, 더는 못 넣음", page.input_value("#qty") == "2" and "지금 4개" in note() and dis("#cAdd") and dis("#qPlus"), page.input_value("#qty") + " / " + note())

    # 3) 모든 모양을 눌러 사진까지 넣어 본다
    shots = []
    for q, k, ts in [("s", "T", ["", "s4", "s3", "s2", "p1", "b1"]), ("l", "T", ["s4"]), ("w", "W", ["", "g4", "g6", "s2", "p1", "b1", "music", "insta", "lock"]), ("wl", "W", ["g4", "g6", "s2", "p1", "b1"])]:
        for t in ts:
            go(f"?size={q}&side=1&set=1&ono=TEST&t={q}{t}"); pk(k, t); page.wait_for_timeout(300); photo(N[t]); page.keyboard.press("Escape")
            f = os.path.join(out, f"m_{q}_{t or 'raw'}.png"); page.screenshot(path=f, clip=page.locator("#cv").bounding_box()); shots.append(f)
    ok("모양 21가지 화면", len(shots) == 21)
    # 3b) 새 틀(2026-12-04): 한컷+글씨 · 테두리 한컷, 뮤직(제목·가수·가사) · 인스타(아이디·좋아요·해시태그) — 글씨 고치기, 배경색, 미리보기, 저장
    lay = lambda: page.locator("#layers .layer .nm").all_inner_texts()
    def edit(old, new):
        page.locator("#layers .layer .nm", has_text=old).first.click(); page.wait_for_timeout(250); page.fill("#tText", new); page.wait_for_timeout(300)
    def pv_ok(name):
        page.click("#pvBtn"); page.wait_for_timeout(700)
        ok(name + ": 제작확정 단추 살아 있음", not page.locator("#pvWarn").is_visible() and not dis("#pvOk")); page.screenshot(path=os.path.join(out, f"n_{name}_미리보기.png")); page.click("#pvClose")
    def export(name, size):
        page.click("#pvBtn"); page.wait_for_timeout(700); page.click("#pvOk"); page.fill("#oname", "시험")
        with page.expect_download(timeout=60000) as d: page.click("#expAll")
        zp = os.path.join(out, f"n_{name}.zip"); d.value.save_as(zp); z = zipfile.ZipFile(zp); eps = [n for n in z.namelist() if n.endswith(".eps")][0]
        eb = z.read(eps, pwd=b"123123"); m = re.search(rb"/Width (\d+) /Height (\d+)", eb); esz = (int(m.group(1)), int(m.group(2))) if m else None
        open(os.path.join(out, f"n_{name}.eps"), "wb").write(eb); ok(f"{name}: 저장 EPS 이미지 {size}·칼선", esz == size and b"/CutContour" in eb and b"/RDG_WHITE" in eb and b"%%EOF" in eb, esz)
        t = z.read([n for n in z.namelist() if n.endswith(".txt")][0], pwd=b"123123").decode("utf-8-sig"); return t
    go("?size=s&side=1&set=1&ono=TEST&t=np1"); pk("T", "p1"); page.wait_for_timeout(300)
    ok("한컷+글씨: 표시와 기본 글씨", "한컷+글씨" in now() and any("우리의 하루" in x for x in lay()), (now(), lay()))
    photo(); edit("우리의 하루", "첫눈 오는 날"); ok("한컷+글씨: 글씨 고침", any("첫눈 오는 날" in x for x in lay()), lay())
    page.click('#tplBg button[data-b="#fce7f3"]'); page.wait_for_timeout(200); page.keyboard.press("Escape")
    page.screenshot(path=os.path.join(out, "n_p1_편집.png"), clip=page.locator("#cv").bounding_box()); pv_ok("한컷글씨")
    t = export("한컷글씨_작게", (591, 1772)); ok("한컷+글씨: 주문내역에 글씨", "첫눈 오는 날" in t)
    go("?size=w&side=1&set=1&ono=TEST&t=nb1"); pk("W", "b1"); page.wait_for_timeout(300); ok("테두리 한컷: 표시", "테두리 한컷" in now(), now())
    ok("테두리 한컷: 배경색 고르기 보임", page.locator("#tplBgBox").is_visible()); photo(); page.click('#tplBg button[data-b="#1e3a5f"]'); page.wait_for_timeout(200)
    page.click("#addText"); page.wait_for_timeout(300); page.fill("#tText", "KONG"); page.wait_for_timeout(300); page.keyboard.press("Escape")
    page.screenshot(path=os.path.join(out, "n_b1_편집.png"), clip=page.locator("#cv").bounding_box()); pv_ok("테두리한컷")
    page.click('#rotSeg button[data-o="wideL"]'); page.wait_for_timeout(300); ok("테두리 한컷: 가로로 돌리기", "60×40" in now(), now())
    page.screenshot(path=os.path.join(out, "n_b1_가로.png"), clip=page.locator("#cv").bounding_box())
    page.click('#rotSeg button[data-o="wide"]'); page.wait_for_timeout(300); export("테두리한컷_넓게", (945, 1417))
    go("?size=w&side=1&set=1&ono=TEST&t=nmu"); pk("W", "music"); page.wait_for_timeout(300); L = lay()
    ok("뮤직: 제목·가수·가사 세 줄", len(L) == 3 and any("우리의 노래" in x for x in L) and any("너와 나" in x for x in L) and any("오늘을 오래" in x for x in L), L)
    photo(); edit("우리의 노래", "밤편지"); edit("너와 나", "서연 & 민준"); edit("오늘을 오래", "이 밤 그날의 반딧불을"); page.keyboard.press("Escape")
    page.screenshot(path=os.path.join(out, "n_music_편집.png"), clip=page.locator("#cv").bounding_box()); pv_ok("뮤직"); t = export("뮤직", (945, 1417)); ok("뮤직: 주문내역에 가사", "반딧불" in t)
    go("?size=w&side=1&set=1&ono=TEST&t=nin"); pk("W", "insta"); page.wait_for_timeout(300); L = lay()
    ok("인스타: 아이디·좋아요·해시태그 세 줄", len(L) == 3 and any("our_days" in x for x in L) and any("좋아요" in x for x in L) and any("#" in x for x in L), L)
    photo(); edit("our_days", "kong_daily"); edit("#우리의하루", "#콩이 #산책"); page.keyboard.press("Escape")
    page.screenshot(path=os.path.join(out, "n_insta_편집.png"), clip=page.locator("#cv").bounding_box()); pv_ok("인스타"); export("인스타", (945, 1417))
    go("?size=w&side=1&set=1&ono=TEST&t=nlo"); pk("W", "lock"); page.wait_for_timeout(300); L = lay(); ok("배경화면: 날짜·시간 두 줄", len(L) == 2, L)
    photo(); edit("12월 24일", "5월 5일 수요일"); edit("12:24", "09:30"); page.keyboard.press("Escape"); pv_ok("배경화면")
    # 3c) 새 틀을 휴대폰 폭에서: 고르기 → 사진 → 미리보기 → 제작확정 직전
    for q, k, t in [("s", "T", "p1"), ("s", "T", "b1"), ("w", "W", "p1"), ("w", "W", "b1"), ("w", "W", "music"), ("w", "W", "insta")]:
        m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True).new_page(); m.on("pageerror", lambda e: errs.append("m " + str(e)))
        m.route("**/script.google.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false}'))
        m.goto(U + f"?size={q}&side=1&set=1&ono=TEST&t=mm{q}{t}"); m.wait_for_timeout(900); m.tap(f'#pick .pk[data-k="{k}"][data-t="{t}"]'); m.wait_for_timeout(400)
        m.set_input_files("#fileCards", cuts[:1]); m.wait_for_timeout(1200); m.screenshot(path=os.path.join(out, f"n_휴대폰_{q}_{t}.png"))
        m.tap("#pvBtn"); m.wait_for_timeout(800); good = m.locator("#pvOk").is_visible() and not m.locator("#pvOk").is_disabled() and not m.locator("#pvWarn").is_visible()
        ok(f"휴대폰 {q}·{t}: 제작확정 직전까지", good); m.screenshot(path=os.path.join(out, f"n_휴대폰_{q}_{t}_미리보기.png")); m.context.close()
    # 3d) 꾸밈 틀(2026-12-09): 딸기우유·별빛 파티·클래식·버터 한컷·체리 체크·폴라로이드·라벤더 6컷 — 사진 넣기, 기본 글씨, 저장 EPS
    th = []
    for q, k, ts in [("s", "T", ["dStraw", "dStar", "dClassic", "dButter"]), ("l", "T", ["dStraw", "dButter"]), ("w", "W", ["dCheck", "dButter", "dPola", "dNap"]), ("wl", "W", ["dCheck", "dPola", "dNap"])]:
        for t in ts:
            go(f"?size={q}&side=1&set=1&ono=TEST&t=d{q}{t}"); pk(k, t); page.wait_for_timeout(300); photo(N[t]); page.keyboard.press("Escape"); page.wait_for_timeout(300)
            f = os.path.join(out, f"d_{q}_{t}.png"); page.screenshot(path=f, clip=page.locator("#cv").bounding_box()); th.append(f)
    ok("꾸밈 틀 13가지 화면", len(th) == 13)
    go("?size=w&side=1&set=1&ono=TEST&t=dck"); pk("W", "dCheck"); page.wait_for_timeout(300); L = lay(); ok("체리 체크: 기본 글씨", any("GIRLS CLUB" in x for x in L), L)
    photo(4); page.click('#tplBg button[data-b="#1e3a5f"]'); page.wait_for_timeout(200); page.keyboard.press("Escape")
    page.screenshot(path=os.path.join(out, "d_체리체크_남색.png"), clip=page.locator("#cv").bounding_box()); pv_ok("체리체크"); export("체리체크", (945, 1417))
    go("?size=s&side=1&set=1&ono=TEST&t=dst"); pk("T", "dStraw"); page.wait_for_timeout(300); photo(4); edit("you & me", "서연 ♡ 민준"); page.keyboard.press("Escape")
    t = export("딸기우유_작게", (591, 1772)); ok("딸기우유: 주문내역에 글씨", "서연 ♡ 민준" in t)
    # 4) 저장까지
    go("?size=w&side=1&set=1&ono=TEST&t=exp"); pk("W", "insta"); photo()
    page.click("#pvBtn"); page.wait_for_timeout(700); page.click("#pvOk"); page.fill("#oname", "시험")
    with page.expect_download(timeout=60000) as d: page.click("#expAll")
    zp = os.path.join(out, "exp.zip"); d.value.save_as(zp); z = zipfile.ZipFile(zp); eps = [n for n in z.namelist() if n.endswith(".eps")][0]
    eb = z.read(eps, pwd=b"123123"); m0 = re.search(rb"/Width (\d+) /Height (\d+)", eb); open(os.path.join(out, "exp_insta.eps"), "wb").write(eb)
    ok("저장 EPS 이미지 945×1417·칼선", m0 and (int(m0.group(1)), int(m0.group(2))) == (945, 1417) and b"/CutContour" in eb and b"/RDG_WHITE" in eb, m0 and m0.groups())
    # 5) 휴대폰 화면
    mob = lambda: b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True).new_page()
    m = mob(); m.on("pageerror", lambda e: errs.append("m " + str(e)))
    m.goto(U + "?size=w&side=2&set=2&ono=TEST&t=m"); m.wait_for_timeout(900); m.screenshot(path=os.path.join(out, "4_휴대폰_넓게.png"))
    h = m.evaluate("document.querySelector('#pick .in').getBoundingClientRect().height"); ok("휴대폰: 창 높이", h < 1450, round(h))  # 꾸밈 틀 8장 추가(2026-12-09)로 기준 1150 → 1450
    m.tap('#pick .pk[data-k="W"][data-t="lock"]'); m.wait_for_timeout(400); ok("휴대폰: 고르면 닫힘", not m.locator("#pick").is_visible())
    ok("휴대폰: 머리줄 '모양 바꾸기' 보임", m.locator("#pickOpenH").is_visible()); m.screenshot(path=os.path.join(out, "5_휴대폰_편집.png"), full_page=True)
    m2 = mob(); m2.goto(U + "?ono=TEST&t=m2"); m2.wait_for_timeout(900); m2.tap('#pickG button[data-g="L"][data-s="2"]'); m2.tap('#pickQ button[data-q="2"]'); m2.wait_for_timeout(300); m2.screenshot(path=os.path.join(out, "6_휴대폰_옵션없음.png"))
    b.close()
print("오류:", errs); print("실패:", [n for n, c in res if not c], f"({sum(c for _, c in res)}/{len(res)})")
