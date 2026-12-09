import re
# 변환된 키링 에디터의 '결제 옵션 창'·'틀 고르기 창'(2026-12-09 둘로 나눔)과 결제 옵션 고정(크기·단면/양면·1개/2개 세트·주문 수량)을 화면에서 눌러 본다.
# 미리보기 서버(8770)가 떠 있어야 하고, 시험 사진은 tpl\c1~c6.jpg 를 쓴다.
import io, os, zipfile
from PIL import Image
from playwright.sync_api import sync_playwright

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, "pick"); os.makedirs(out, exist_ok=True)
cuts = [os.path.join(here, "tpl", f"c{i}.jpg") for i in range(1, 7)]
U = "http://localhost:8770/keyring/"
N = {"": 1, "s4": 4, "s3": 3, "s2": 2, "g4": 4, "g6": 6, "music": 1, "insta": 1, "lock": 1, "p1": 1, "b1": 1, "dStraw": 4, "dStar": 4, "dClassic": 4, "dButter": 1, "dCheck": 4, "dPola": 1, "dNap": 6, "s4t": 4, "s4v": 4, "s2v": 2}
N.update({f"q{i}": 4 for i in range(1, 17)})  # 인기 검색어 테마 16종(네컷+글씨에 입혀 본다)
UI = ("b1", "dPola", "music", "insta", "lock")  # 예전에는 틀이었던 테마: 한컷에 입혀 본다
NTH = 48  # 테마 칩 수(없음 + 화면 흉내 5 + 꾸밈 6 + 그림 20 + 검색어 16)
N.update({"k31": 4, "k17": 4, "k2": 4, "k23": 1, "k6": 3, "k9": 4, "k28": 1, "k8": 3, "k22": 4, "k33": 6, "k10": 4, "k30": 4, "k3": 3, "k7": 2, "k5": 2, "k20": 6, "k25": 4, "k16": 3, "k24": 1, "k4": 2})  # 그림 꾸밈 틀 20종의 사진 칸 수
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
    cnt = lambda sel: page.locator(sel).count()
    tg = lambda: cnt("#tplG .tk"); thm = lambda: cnt("#themeG button"); thn = lambda: page.locator("#themeNow").inner_text()  # 왼쪽 패널의 틀 카드 수 · 테마 칩 수(없음 포함) · 고른 테마 이름
    gopt = lambda: page.click("#pickGo")
    def pk(k, t):  # k(띠·넓게)는 예전 창의 구분이라 쓰지 않는다. 왼쪽 패널의 틀 카드를 누른다
        if t in UI: page.click('#tplG .tk[data-t=""]'); page.click(f'#themeG button[data-th="{t}"]')  # 뮤직·인스타·배경화면·폴라로이드·테두리(2026-12-09 밤부터 테마)
        elif t and t[0] in "kdq" and t in N:  # 테마(2026-12-09 저녁부터 틀과 따로): 예전 꾸밈 틀과 같은 컷 수의 +글씨 틀을 고르고 테마 칩을 누른다
            f = {1: "p1", 2: "s2t", 3: "s3t", 4: "s4t", 6: "g6t"}[N[t]]
            if N[t] == 4 and cnt('#tplG .tk[data-t="s4t"]') == 0: f = "g4t"
            page.click(f'#tplG .tk[data-t="{f}"]'); page.click(f'#themeG button[data-th="{t}"]')
        else: page.click(f'#left .tk[data-t="{t}"]')
    chip = lambda g, s: page.click(f'#pickG button[data-g="{g}"][data-s="{s}"]')
    setq = lambda q: page.click(f'#pickQ button[data-q="{q}"]')
    go = lambda q: (page.goto(U + q), page.wait_for_timeout(900))
    photo = lambda n=1: (page.set_input_files("#fileCards", cuts[:n]), page.wait_for_timeout(1100))
    lay = lambda: page.locator("#layers .layer .nm").all_inner_texts()
    def edit(old, new):
        page.locator("#layers .layer .nm", has_text=old).first.click(); page.wait_for_timeout(250); page.fill("#tText", new); page.wait_for_timeout(300)
    dis = lambda sel: page.locator(sel).is_disabled()
    note = lambda: page.locator("#paidNote").inner_text()

    # 1) 옵션이 없는 링크: 창이 먼저 뜨고, 옵션(크기·면·구성)을 다 고르기 전에는 못 고른다
    go("?ono=TEST&t=a")
    ok("처음에 옵션 창이 뜬다", vis()); ok("옵션 창에는 틀 카드가 없다", cnt("#pick .tk") == 0 and cnt("#pick .pk") == 0)
    ok("옵션 단추 6개 + 구성 2개", page.locator("#pickG button").count() == 6 and page.locator("#pickQ .pq button").count() == 2)
    cards = page.evaluate("""() => [...document.querySelectorAll('#pickG button,#pickQ .pq button')].map(b => { const c = b.querySelector('canvas'), t = b.querySelector('b'); return c && t && c.height > 60 && c.getBoundingClientRect().bottom <= t.getBoundingClientRect().top + 1 && b.querySelectorAll('small').length >= 1 })""")
    ok("옵션 카드 8장 모두 위에 그림, 아래에 내용", len(cards) == 8 and all(cards), cards)
    fits = lambda pg: pg.evaluate("(() => { const P = document.querySelector('#pick'); return [P.scrollHeight, P.clientHeight] })()")
    f1 = fits(page); ok("옵션 창이 스크롤 없이 한 화면에 들어옴(PC)", f1[0] <= f1[1], f1)
    for vw, vh in ((390, 844), (390, 690), (360, 640)):
        mp = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2).new_page(); mp.goto(U + "?ono=TEST&t=fit%d" % vh); mp.wait_for_selector("#pick:not([hidden])"); mp.wait_for_timeout(500)
        f2 = fits(mp); mp.click('#pickG button[data-g="L"][data-s="2"]'); mp.click('#pickQ button[data-q="2"]'); mp.wait_for_timeout(200); f3 = fits(mp)
        ok(f"옵션 창이 한 화면에 들어옴(휴대폰 {vw}x{vh}, 고른 뒤에도)", f2[0] <= f2[1] and f3[0] <= f3[1], (f2, f3)); mp.context.close()
    nm = [page.locator(q).inner_text().split() for q in ('#pickG .pkGrp >> nth=0', '#pickG button[data-g="S"][data-s="2"]', '#pickQ button[data-q="2"]')]; ok("옵션 카드: 크기별 묶음(작게 안에 단면·양면)과 이름·내용", nm == [["작게25×75mm", "단면", "앞면만", "인쇄", "양면", "앞·뒤", "인쇄"], ["양면", "앞·뒤", "인쇄"], ["2개", "세트", "같은", "디자인", "2개"]] and page.locator("#pickG .pkGrp").count() == 3 and page.locator("#pickG .pkGrp >> nth=1").locator("button").count() == 2, nm)
    ok("닫기 단추 없음(처음)", not page.locator("#pickClose").is_visible())
    page.screenshot(path=os.path.join(out, "1_처음.png"))
    gopt(); ok("옵션 먼저 안내", "모두 골라" in msg() and vis(), msg())
    chip("W", 2); gopt(); ok("구성(1개·2개 세트)도 골라야 한다", "모두 골라" in msg() and vis(), msg())
    setq(1); gopt(); page.wait_for_timeout(400); ok("옵션을 고르면 바로 에디터", not vis())
    ok("결제 옵션 바꾸기: 왼쪽 맨 위, 색 단추", page.evaluate("(()=>{const b=document.querySelector('#left').firstElementChild;return b.id==='pickOpen'&&b.classList.contains('pri')})()"))
    ok("넓게: 틀 8장(두 줄) + 테마 칩 48개(없음 포함)", tg() == 8 and thm() == NTH and page.locator("#themeBox").is_visible(), (tg(), thm()))
    ok("넓게: 띠 전용 틀은 안 보인다", cnt('#left .tk[data-t="s4"]') == 0 and cnt('#left .tk[data-t="s3t"]') == 0)
    page.screenshot(path=os.path.join(out, "1b_틀고르기_넓게.png"))
    pk("W", "music"); page.wait_for_timeout(400)
    ok("틀을 골라도 옵션 창은 안 뜬다", not vis()); ok("모양 표시: 넓게·양면·1개·한컷, 테마 뮤직", all(x in now() for x in ("넓게", "양면", "1개", "한컷")) and thn() == "뮤직", (now(), thn()))
    ok("양면: 앞·뒷면 단추 보임", page.locator("#sideSeg").is_visible() and page.locator("#commonBack").is_visible())
    ok("뮤직 테마: 가로 단추가 잠기지 않는다", not dis('#rotSeg button[data-o="wideL"]') and not page.locator("#rotNote").is_visible())
    photo(); page.screenshot(path=os.path.join(out, "2_뮤직.png"))
    ok("1개: 수량 표시", "결제 수량 1개" in note() and "지금 1개" in note(), note())
    ok("1개: 수량 더하기·키링 추가 잠김", dis("#qPlus") and dis("#cAdd") and dis("#qMinus"))
    # 다시 열기: 고른 틀·옵션 표시, 닫기 단추
    ok("고른 틀·테마 표시", cnt('#left .tk.on') == 1 and page.locator('#left .tk.on').get_attribute("data-t") == "" and page.locator('#themeG button.on').get_attribute("data-th") == "music")
    ok("뮤직 테마: 배경색 칸이 틀과 테마 사이에 보인다", page.locator("#tplBgBox").is_visible() and page.evaluate("(()=>{const y=s=>document.querySelector(s).getBoundingClientRect().top;return y('#tplBox')<y('#tplBgBox')&&y('#tplBgBox')<y('#themeBox')})()"))
    page.click("#pickOpen"); ok("다시 열면 고른 옵션 표시", page.locator("#pickG button.on").get_attribute("data-s") == "2" and page.locator("#pickQ .pq button.on").get_attribute("data-q") == "1")
    ok("닫기 단추 보임", page.locator("#pickClose").is_visible()); page.click("#pickClose"); pk("W", "g6"); page.wait_for_timeout(400)
    ok("6컷으로 바뀜(뮤직 테마는 그대로)", "6컷" in now() and thn() == "뮤직", (now(), thn())); ok("가로 단추 풀림", not dis('#rotSeg button[data-o="wideL"]'))
    page.click('#rotSeg button[data-o="wideL"]'); page.wait_for_timeout(300); ok("가로 60×40", "60×40" in now(), now())
    pk("W", "g4"); page.wait_for_timeout(300); ok("가로를 지킨다(2×2)", "60×40" in now() and "2×2" in now(), now())
    page.click('#themeG button[data-th="insta"]'); page.wait_for_timeout(300); ok("가로에서 인스타 테마: 가로·2×2 그대로", "60×40" in now() and "2×2" in now() and thn() == "인스타", (now(), thn()))
    # 주문 수량 3으로: 수량을 3까지 올릴 수 있고, 덜 만들면 제작확정이 막힌다
    page.click("#pickOpen"); page.click('#pickQ button[data-n="1"]'); page.click('#pickQ button[data-n="1"]'); gopt(); page.wait_for_timeout(300)
    ok("옵션만 바꿔도 틀·테마는 그대로", not vis() and "2×2" in now() and thn() == "인스타", (now(), thn()))
    ok("주문 수량 3: 표시", "×3" in now() and "결제 수량 3개" in note(), now() + " / " + note())
    page.click("#qPlus"); page.wait_for_timeout(200); ok("수량 2까지", page.input_value("#qty") == "2" and not dis("#qPlus"))
    page.click("#saveBtn"); page.wait_for_timeout(600); w = page.locator("#pvWarn").inner_text()
    ok("덜 만들면 제작확정 막힘", page.locator("#pvWarn").is_visible() and dis("#pvOk") and "3개" in w and "2개" in w, w); page.click("#pvClose")
    page.click("#qPlus"); page.wait_for_timeout(200); ok("수량 3에서 더하기 잠김", page.input_value("#qty") == "3" and dis("#qPlus") and dis("#cAdd"))
    page.click("#saveBtn"); page.wait_for_timeout(600); ok("맞추면 제작확정 풀림", not page.locator("#pvWarn").is_visible() and not dis("#pvOk")); page.click("#pvClose")
    # 뒷면에 사진을 넣은 뒤 크게·단면으로 바꾸면 못 쓰는 틀(인스타)이 빠지고, 뒷면이 비워지고 뒷면 단추가 사라진다
    page.click('#sideSeg button[data-side="back"]'); photo(); ok("양면으로 집계", "양면 3개" in page.locator("#sum").inner_text(), page.locator("#sum").inner_text())
    page.click("#pickOpen"); chip("L", 1); gopt(); page.wait_for_timeout(400)
    ok("크기를 바꾸면 못 쓰는 틀은 빠진다", all(x in now() for x in ("35×105", "단면", "한컷")), now())
    ok("크게: 틀 8장(두 줄) + 테마 칩 48개, 넓게 전용은 안 보인다", tg() == 8 and thm() == NTH and cnt('#left .tk[data-t="insta"]') == 0 and cnt('#left .tk[data-t="g6"]') == 0, (tg(), thm()))
    page.screenshot(path=os.path.join(out, "1c_틀고르기_크게.png"))
    pk("T", "s3"); page.wait_for_timeout(400); ok("옵션 바꿔 고르기(크게·단면·세컷)", all(x in now() for x in ("35×105", "단면", "세컷")), now())
    ok("단면: 뒷면 단추·공통 뒷면 숨김", not page.locator("#sideSeg").is_visible() and not page.locator("#commonBack").is_visible())
    ok("단면: 뒷면 비워짐", "단면 3개" in page.locator("#sum").inner_text(), page.locator("#sum").inner_text())
    ok("단면: 목록의 뒷면 칸 숨김", page.locator('#thumbs canvas[data-s="back"]').first.is_hidden())
    # 2개 세트로 바꾸면 수량이 2개 단위가 된다(3 → 4), 결제 6개
    page.click("#pickOpen"); setq(2); gopt(); page.wait_for_timeout(300)
    ok("2개 세트: 수량이 2개 단위", page.input_value("#qty") == "4" and "결제 수량 6개" in note(), page.input_value("#qty") + " / " + note())
    page.click("#qMinus"); page.wait_for_timeout(200); ok("2개 세트: 2개씩 줄어든다", page.input_value("#qty") == "2")
    page.screenshot(path=os.path.join(out, "2b_단면.png"))

    # 2) 옵션이 모두 실린 링크: 옵션 창 없이 바로 에디터(틀 고르기 창), 그 크기의 틀만, 옵션은 고정
    for q, g, mm, n, good, bad in [("l", "L", "35×105", 8, "s4", "g6"), ("w", "W", "40×60", 8, "g4", "s4"), ("s", "S", "25×75", 8, "", "g6"), ("wl", "W", "60×40", 8, "g6", "s4")]:
        go(f"?size={q}&side=2&set=1&ono=TEST&t=k{q}")
        ok(f"size={q}: 옵션 창 없이 바로 에디터", not vis())
        ok(f"size={q}: 그 크기 틀 {n}장만", cnt("#left .tk") == n and cnt(f'#left .tk[data-t="{bad}"]') == 0, cnt("#left .tk"))
        if q == "l": page.screenshot(path=os.path.join(out, "3_바로시작_크게.png"))
        pk("", good); page.wait_for_timeout(400); ok(f"size={q}: 고른 틀 적용", mm in now() and "양면" in now(), now())
        ok(f"size={q}: '모든 키링을 이 크기로' 숨김", not page.locator("#orientAll").is_visible())
        page.click("#pickOpen"); d = page.locator("#pickG button:disabled").count(); on = page.locator("#pickG button.on").get_attribute("data-g")
        ok(f"size={q}: 옵션 창에서 다른 옵션 잠김", d == 5 and on == g and dis('#pickQ button[data-q="2"]') and cnt('#pickQ button[data-q="1"].on') == 1, (d, on)); page.click("#pickClose")
    # 2a) 알림톡 링크의 옵션 관리 코드(?o=KR-크기-면-구성)
    go("?ono=TEST&o=KR-w-2-2&n=1&t=o1"); ok("o=KR-w-2-2: 바로 시작, 넓게·양면·2개 세트", (not vis()) and all(x in now() for x in ("넓게", "양면", "2개 세트")), now())
    ok("옵션이 다 실려 오면 '결제 옵션 바꾸기' 숨김, 처음은 한컷", not page.locator("#pickOpen").is_visible() and "한컷" in now() and "+" not in now(), now())
    go("?ono=2026120912345678-KR-l-2-1&t=o3")  # 알림톡 링크: 주문번호 뒤에 옵션 관리 코드가 붙어 온다
    ok("ono=주문번호-KR-l-2-1: 바로 시작, 크게·양면·1개", (not vis()) and all(x in now() for x in ("크게", "양면", "1개")), now())
    ok("ono=주문번호-옵션코드: 주문번호 칸에는 번호만", page.input_value("#ono") == "2026120912345678", page.input_value("#ono"))
    go("?ono=2026120912345678&t=o4"); ok("ono=주문번호만: 옵션 창이 먼저, 주문번호 그대로", vis() and page.input_value("#ono") == "2026120912345678", page.input_value("#ono"))
    go("?ono=TEST&o=KR-s-1-1&t=o2"); pk("", "s4"); page.wait_for_timeout(300)
    ok("o=KR-s-1-1: 작게·단면·1개·네컷", all(x in now() for x in ("25×75", "단면", "1개", "네컷")) and not page.locator("#sideSeg").is_visible() and page.locator("#pickOpen").is_visible(), now())
    go("?ono=TEST&o=이상한값&t=o3"); ok("o= 값이 이상하면 옵션 창부터", vis())
    # 2a-2) 테마: 배경색 아래 칸에서 배경색처럼 눌러 바꾼다
    go("?ono=TEST&o=KR-s-2-1&t=th"); pk("", "s4"); photo(4); page.keyboard.press("Escape"); thc = lambda t: (page.click(f'#themeG button[data-th="{t}"]'), page.wait_for_timeout(300)); onf = lambda: page.locator('#tplG .tk.on').get_attribute("data-t")
    ok("테마 칸: 배경색 아래, 칩 크기는 배경색 칩과 같다", page.evaluate("(()=>{const r=s=>document.querySelector(s).getBoundingClientRect();return r('#tplBgBox').top<r('#themeBox').top&&Math.abs(r('#themeG button').width-r('#tplBg button').width)<1.5})()"))
    thc("dStraw"); ok("테마: 네컷에 딸기우유를 입혀도 틀은 네컷, 사진 4장 그대로", "네컷" in now() and "+글씨" not in now() and thn() == "딸기우유" and onf() == "s4" and page.locator('#themeG button.on').get_attribute("data-th") == "dStraw" and len(lay()) == 4, (now(), thn(), lay()))
    thc("dStar"); ok("테마: 별빛 파티로 바꾸기(틀 그대로)", thn() == "별빛 파티" and onf() == "s4" and cnt('#themeG button.on') == 1, (now(), thn()))
    page.keyboard.press("Escape"); page.screenshot(path=os.path.join(out, "1d_테마_별빛파티.png"))
    pk("", "s3t"); page.wait_for_timeout(300); L = lay(); ok("테마: 틀을 세컷+글씨로 바꿔도 테마는 그대로, 테마 글씨가 들어감", "세컷+글씨" in now() and thn() == "별빛 파티" and any("HAPPY US" in x for x in L) and len(L) == 4, (now(), thn(), L))
    edit("HAPPY US", "서연이랑"); thc("k31"); L = lay(); ok("테마를 바꿔도 고쳐 쓴 글씨는 그대로", thn() == "귤 바구니" and any("서연이랑" in x for x in L), L)
    thc(""); L = lay(); ok("테마 없음: 틀은 그대로", "세컷+글씨" in now() and thn() == "없음" and onf() == "s3t" and any("서연이랑" in x for x in L), (now(), L))
    pk("", ""); page.wait_for_timeout(300); thc("k23"); ok("한컷에 테마: 틀은 한컷 그대로, 배경색 칸이 보임", now().endswith("한컷") and onf() == "" and thn() == "생일 케이크" and page.locator("#tplBgBox").is_visible(), now())
    page.keyboard.press("Escape"); page.screenshot(path=os.path.join(out, "1e_한컷_생일케이크.png")); thc(""); ok("한컷에서 테마를 빼면 사진이 다시 꽉 참", now().endswith("한컷") and not page.locator("#tplBgBox").is_visible() and len(lay()) == 1, (now(), lay()))

    # 2b) 단면 고정 / 크기만 실린 링크 / 양면인데 뒷면이 빈 경우
    go("?size=w&side=1&set=1&ono=TEST&t=s1"); pk("W", "g4"); page.wait_for_timeout(300); ok("단면 고정: 뒷면 단추 없음", not page.locator("#sideSeg").is_visible() and "단면" in now(), now())
    page.click("#pickOpen"); ok("단면 고정: 켜진 옵션", page.locator("#pickG button.on").get_attribute("data-s") == "1"); page.click("#pickClose")
    go("?size=w&ono=TEST&t=s0"); ok("크기만 실린 링크: 옵션 창이 뜨고 나머지는 고름", vis() and page.locator("#pickG button:disabled").count() == 4 and page.locator("#pickG button.on").count() == 0 and page.locator("#pickQ .pq button.on").count() == 0)
    gopt(); ok("크기만 실린 링크: 옵션 먼저 안내", vis() and "모두 골라" in msg(), msg())
    chip("W", 2); setq(1); gopt(); pk("W", "music"); photo()
    page.click("#saveBtn"); page.wait_for_timeout(600); t = page.locator("#pvGrid h3").first.inner_text(); ok("양면: 뒷면을 따로 안 만들면 앞면과 똑같이 인쇄(경고 없음)", "뒷면 비어 있음" not in t and "양면" in t and "뒷면(앞면과 같음)" in page.locator("#pvGrid figcaption").all_inner_texts(), (t, page.locator("#pvGrid figcaption").all_inner_texts())); page.click("#pvClose")

    # 2c) 2개 세트 고정: 수량 2로 시작하고 바꿀 수 없다. 접수 내역에 결제 옵션이 적힌다
    go("?size=l&side=1&set=2&ono=TEST&t=q2"); pk("T", "s2"); page.click("#pickOpen")
    ok("2개 세트 고정: 구성 잠김, 주문 수량은 고름", dis('#pickQ button[data-q="1"]') and not dis('#pickQ button[data-n="1"]'))
    page.screenshot(path=os.path.join(out, "3b_2개세트.png")); page.click("#pickClose")
    photo(2)
    ok("2개 세트 고정: 수량 2, 바꿀 수 없음", page.input_value("#qty") == "2" and dis("#qPlus") and dis("#qMinus") and dis("#cAdd") and "2개 세트" in now(), page.input_value("#qty") + " / " + now())
    page.click("#saveBtn"); page.wait_for_timeout(600); page.click("#pvOk"); page.fill("#oname", "시험")
    with page.expect_download(timeout=60000) as dl: page.click("#expAll")
    zp = os.path.join(out, "exp2.zip"); dl.value.save_as(zp); z = zipfile.ZipFile(zp)
    txt = z.read([n for n in z.namelist() if n.endswith(".txt")][0], pwd=b"123123").decode("utf-8-sig"); line = [l for l in txt.splitlines() if l.startswith("결제 옵션")]
    ok("접수 내역에 결제 옵션", bool(line) and all(x in line[0] for x in ("크게 35×105mm", "단면", "2개 세트", "총 2개")), line)
    ok("파일 이름에 2개", "_2개" in dl.value.suggested_filename, dl.value.suggested_filename)
    # 2d) 2개 세트를 두 번 주문(n=2): 디자인 2종까지, 종마다 2개
    go("?size=s&side=1&set=2&n=2&ono=TEST&t=q4"); pk("T", "s4"); ok("주문 수량까지 고정: '결제 옵션 바꾸기' 숨김", not page.locator("#pickOpen").is_visible() and "×2" in now(), now())
    photo(4); ok("n=2: 결제 4개, 키링 추가 가능", "결제 수량 4개" in note() and not dis("#cAdd"), note())
    page.click("#cAdd"); page.wait_for_timeout(300); photo(1); ok("n=2: 둘째 키링도 2개, 더는 못 넣음", page.input_value("#qty") == "2" and "지금 4개" in note() and dis("#cAdd") and dis("#qPlus"), page.input_value("#qty") + " / " + note())

    # 3) 모든 모양을 눌러 사진까지 넣어 본다
    shots = []
    for q, k, ts in [("s", "T", ["", "s4", "s3", "s2", "p1"]), ("l", "T", ["s4"]), ("w", "W", ["", "g4", "g6", "s2", "p1", "b1", "music", "insta", "lock"]), ("wl", "W", ["g4", "g6", "s2", "p1", "b1"])]:
        for t in ts:
            go(f"?size={q}&side=1&set=1&ono=TEST&t={q}{t}"); pk(k, t); page.wait_for_timeout(300); photo(N[t]); page.keyboard.press("Escape")
            f = os.path.join(out, f"m_{q}_{t or 'raw'}.png"); page.screenshot(path=f, clip=page.locator("#cv").bounding_box()); shots.append(f)
    ok("모양 20가지 화면", len(shots) == 20)
    # 3b) 새 틀(2026-12-04): 한컷+글씨 · 테두리 한컷, 뮤직(제목·가수·가사) · 인스타(아이디·좋아요·해시태그) — 글씨 고치기, 배경색, 미리보기, 저장
    def pv_ok(name):
        page.click("#saveBtn"); page.wait_for_timeout(700)
        ok(name + ": 제작확정 단추 살아 있음", not page.locator("#pvWarn").is_visible() and not dis("#pvOk")); page.screenshot(path=os.path.join(out, f"n_{name}_미리보기.png")); page.click("#pvClose")
    def export(name, size):
        page.click("#saveBtn"); page.wait_for_timeout(700); page.click("#pvOk"); page.fill("#oname", "시험")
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
    go("?size=w&side=1&set=1&ono=TEST&t=nb1"); pk("W", "b1"); page.wait_for_timeout(300); ok("테두리 테마: 표시", now().endswith("한컷") and thn() == "테두리", (now(), thn()))
    ok("테두리 한컷: 배경색 고르기 보임", page.locator("#tplBgBox").is_visible()); photo(); page.click('#tplBg button[data-b="#1e3a5f"]'); page.wait_for_timeout(200)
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
    # 3b-2) 글씨 틀(2026-12-09): 앞면은 틀 두 줄에 글씨 자리 고정, 뒷면은 글씨 방향(가로·세로)만 고른다
    go("?ono=TEST&o=KR-s-2-1&t=fold"); ok("테마: 칩 48개가 한눈에(더 보기 없음), 처음엔 '없음'", thm() == NTH and cnt("#themeMore") == 0 and thn() == "없음" and page.locator('#themeG button.on').get_attribute("data-th") == "", (thm(), thn()))
    ok("이미지 추가하기는 키링 모양 바로 아래, 틀 위(2026-12-09 밤 대표 지시)", page.evaluate("(()=>{const y=s=>document.querySelector(s).getBoundingClientRect().top;return y('#shapeNow')<y('#addCards')&&y('#addCards')<y('#tplBox')&&y('#themeBox')<y('#saveBtn')})()"))
    lf = page.evaluate("""(()=>{const e=document.querySelector('#shapeNow'),vis=x=>!!x.offsetParent;return {h2:[...document.querySelectorAll('#left h2')].map(x=>x.innerText.trim()),
      lb:[...document.querySelectorAll('#left .lb')].filter(vis).map(x=>x.innerText.trim()), sm:[...document.querySelectorAll('#left small')].filter(vis).map(x=>x.innerText.trim()).join('|'),
      one:e.getBoundingClientRect().height<26&&e.scrollWidth<=e.clientWidth, t:e.innerText}})()""")
    ok("왼쪽 칸: '키링 모양'·'틀' 제목 없음(2026-12-10 대표 지시)", "키링 모양" not in lf["h2"] and "틀" not in lf["lb"], str(lf["h2"]) + str(lf["lb"]))
    ok("왼쪽 칸: 배경색·테마 아래 안내 글 없음", "배경색을 고르세요" not in lf["sm"] and "테마를 고르면" not in lf["sm"], lf["sm"])
    ok("왼쪽 칸: 요약(크기 · 인쇄면 · 구성 · 틀)은 한 줄", lf["one"], lf["t"])
    sv = page.evaluate("""(()=>{const t=document.querySelector('#saveBox .saveT').getBoundingClientRect(),b=document.querySelector('#saveBtn').getBoundingClientRect();return {pv:!!document.querySelector('#pvBtn'),h2:[...document.querySelectorAll('#left h2')].map(x=>x.innerText.trim()),top:t.top,bot:b.bottom,vh:innerHeight}})()""")
    ok("왼쪽 칸: '전체 미리보기' 단추·'미리보기' 제목 없음(2026-12-10 대표 지시)", not sv["pv"] and "미리보기" not in sv["h2"], str(sv))
    ok("왼쪽 칸: 저장 · 시안 확정 상자가 스크롤 없이 바로 보임", sv["top"] > 0 and sv["bot"] <= sv["vh"], str(sv))
    ok("사진 넣기 전: 이미지 추가하기 단추가 첫 화면 안에 보임", page.locator("#addCards").bounding_box()["y"] < 900, page.locator("#addCards").bounding_box())
    go("?ono=TEST&o=KR-s-2-1&t=tx"); ok("글씨 추가 단추 · 인쇄 크기 안내 상자 없음", cnt("#addText") == 0 and cnt("#spec") == 0)
    names = [x.get_attribute("aria-label") for x in page.locator("#tplG .tk").all()]; ok("틀 카드에 이름 글씨 없음(그림만)", page.locator("#tplG .tk span").count() == 0 and "".join(page.locator("#tplG .tk").all_inner_texts()).strip() == "")
    ids = [x.get_attribute("data-t") for x in page.locator("#tplG .tk").all()]; rows = page.locator("#tplG .tgL").all_inner_texts()
    ok("띠: 윗줄 '글씨 O'(한컷·두컷·세컷·네컷) / 아랫줄 '글씨 X'", rows == ["글씨 O", "글씨 X"] and names == ["한컷+글씨", "두컷+글씨", "세컷+글씨", "네컷+글씨", "한컷", "두컷", "세컷", "네컷"] and ids == ["p1", "s2t", "s3t", "s4t", "", "s2", "s3", "s4"], (rows, names, ids))
    ok("앞면: 처음은 한컷, 뒷면 글씨 칸은 숨김", not page.locator("#tvBox").is_visible() and page.locator("#tplG .tk.on").get_attribute("data-t") == "")
    pk("", "s4"); photo(4); ok("네컷(글씨 없음): 글씨 없음", lay() and not any("✏" in x for x in lay()), lay())
    pk("", "s4t"); page.wait_for_timeout(300); T = [x for x in lay() if "✏" in x]
    ok("네컷+글씨: 사진 4장 그대로, 글씨 한 줄, 앞면엔 방향 칸 없음", len(lay()) == 5 and len(T) == 1 and "우리의 하루" in T[0] and not page.locator("#tvBox").is_visible(), lay())
    edit("우리의 하루", "서연 ♡ 민준"); page.keyboard.press("Escape"); bb = page.locator("#cv").bounding_box(); shot = lambda: page.screenshot(clip=bb)
    page.screenshot(path=os.path.join(out, "t_앞면_네컷글씨.png"), clip=bb); page.screenshot(path=os.path.join(out, "t_앞면_네컷글씨_화면.png"))
    a = shot(); im = Image.open(io.BytesIO(a)).convert("RGB"); px = im.load()  # 검은 배경(틀)의 범위를 찾아 아래 글씨 띠만 끌어 본다(사진 칸은 건드리지 않게)
    dark = lambda x, y: max(px[x, y]) < 40
    xs = [x for x in range(im.width) if sum(dark(x, y) for y in range(0, im.height, 2)) > 40]; ys = [y for y in range(im.height) if sum(dark(x, y) for x in range(0, im.width, 2)) > 8]
    k = im.width / bb["width"]; x0, x1, y0, y1 = xs[0] / k, xs[-1] / k, ys[0] / k, ys[-1] / k
    for f in (.35, .5, .65):
        sx, sy = bb["x"] + x0 + (x1 - x0) * f, bb["y"] + y0 + (y1 - y0) * .967
        page.mouse.move(sx, sy); page.mouse.down(); page.mouse.move(sx + 30, sy - 120, steps=5); page.mouse.up()
    page.keyboard.press("Escape"); page.wait_for_timeout(300); ok("앞면: 글씨를 끌어도 자리가 그대로", shot() == a, (round(x0), round(x1), round(y0), round(y1)))
    pk("", "s2t"); page.wait_for_timeout(300); T = [x for x in lay() if "✏" in x]; ok("컷 수를 바꿔도 적은 글씨 그대로", "두컷+글씨" in now() and len(T) == 1 and "서연" in T[0], (now(), T))
    ok("네컷 → 두컷: 남는 사진 2장은 빠지고 2장만", sum("🖼" in x for x in lay()) == 2, lay()); page.screenshot(path=os.path.join(out, "t_앞면_두컷글씨.png"), clip=bb)
    # 뒷면: 틀·테마는 없고 '가로로 쓰기 / 세로로 쓰기'만
    page.click('#sideSeg button[data-side="back"]'); page.wait_for_timeout(300)
    bmode = lambda: page.locator("#bkMode button.on").get_attribute("data-m") if cnt("#bkMode button.on") else None
    ok("뒷면: 처음은 '똑같이 인쇄하기' — 틀·테마·배경색·글씨 방향 숨김, 항목 목록 비움", not page.locator("#tplBox").is_visible() and not page.locator("#themeBox").is_visible() and not page.locator("#tplBgBox").is_visible() and not page.locator("#tvDir").is_visible() and page.locator("#tvBox").is_visible() and bmode() == "same" and "앞면과 같음" in now() and lay() == [], (bmode(), now(), lay()))
    ok("뒷면: 이미지 추가하기 대신 '앞면과 동일하게 꾸미기 / 글씨 쓰기' 두 단추", not page.locator("#addCards").is_visible() and not page.locator("#fileTypes").is_visible() and [x.replace("\n", " ") for x in page.locator("#bkMode button").all_inner_texts()] == ["앞면과 동일하게 꾸미기", "글씨 쓰기"], page.locator("#bkMode button").all_inner_texts())
    th_h = page.locator('#thumbs canvas[data-s="front"]').first.bounding_box()["height"]; ok("목록 그림이 크다(높이 120px 이상)", th_h >= 120, th_h)
    bb = page.locator("#cv").bounding_box()
    f0 = shot(); page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] * .3); page.mouse.down(); page.mouse.move(bb["x"] + bb["width"] / 2 + 60, bb["y"] + bb["height"] * .3 + 40, steps=4); page.mouse.up(); page.wait_for_timeout(200)
    ok("뒷면(똑같이): 끌어도 앞면 그림이 안 움직인다", shot() == f0)
    page.click('#bkMode button[data-m="text"]'); page.wait_for_timeout(400)
    ok("뒷면: '글씨 적기'를 누르면 글씨 방향·배경색·뒷면 테마 칸이 보임", bmode() == "text" and page.locator("#tvDir").is_visible() and page.locator("#themeBox").is_visible() and thm() == 50 and thn() == "없음", (bmode(), thm(), thn()))
    page.click('#tvSeg button[data-v="0"]'); page.wait_for_timeout(400); L = lay()
    ok("뒷면 가로: 글씨 한 줄, 배경색 칸 보임", len(L) == 1 and "우리의 하루" in L[0] and "글씨 가로" in now() and page.locator("#tplBgBox").is_visible() and page.locator("#tvSeg button.on").get_attribute("data-v") == "0", (L, now()))
    ok("뒷면: 배경색·테마 안내 글 없음(2026-12-10 대표 지시로 안내 글 삭제)", page.locator("#tplBgHint").count() == 0 and page.locator("#themeHint").count() == 0)
    edit("우리의 하루", "2026.12.24"); page.click('#tplBg button[data-b="#fce7f3"]'); page.wait_for_timeout(200); page.keyboard.press("Escape")
    page.screenshot(path=os.path.join(out, "t_뒷면_가로.png"), clip=bb)
    page.click('#tvSeg button[data-v="1"]'); page.wait_for_timeout(500); L = lay()
    ok("뒷면 세로: 적은 글씨·배경색 그대로", len(L) == 1 and "2026.12.24" in L[0] and "글씨 세로" in now() and page.locator('#tplBg button.on').get_attribute("data-b") == "#fce7f3", (L, now()))
    page.keyboard.press("Escape"); page.mouse.click(bb["x"] + 20, bb["y"] + 20); page.wait_for_timeout(200); page.screenshot(path=os.path.join(out, "t_뒷면_세로.png"), clip=bb); page.screenshot(path=os.path.join(out, "t_뒷면_세로_화면.png"))
    a = shot(); cx, cy = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx - 40, cy - 100, steps=5); page.mouse.up(); page.mouse.click(bb["x"] + 20, bb["y"] + 20); page.wait_for_timeout(300)
    ok("뒷면: 글씨를 끌어도 자리가 그대로", shot() == a)
    page.click('#sideSeg button[data-side="front"]'); page.wait_for_timeout(300); ok("앞면으로 오면 틀·테마 칸이 다시 보임", page.locator("#addCards").is_visible() and page.locator("#tplBox").is_visible() and page.locator("#themeBox").is_visible() and not page.locator("#tvBox").is_visible() and "두컷+글씨" in now(), now())
    pv_ok("앞글씨_뒷글씨"); t = export("앞글씨_뒷글씨", (591, 1772)); ok("주문내역에 앞·뒷면 글씨", "서연 ♡ 민준" in t and "2026.12.24" in t)
    # 3b-3) 뒷면 테마(2026-12-09 밤): 글씨 테마 13종 + 그림 테마 36종, 세로로 써도 테마 유지, '똑같이 인쇄하기'로 돌아가기
    go("?ono=TEST&o=KR-s-2-1&t=bkth"); pk("", "s4t"); photo(4); page.keyboard.press("Escape"); page.click('#sideSeg button[data-side="back"]'); page.wait_for_timeout(300); page.click('#bkMode button[data-m="text"]'); page.wait_for_timeout(300)
    bks = []
    for t, n, w in [("bLetter", 3, "To. 서연"), ("bName", 3, "HELLO"), ("bCal", 3, "DECEMBER"), ("bReceipt", 4, "RECEIPT"), ("q8", 2, "MERRY CHRISTMAS"), ("k10", 2, "D+100")]:
        page.click(f'#themeG button[data-th="{t}"]'); page.wait_for_timeout(800 if t[0] in "kq" else 300); L = lay(); page.keyboard.press("Escape"); page.mouse.click(bb["x"] + 20, bb["y"] + 20); page.wait_for_timeout(200)
        f = os.path.join(out, f"bk_{t}.png"); page.screenshot(path=f, clip=page.locator("#cv").bounding_box()); bks.append(f)
        ok(f"뒷면 테마 {t}: 글씨 {n}줄", len(L) == n and any(w[:8] in x for x in L) and page.locator("#themeG button.on").get_attribute("data-th") == t and "글씨 가로" in now(), (L, now()))
    edit("D+100", "D+365"); page.click('#tvSeg button[data-v="1"]'); page.wait_for_timeout(500); L = lay()
    ok("뒷면 테마: 세로로 써도 테마·적은 글씨 그대로", "글씨 세로" in now() and thn() == "D+100" and any("D+365" in x for x in L), (now(), thn(), L)); page.keyboard.press("Escape"); page.screenshot(path=os.path.join(out, "bk_k10_세로.png"), clip=page.locator("#cv").bounding_box())
    page.click('#sideSeg button[data-side="front"]'); page.wait_for_timeout(300); ok("앞면 테마 칩에는 뒷면 글씨 테마가 없다", thm() == NTH and cnt('#themeG button[data-th="bLetter"]') == 0, thm())
    t = export("뒷면테마", (591, 1772)); ok("뒷면 테마: 주문내역에 뒷면 글씨, 양면", "D+365" in t and "양면" in t and "앞면과 같음" not in t, t[:300])
    go("?ono=TEST&o=KR-s-2-1&t=bksame"); pk("", "s4t"); photo(4); page.keyboard.press("Escape"); page.click('#sideSeg button[data-side="back"]'); page.wait_for_timeout(300); page.click('#bkMode button[data-m="text"]'); page.wait_for_timeout(300)
    page.click('#bkMode button[data-m="same"]'); page.wait_for_timeout(400)
    ok("뒷면: '똑같이 인쇄하기'로 돌아가면 앞면 그림, 테마 칸 숨김", bmode() == "same" and not page.locator("#themeBox").is_visible() and lay() == [], (bmode(), lay()))
    t = export("뒷면같게", (591, 1772)); z = zipfile.ZipFile(os.path.join(out, "n_뒷면같게.zip")); E = [n for n in z.namelist() if n.endswith(".eps")]
    ok("뒷면 똑같이: 주문내역에 '뒷면은 앞면과 같음', 인쇄 파일 2개가 같은 그림", "뒷면은 앞면과 같음" in t and len(E) == 2 and z.read(E[0], pwd=b"123123") == z.read(E[1], pwd=b"123123"), (t[:300], E))
    go("?ono=TEST&o=KR-s-2-1&t=bkph"); pk("", "s4t"); photo(4); page.keyboard.press("Escape"); page.click('#sideSeg button[data-side="back"]'); page.wait_for_timeout(300)
    photo(); page.wait_for_timeout(300); ok("뒷면(똑같이)에서 사진을 넣으면 뒷면만 따로 — 앞면은 그대로", bmode() is None and sum("🖼" in x for x in lay()) == 1 and "한컷" in now(), (bmode(), lay(), now()))
    page.click('#sideSeg button[data-side="front"]'); page.wait_for_timeout(300); ok("앞면 사진 4장 그대로", sum("🖼" in x for x in lay()) == 4, lay())
    go("?ono=TEST&o=KR-w-1-1&t=tw"); names = [x.get_attribute("aria-label") for x in page.locator("#tplG .tk").all()]; ok("틀 카드에 이름 글씨 없음(그림만)", page.locator("#tplG .tk span").count() == 0 and "".join(page.locator("#tplG .tk").all_inner_texts()).strip() == "")
    ids = [x.get_attribute("data-t") for x in page.locator("#tplG .tk").all()]
    ok("넓게: 윗줄 '글씨 O' / 아랫줄 '글씨 X' — 한컷·두컷·네컷 2×2·6컷(뮤직·인스타 등은 테마로)", page.locator("#tplG .tgL").all_inner_texts() == ["글씨 O", "글씨 X"] and names == ["한컷+글씨", "두컷+글씨", "네컷 2×2+글씨", "6컷+글씨", "한컷", "두컷", "네컷 2×2", "6컷"] and ids == ["p1", "s2t", "g4t", "g6t", "", "s2", "g4", "g6"], (names, ids))
    pk("", "g6t"); photo(6); page.keyboard.press("Escape"); page.screenshot(path=os.path.join(out, "t_6컷글씨.png"), clip=page.locator("#cv").bounding_box()); pv_ok("6컷글씨")
    # 3c) 새 틀을 휴대폰 폭에서: 고르기 → 사진 → 미리보기 → 제작확정 직전
    for q, k, t in [("s", "T", "p1"), ("w", "W", "p1"), ("w", "W", "b1"), ("w", "W", "music"), ("w", "W", "insta")]:
        m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True).new_page(); m.on("pageerror", lambda e: errs.append("m " + str(e)))
        m.route("**/script.google.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false}'))
        m.goto(U + f"?size={q}&side=1&set=1&ono=TEST&t=mm{q}{t}"); m.wait_for_timeout(900); m.tap(f'#themeG button[data-th="{t}"]' if t in UI else f'#left .tk[data-t="{t}"]'); m.wait_for_timeout(400)
        m.set_input_files("#fileCards", cuts[:1]); m.wait_for_timeout(1200); m.screenshot(path=os.path.join(out, f"n_휴대폰_{q}_{t}.png"))
        m.tap("#saveBtn"); m.wait_for_timeout(800); good = m.locator("#pvOk").is_visible() and not m.locator("#pvOk").is_disabled() and not m.locator("#pvWarn").is_visible()
        ok(f"휴대폰 {q}·{t}: 제작확정 직전까지", good); m.screenshot(path=os.path.join(out, f"n_휴대폰_{q}_{t}_미리보기.png")); m.context.close()
    # 3d) 꾸밈 틀(2026-12-09): 딸기우유·별빛 파티·클래식·버터 한컷·체리 체크·폴라로이드·라벤더 6컷 — 사진 넣기, 기본 글씨, 저장 EPS
    th = []
    for q, k, ts in [("s", "T", ["dStraw", "dStar", "dClassic", "dButter"]), ("l", "T", ["dStraw", "dButter"]), ("w", "W", ["dCheck", "dButter", "dPola", "dNap"]), ("wl", "W", ["dCheck", "dPola", "dNap"])]:
        for t in ts:
            go(f"?size={q}&side=1&set=1&ono=TEST&t=d{q}{t}"); pk(k, t); page.wait_for_timeout(300); photo(N[t]); page.keyboard.press("Escape"); page.wait_for_timeout(300)
            f = os.path.join(out, f"d_{q}_{t}.png"); page.screenshot(path=f, clip=page.locator("#cv").bounding_box()); th.append(f)
    ok("꾸밈 틀 13가지 화면", len(th) == 13)
    # 3e) 그림 꾸밈 틀 20종(33 회의, 2026-12-09): 스티커가 다 불러와진 뒤 화면
    th2 = []
    for q, k, ts in [("s", "T", ['k31', 'k17', 'k2', 'k23', 'k6', 'k9', 'k28', 'k8', 'k22', 'k30', 'k3', 'k7', 'k5', 'k16', 'k4']), ("w", "W", ['k23', 'k28', 'k33', 'k10', 'k20', 'k25', 'k24']), ("wl", "W", ['k23', 'k28', 'k33', 'k10', 'k20', 'k25', 'k24'])]:
        for t in ts:
            go(f"?size={q}&side=1&set=1&ono=TEST&t=e{q}{t}"); pk(k, t); page.wait_for_timeout(300); photo(N[t]); page.keyboard.press("Escape"); page.wait_for_timeout(700)
            f = os.path.join(out, f"e_{q}_{t}.png"); page.screenshot(path=f, clip=page.locator("#cv").bounding_box()); th2.append(f)
    ok("그림 꾸밈 틀 화면 29가지", len(th2) == 29)
    th3 = []  # 3f) 인기 검색어 테마 16종(2026-12-09 밤): 네컷+글씨에 입힌 화면, 스티커 6개가 다 불러와졌는지
    for i in range(1, 17):
        t = f"q{i}"; go(f"?size=s&side=1&set=1&ono=TEST&t=f{t}"); pk("T", t); page.wait_for_timeout(300); photo(4); page.keyboard.press("Escape"); page.wait_for_timeout(700)
        f = os.path.join(out, f"f_{t}.png"); page.screenshot(path=f, clip=page.locator("#cv").bounding_box()); th3.append(f)
        if i == 1: ok("첫 화면은 테마 칩 그림 한 장(chips.webp)만 받고, 고르지 않은 테마의 스티커는 안 받는다", page.evaluate(r"(()=>{const u=performance.getEntriesByType('resource').map(e=>e.name);return u.some(x=>x.includes('tpl/chips.webp'))&&!u.some(x=>/tpl\/(k\d+|q[2-9]|q1\d)_/.test(x))})()"))
        ok(f"검색어 테마 {t}: 스티커 6개 불러옴, 테마 글씨 들어감", page.evaluate(f"Promise.all([1,2,3,4,5,6].map(n=>fetch('tpl/{t}_'+n+'.webp').then(r=>r.ok))).then(a=>a.every(Boolean))") and any("✏" in x for x in lay()), lay())
    go("?size=w&side=1&set=1&ono=TEST&t=ek10"); pk("W", "k10"); page.wait_for_timeout(300); photo(4); page.wait_for_timeout(500); export("디데이", (945, 1417))
    go("?size=s&side=1&set=1&ono=TEST&t=ek31"); pk("T", "k31"); page.wait_for_timeout(300); photo(4); page.wait_for_timeout(500); export("귤바구니_작게", (591, 1772))
    go("?size=w&side=1&set=1&ono=TEST&t=dck"); pk("W", "dCheck"); page.wait_for_timeout(300); L = lay(); ok("체리 체크: 기본 글씨", any("GIRLS CLUB" in x for x in L), L)
    photo(4); page.click('#tplBg button[data-b="#1e3a5f"]'); page.wait_for_timeout(200); page.keyboard.press("Escape")
    page.screenshot(path=os.path.join(out, "d_체리체크_남색.png"), clip=page.locator("#cv").bounding_box()); pv_ok("체리체크"); export("체리체크", (945, 1417))
    go("?size=s&side=1&set=1&ono=TEST&t=dst"); pk("T", "dStraw"); page.wait_for_timeout(300); photo(4); edit("you & me", "서연 ♡ 민준"); page.keyboard.press("Escape")
    t = export("딸기우유_작게", (591, 1772)); ok("딸기우유: 주문내역에 글씨", "서연 ♡ 민준" in t)
    # 4) 저장까지
    go("?size=w&side=1&set=1&ono=TEST&t=exp"); pk("W", "insta"); photo()
    page.click("#saveBtn"); page.wait_for_timeout(700); page.click("#pvOk"); page.fill("#oname", "시험")
    with page.expect_download(timeout=60000) as d: page.click("#expAll")
    zp = os.path.join(out, "exp.zip"); d.value.save_as(zp); z = zipfile.ZipFile(zp); eps = [n for n in z.namelist() if n.endswith(".eps")][0]
    eb = z.read(eps, pwd=b"123123"); m0 = re.search(rb"/Width (\d+) /Height (\d+)", eb); open(os.path.join(out, "exp_insta.eps"), "wb").write(eb)
    ok("저장 EPS 이미지 945×1417·칼선", m0 and (int(m0.group(1)), int(m0.group(2))) == (945, 1417) and b"/CutContour" in eb and b"/RDG_WHITE" in eb, m0 and m0.groups())
    # 5) 휴대폰 화면
    mob = lambda: b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True).new_page()
    m = mob(); m.on("pageerror", lambda e: errs.append("m " + str(e)))
    m.goto(U + "?size=w&side=2&set=2&ono=TEST&t=m"); m.wait_for_timeout(900); m.screenshot(path=os.path.join(out, "4_휴대폰_넓게.png"))
    m.tap("#tplOpenH"); m.wait_for_timeout(900); y = m.evaluate("document.querySelector('#tplBox').getBoundingClientRect().top"); ok("휴대폰: 머리줄 단추로 틀 칸으로 내려감", 0 <= y < 500, round(y)); m.screenshot(path=os.path.join(out, "4b_휴대폰_틀테마.png"))
    m.tap('#themeG button[data-th="lock"]'); m.wait_for_timeout(1300); ok("휴대폰: 테마를 고르면 키링이 보이게 위로", m.evaluate("scrollY") < 60 and m.locator("#themeNow").inner_text() == "배경화면", m.evaluate("scrollY"))
    ok("휴대폰: 머리줄 '틀 · 테마 고르기' 보임", m.locator("#tplOpenH").is_visible()); m.screenshot(path=os.path.join(out, "5_휴대폰_편집.png"), full_page=True)
    m2 = mob(); m2.goto(U + "?ono=TEST&t=m2"); m2.wait_for_timeout(900); m2.tap('#pickG button[data-g="L"][data-s="2"]'); m2.tap('#pickQ button[data-q="2"]'); m2.wait_for_timeout(300); m2.screenshot(path=os.path.join(out, "6_휴대폰_옵션없음.png"))
    b.close()
print("오류:", errs); print("실패:", [n for n, c in res if not c], f"({sum(c for _, c in res)}/{len(res)})")
