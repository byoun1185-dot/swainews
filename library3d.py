"""3D 도서관 첫 화면 시안 → lab/library.html

build.py 가 만든 Site 와 build 모듈(B)을 받아 HTML 한 장을 돌려준다.
3D 장면(Three.js)은 lab/library3d.js 가 그린다. 이 파일은 스크롤 정거장과 실제 소식 카드만 만든다.
정거장: 정문(문 열고 입장) → 사서 데스크(검은 고양이 사서, 일간/주간) → 인기 대출 게시판(깃허브 떡상)
       → 서가(지난 호 책장 + 목차 서랍).
실패해도 매일 빌드를 막지 않도록 build.py 쪽에서 try 로 감싸 부른다.
"""
import json
import re

P = "../"  # lab/ 아래에 놓이므로 사이트 루트로 한 칸 올라감
THREE = "https://cdn.jsdelivr.net/npm/three@0.170.0/"
PINS = ("#FF5D8F", "#5FD4FF", "#FFD36B", "#C6FF3D", "#8B7CFF")


def _up(html_text):
    return re.sub(r'href="(days|weeks|github)/', r'href="%s\1/' % P, html_text)


def _first_sentence(s):
    return re.split(r"(?<=[.!?。])\s+|(?<=임\.)\s*|(?<=음\.)\s*", s.strip(), maxsplit=1)[0]


def _issue_panel(B, it, pid, tid, hidden):
    d = it["data"]
    lis = "".join("<li>%s<span>%s</span></li>" % (B.dot_html(s["tag"]), B.rich(s["title"])) for s in d["sections"])
    wk = it["type"] == "weekly"
    ck = ("주간 · %s · %s" % (d["label"], d["covers"])) if wk else ("일간 · %s · %s 소식" % (d["label"], d["covers"]))
    return ('<div class="l3-pnl" role="tabpanel" id="%s" aria-labelledby="%s"%s><p class="l3-ck">%s</p><h3>%s</h3><ul class="l3-li">%s</ul>'
            '<a class="l3-open" href="%s%s/%s/index.html">펼쳐 보기 →</a></div>'
            % (pid, tid, " hidden" if hidden else "", B.esc(ck), B.rich(d["theme"]), lis, P, it["kind"], it["date"]))


BOOK_MAX = 40  # 책으로 미리 볼 수 있는 호 수(최신순). 넘는 옛 호는 바로 기사로 감


def _clip(s, n):
    """문장 단위로 n자 안쪽까지 자름. **굵게** 표시가 반쪽 나면 지움."""
    s = " ".join(str(s).split())
    if len(s) > n:
        out = ""
        for sen in re.split(r"(?<=[.!?。])\s+", s):
            if out and len(out) + len(sen) + 1 > n:
                break
            out = (out + " " + sen).strip()
        s = out if out and len(out) <= n else s[: n - 1].rstrip() + "…"
    if s.count("**") % 2:
        s = s.replace("**", "")
    return s


def _points(blocks, k=3):
    """섹션에서 '핵심 몇 줄'로 보여 줄 항목 고르기 (목록·단계·카드·숫자 등 첫 번째 것)."""
    for b in blocks:
        ty, its = b.get("type"), b.get("items") or []
        if ty in ("list", "limits"):
            items = [str(x) for x in its]
        elif ty in ("steps", "cards", "details"):
            items = [str(x.get("title", "")) for x in its if isinstance(x, dict)]
        elif ty == "rank":
            items = ["%s %s" % (x.get("name", ""), x.get("value", "")) for x in its if isinstance(x, dict)]
        elif ty == "numbers":
            items = ["%s · %s" % (x.get("value", ""), x.get("label", "")) for x in its if isinstance(x, dict)]
        elif ty == "flip":
            items = ["%s → %s" % (x.get("front", ""), x.get("back", "")) for x in its if isinstance(x, dict)]
        else:
            continue
        items = [_clip(i, 72) for i in items if str(i).strip()]
        if items:
            return b.get("title") or "핵심만", items[:k]
    return "", []


def _book(B, it):
    """책 한 권 = 여는 쪽(목차) + 섹션마다 한 쪽 + 마지막 쪽. 쪽마다 HTML 조각."""
    d = it["data"]
    wk = it["type"] == "weekly"
    ck = ("주간 · %s · %s" % (d["label"], d["covers"])) if wk else ("일간 · %s · %s 소식" % (d["label"], d["covers"]))
    href = "%s%s/%s/index.html" % (P, it["kind"], it["date"])
    toc = "".join("<li>%s<span>%s</span></li>" % (B.dot_html(s["tag"]), B.rich(s["title"])) for s in d["sections"])
    pages = ['<p class="bk-ck">%s</p><h3 class="bk-h">%s</h3><p class="bk-p">%s</p><p class="bk-lb">이번 호 목차</p><ol class="bk-toc">%s</ol>'
             % (B.esc(ck), B.rich(d["theme"]), B.rich(_clip(d.get("intro", ""), 190)), toc)]
    for n, s in enumerate(d["sections"], 1):
        text = next((b.get("text", "") for b in s["blocks"] if b.get("type") == "text"), "")
        ptitle, pts = _points(s["blocks"])
        sub = ('<p class="bk-sb">%s</p>' % B.rich(s["subtitle"])) if s.get("subtitle") else ""
        lst = ('<p class="bk-lb">%s</p><ul class="bk-pt">%s</ul>' % (B.rich(ptitle), "".join("<li>%s</li>" % B.rich(x) for x in pts))) if pts else ""
        pages.append('<p class="bk-ck">%02d · %s%s</p><h3 class="bk-h">%s</h3>%s<p class="bk-p">%s</p>%s'
                     % (n, B.dot_html(s["tag"]), B.esc(s["tag"]), B.rich(s["title"]), sub, B.rich(_clip(text, 240)), lst))
    pages.append('<div class="bk-end"><p class="bk-ck">끝까지 넘김 ✓</p><h3 class="bk-h">요약은 여기까지임</h3>'
                 '<p class="bk-p">출처 링크, 자세한 설명, 복붙 프롬프트는 전체 기사에 다 있음.</p>'
                 '<a class="bk-go" href="%s">전체 기사 읽기 →</a><p class="bk-cat" aria-hidden="true">🐈‍⬛ 다 읽은 책은 사서한테 반납 ㄱㄱ</p></div>' % href)
    return {"ck": ck, "t": B.rich(d["theme"]), "href": href, "pages": pages}


CSS = r"""
html{scroll-behavior:smooth}
body.router{background:#120c08}
#l3-cv{position:fixed;inset:0;width:100vw;height:100svh;display:block;z-index:0}
#l3-load{position:fixed;inset:0;display:grid;place-items:center;z-index:1;color:var(--muted);font:600 .875rem var(--mono);background:radial-gradient(120% 90% at 50% 40%,#22301c,#0b0f08);transition:opacity .7s}
#l3-load.off{opacity:0;pointer-events:none}
.l3{position:relative;z-index:2}
.l3-stop{position:relative;height:170svh}
.l3-stop:not(.last){touch-action:pan-y}
.l3-stop.last{height:auto;min-height:100svh}
.l3-stick{position:sticky;top:0;height:100svh;display:flex;flex-direction:column;justify-content:flex-end;padding:0 max(18px,4vw) max(22px,env(safe-area-inset-bottom));pointer-events:none}
.l3-stop.last .l3-stick{position:relative;height:auto;min-height:100svh}
.l3-card{pointer-events:auto;width:min(440px,100%);background:rgba(14,12,20,.78);border:1px solid rgba(255,255,255,.1);border-radius:22px;
  backdrop-filter:blur(14px) saturate(1.2);-webkit-backdrop-filter:blur(14px) saturate(1.2);box-shadow:0 20px 60px -20px rgba(0,0,0,.7);
  transition:opacity .45s,translate .45s;overflow:hidden}
.l3-stop.away .l3-card,.l3-stop.away .l3-hero{opacity:0;translate:0 24px;pointer-events:none}
.l3-hd{padding:16px 18px 0;margin:0;font:700 1.125rem/1.3 var(--disp,inherit);display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.l3-hd small{font:600 .75rem var(--mono);color:var(--muted);letter-spacing:.04em}
.l3-hd .f{font:700 .75rem var(--mono);color:#0A0B05;background:var(--accent);border-radius:6px;padding:3px 6px}
/* 정문 */
.l3-hero{pointer-events:auto;align-self:flex-start;margin:0 0 auto;padding-top:max(70px,12svh);max-width:560px;transition:opacity .5s,translate .5s;text-shadow:0 2px 18px rgba(0,0,0,.55)}
.l3-kick{display:inline-flex;align-items:center;gap:8px;font:700 .75rem var(--mono);letter-spacing:.14em;color:var(--accent);background:rgba(10,12,8,.55);padding:7px 11px;border-radius:999px;margin:0}
.l3-hero h1{font:700 clamp(2.1rem,7vw,4rem)/1.05 var(--disp,inherit);letter-spacing:-.03em;margin:14px 0 10px;color:#fff}
.l3-hero h1 em{font-style:normal;color:var(--accent)}
.l3-hero p{margin:0 0 18px;color:#EDEAF8;font-size:1.0625rem}
.l3-enter{display:inline-flex;gap:8px;align-items:center;text-decoration:none;background:var(--accent);color:#0A0B05;font-weight:800;border-radius:999px;padding:12px 20px}
.l3-scroll{pointer-events:none;align-self:center;font:600 .75rem var(--mono);letter-spacing:.12em;color:#fff;opacity:.85;margin-bottom:8px;animation:l3-b 1.6s ease-in-out infinite}
@keyframes l3-b{50%{translate:0 6px}}
/* 사서 말풍선 (3D 고양이 머리 위) */
#l3-say{position:fixed;left:0;top:0;z-index:3;transform:translate(-50%,-100%);max-width:min(280px,72vw);background:#FFFDF2;color:#1A1424;
  font-weight:800;font-size:.9375rem;line-height:1.4;padding:10px 14px;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35);opacity:0;transition:opacity .3s;pointer-events:none}
#l3-say::after{content:"";position:absolute;left:50%;bottom:-8px;margin-left:-8px;border:8px solid transparent;border-bottom:0;border-top-color:#FFFDF2}
#l3-say.on{opacity:1}
/* 일간/주간 탭 */
.l3-tabs{display:flex;border-bottom:1px solid var(--line);margin-top:10px}
.l3-tabs button{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;border:0;background:none;color:var(--muted);font:inherit;font-weight:800;cursor:pointer;position:relative;touch-action:manipulation}
.l3-tabs button small{font:600 .6875rem var(--mono)}
.l3-tabs button[aria-selected=true]{color:var(--text)}
.l3-tabs button[aria-selected=true]::after{content:"";position:absolute;left:18%;right:18%;bottom:-1px;height:2px;background:var(--accent);box-shadow:0 0 10px var(--accent)}
.l3-tabs button:disabled{opacity:.4;cursor:not-allowed}
.l3-pnl{padding:14px 18px 18px;display:grid;gap:9px}
.l3-pnl[hidden]{display:none}
.l3-ck{font:600 .75rem var(--mono);color:var(--accent);letter-spacing:.06em;margin:0}
.l3-pnl h3{margin:0;font-size:1.125rem;line-height:1.4}
.l3-li{list-style:none;margin:0;padding:0;display:grid;gap:5px}
.l3-li li{display:flex;gap:10px;align-items:baseline;color:#C9C9D6;font-size:.9063rem;line-height:1.45}
.l3-open{justify-self:start;text-decoration:none;background:var(--accent);color:#0A0B05;font-weight:800;border-radius:999px;padding:10px 18px;font-size:.9375rem;margin-top:4px}
.l3-ways{display:flex;gap:8px;flex-wrap:wrap;padding:0 18px 16px}
.l3-way{pointer-events:auto;text-decoration:none;color:var(--text);font-weight:700;font-size:.875rem;border:1px solid var(--line);background:rgba(255,255,255,.04);border-radius:999px;padding:8px 13px}
/* 게시판 */
.l3-notes{list-style:none;margin:0;padding:12px 18px 6px;display:grid;gap:6px}
.l3-notes a{display:grid;grid-template-columns:auto 1fr auto;gap:2px 10px;align-items:baseline;text-decoration:none;color:var(--text);padding:8px 10px;border-radius:12px;background:rgba(255,255,255,.04)}
.l3-notes .rk{font:800 .875rem var(--mono);color:var(--pin)}
.l3-notes b{font-size:.9375rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.l3-notes .stv{font:600 .75rem var(--mono);color:var(--muted)}
.l3-notes p{grid-column:2/4;margin:0;color:#B9B8C8;font-size:.8125rem;line-height:1.4}
/* 서가 */
.l3-stacks .l3-card{width:min(1000px,100%);margin:0 auto}
.l3-stacks .l3-in{padding:6px 14px 14px}
.l3-foot{pointer-events:auto;width:min(440px,100%);margin:14px auto 0;display:grid;gap:8px;text-align:center;color:var(--muted);font-size:.8125rem;
  background:rgba(14,12,20,.7);border:1px solid rgba(255,255,255,.08);border-radius:18px;padding:12px 16px;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
.l3-foot p{margin:0}
.l3-foot a{color:var(--text)}
/* 안내 점 */
.l3-guide{position:fixed;z-index:4;right:max(12px,env(safe-area-inset-right));top:50%;translate:0 -50%;display:grid;gap:6px;margin:0;padding:8px;list-style:none;
  background:rgba(14,12,20,.6);border:1px solid rgba(255,255,255,.08);border-radius:999px;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
.l3-guide a{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;text-decoration:none;font-size:1rem;opacity:.55;transition:opacity .2s,background .2s}
.l3-guide a[aria-current]{opacity:1;background:rgba(198,255,61,.18);box-shadow:inset 0 0 0 1px var(--accent)}
.l3-guide a:focus-visible,.l3-way:focus-visible,.l3-open:focus-visible,.l3-enter:focus-visible,.l3-tabs button:focus-visible,.l3-notes a:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
@media (max-width:767px){
  .l3-guide{top:auto;bottom:auto;top:max(10px,env(safe-area-inset-top));right:50%;translate:50% 0;display:flex}
  .l3-guide a{width:32px;height:32px}
  .l3-hero{padding-top:max(76px,14svh)}
  .l3-card{width:100%}
  .l3-desk .l3-card .l3-li li:nth-child(n+3){display:none}
  .l3-notes p{display:none}
  .l3-stop.last .l3-stick{padding-top:64px}
}
@media (min-width:768px){ .l3-board .l3-stick{align-items:flex-end} }
/* WebGL 없거나 3D 실패: 카드만 차례로 */
html.l3-nogl #l3-cv,html.l3-nogl #l3-load{display:none}
html.l3-nogl .l3-stop{height:auto}
html.l3-nogl .l3-stick{position:relative;height:auto;padding-top:24px}
html.l3-nogl .l3-stop.away .l3-card,html.l3-nogl .l3-stop.away .l3-hero{opacity:1;translate:none}
@media (prefers-reduced-motion:reduce){.l3-scroll{animation:none}html{scroll-behavior:auto}}
/* ===== 책 펼쳐 읽기 (촤라락) ===== */
dialog.bk{--pw:min(440px,44vw);--ph:min(620px,calc(100svh - 150px));position:fixed;inset:0;width:100%;height:100%;max-width:none;max-height:none;margin:0;padding:0;border:0;background:transparent;color:#1D1726;overflow:hidden}
dialog.bk[open]{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px}
dialog.bk::backdrop{background:rgba(12,8,4,.76);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px)}
.bk-book{position:relative;width:calc(var(--pw) * 2);height:var(--ph);perspective:2600px;touch-action:pan-y}
.bk-book::after{content:"";position:absolute;left:4%;right:4%;bottom:-26px;height:40px;background:radial-gradient(closest-side,rgba(0,0,0,.55),transparent);z-index:-1}
.bk-pg,.bk-f,.bk-b{background:#F7F0DE;color:#1D1726}
.bk-pg{position:absolute;top:0;width:var(--pw);height:100%;overflow:hidden;box-shadow:0 30px 60px -30px rgba(0,0,0,.8)}
.bk-l{left:0;border-radius:16px 3px 3px 16px;background:linear-gradient(to left,rgba(110,70,30,.22),rgba(110,70,30,0) 10%),#F7F0DE}
.bk-r{left:var(--pw);border-radius:3px 16px 16px 3px;background:linear-gradient(to right,rgba(110,70,30,.24),rgba(110,70,30,0) 10%),#F7F0DE}
.bk-book.closed .bk-l{visibility:hidden}
.bk-in{position:absolute;inset:0;padding:30px 30px 34px;overflow:auto;overscroll-behavior:contain;display:flex;flex-direction:column;gap:10px}
.bk-leaf{position:absolute;top:0;width:var(--pw);height:100%;transform-style:preserve-3d;transform-origin:left center;will-change:transform}
.bk-leaf.rv{transform-origin:right center}
.bk-f,.bk-b{position:absolute;inset:0;overflow:hidden;-webkit-backface-visibility:hidden;backface-visibility:hidden;border-radius:3px 16px 16px 3px}
.bk-b{transform:rotateY(180deg);border-radius:16px 3px 3px 16px}
.bk-leaf.rv .bk-f{border-radius:16px 3px 3px 16px}.bk-leaf.rv .bk-b{border-radius:3px 16px 16px 3px}
.bk-sh{position:absolute;inset:0;pointer-events:none;opacity:0;background:linear-gradient(to right,rgba(40,20,0,.5),rgba(40,20,0,.08) 55%,rgba(255,255,255,.18))}
.bk-blank{background:repeating-linear-gradient(transparent 0 25px,rgba(70,45,20,.13) 25px 27px) 34px 58px/calc(100% - 68px) calc(100% - 100px) no-repeat,#F4ECD7}
.bk-cov{color:#F3ECFF;background:radial-gradient(120% 80% at 30% 20%,#6A52E8,#3A2A9A 55%,#231868);display:flex;flex-direction:column;justify-content:center;gap:12px;padding:34px}
.bk-cov::before{content:"";position:absolute;inset:14px;border:1.5px solid rgba(198,255,61,.55);border-radius:10px;pointer-events:none}
.bk-cov .k{font:700 .75rem var(--mono);letter-spacing:.14em;color:#C6FF3D;margin:0}
.bk-cov h3{margin:0;font:800 clamp(1.3rem,3.2vw,1.75rem)/1.3 var(--disp,inherit);letter-spacing:-.02em}
.bk-cov .c{margin:auto 0 0;font-size:2.4rem}
.bk-endp{background:radial-gradient(circle at 30% 30%,#4E3AC0 0 2px,transparent 3px) 0 0/22px 22px,radial-gradient(circle at 70% 70%,#C6FF3D 0 1.5px,transparent 2.5px) 0 0/22px 22px,#2C1F7A}
.bk-ck{margin:0;font:700 .75rem var(--mono);letter-spacing:.06em;color:#5A3FD1;display:flex;align-items:center;gap:6px}
.bk-h{margin:0;font:800 1.25rem/1.4 var(--disp,inherit);letter-spacing:-.02em;color:#1D1726}
.bk-sb{margin:-4px 0 0;color:#6A5F78;font-weight:700;font-size:.9063rem;line-height:1.5}
.bk-p{margin:0;color:#3A3346;font-size:.9688rem;line-height:1.75}
.bk-p strong,.bk-pt strong,.bk-toc strong{color:#1D1726}
.bk-lb{margin:6px 0 0;font:800 .75rem var(--mono);color:#8A6A30;letter-spacing:.08em}
.bk-toc,.bk-pt{margin:0;padding:0;list-style:none;display:grid;gap:7px}
.bk-toc li,.bk-pt li{display:flex;gap:9px;align-items:baseline;color:#2C2536;font-size:.9375rem;line-height:1.5}
.bk-pt li::before{content:"✦";color:#5A3FD1;font-size:.75rem}
.bk-end{margin:auto 0;display:grid;gap:12px;justify-items:start}
.bk-go{text-decoration:none;background:#1D1726;color:#C6FF3D;font-weight:800;border-radius:999px;padding:12px 20px}
.bk-cat{margin:6px 0 0;color:#8A7F96;font-size:.8125rem}
.bk-orn{margin:auto;font-size:2.4rem;opacity:.35}
.bk-in.reveal>*{animation:bk-up .5s cubic-bezier(.2,.8,.2,1) both}
.bk-in.reveal>:nth-child(2){animation-delay:.06s}.bk-in.reveal>:nth-child(3){animation-delay:.12s}.bk-in.reveal>:nth-child(4){animation-delay:.18s}.bk-in.reveal>:nth-child(n+5){animation-delay:.24s}
@keyframes bk-up{from{opacity:0;translate:0 10px}}
.bk-bar{display:flex;align-items:center;gap:10px;color:#F3ECFF}
.bk-nav{width:46px;height:46px;border-radius:50%;border:1px solid rgba(255,255,255,.2);background:rgba(255,255,255,.08);color:#fff;font-size:1.375rem;cursor:pointer;touch-action:manipulation}
.bk-nav:disabled{opacity:.3;cursor:default}
.bk-no{min-width:78px;text-align:center;font:700 .8125rem var(--mono)}
.bk-full{text-decoration:none;background:var(--accent);color:#0A0B05;font-weight:800;border-radius:999px;padding:12px 18px;margin-left:6px}
.bk-x{position:absolute;top:max(14px,env(safe-area-inset-top));right:max(14px,env(safe-area-inset-right));width:44px;height:44px;border-radius:50%;border:1px solid rgba(255,255,255,.2);background:rgba(20,14,30,.7);color:#fff;font-size:1.25rem;cursor:pointer}
.bk-nav:focus-visible,.bk-full:focus-visible,.bk-x:focus-visible,.bk-go:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.bk-hint{margin:-6px 0 0;color:rgba(243,236,255,.6);font-size:.75rem}
@media (max-width:767px){
  dialog.bk{--pw:min(420px,calc(100vw - 28px));--ph:min(620px,calc(100svh - 196px))}
  dialog.bk[open]{padding-top:46px;gap:12px}
  .bk-book{width:var(--pw)}
  .bk-l{display:none}
  .bk-r{left:0;border-radius:4px 16px 16px 4px}
  .bk-in{padding:26px 22px 30px}
  .bk-full{padding:11px 14px}
}
"""

JS = r"""
(function(){
var H=document.documentElement;
/* 배경 움직임 스위치 */
var sws=document.querySelectorAll('.mswitch');
function sync(){var on=!H.classList.contains('still');Array.prototype.forEach.call(sws,function(b){b.setAttribute('aria-checked',on?'true':'false');});}
Array.prototype.forEach.call(sws,function(b){b.addEventListener('click',function(){var st=H.classList.toggle('still');try{localStorage.setItem('swai.still',st?'1':'0');}catch(e){}sync();});});
sync();
/* 기기에 맞는 화면으로 바로 연결 */
try{var ph=swaiPhone();Array.prototype.forEach.call(document.querySelectorAll('a[href$="/index.html"]'),function(a){var h=a.getAttribute('href');if(/^\.\.\/(days|weeks)\//.test(h))a.setAttribute('href',h.replace(/index\.html$/,ph?'phone.html':'pc.html'));});}catch(e){}
/* 일간/주간 탭 */
var tabs=[].slice.call(document.querySelectorAll('.l3-tabs [role=tab]'));
function pick(t){tabs.forEach(function(x){var on=x===t;x.setAttribute('aria-selected',on?'true':'false');x.tabIndex=on?0:-1;document.getElementById(x.getAttribute('aria-controls')).hidden=!on;});}
tabs.forEach(function(t,k){t.addEventListener('click',function(){if(!t.disabled)pick(t);});
  t.addEventListener('keydown',function(e){var d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(!d)return;e.preventDefault();
    var n=tabs[(k+d+tabs.length)%tabs.length];if(n.disabled)return;pick(n);n.focus();});});
/* 책 펼쳐 읽기: 기사 링크를 누르면 책이 열리고 촤라락 넘어가며 내용이 보임 */
(function(){
var dlg=document.getElementById('bk');if(!dlg||!dlg.showModal||!document.body.animate)return;
var BK={};try{BK=JSON.parse(document.getElementById('l3-books').textContent||'{}');}catch(e){}
var book=document.getElementById('bk-book'),Lp=book.querySelector('.bk-l .bk-in'),Rp=book.querySelector('.bk-r .bk-in');
var no=dlg.querySelector('.bk-no'),full=dlg.querySelector('.bk-full'),prev=dlg.querySelector('.bk-nav[data-d="-1"]'),next=dlg.querySelector('.bk-nav[data-d="1"]');
var mq=matchMedia('(max-width:767px)'),rm=matchMedia('(prefers-reduced-motion: reduce)');
var cur=null,pg=0,busy=false,ph=false,src=null,timers=[];
function quiet(){return rm.matches||H.classList.contains('still');}
function total(){return cur.pages.length;}
function html(i){return i>=0&&i<total()?cur.pages[i]:'<div class="bk-orn" aria-hidden="true">🐈‍⬛</div>';}
function last(){return ph?total()-1:Math.ceil(total()/2)*2-2;}
function setNo(){no.textContent=ph?(pg+1)+' / '+total():(pg+1)+'–'+Math.min(pg+2,total())+' / '+total();prev.disabled=pg<=0;next.disabled=pg>=last();}
function fill(el,i,rev){el.innerHTML=html(i);el.scrollTop=0;[].forEach.call(el.querySelectorAll('.bk-go'),function(g){g.href=full.href;});el.classList.remove('reveal');if(rev){void el.offsetWidth;el.classList.add('reveal');}}
function show(rev){if(ph){fill(Rp,pg,rev);}else{fill(Lp,pg,rev);fill(Rp,pg+1,rev);}setNo();}
function leaf(side,front,back,fcls,bcls){var d=document.createElement('div');d.className='bk-leaf'+(side==='l'?' rv':'');d.setAttribute('aria-hidden','true');
  d.style.left=(side==='l'||ph)?'0':'var(--pw)';
  d.innerHTML='<div class="bk-f '+(fcls||'')+'"><div class="bk-in">'+(front||'')+'</div><i class="bk-sh"></i></div><div class="bk-b '+(bcls||'')+'"><div class="bk-in">'+(back||'')+'</div><i class="bk-sh"></i></div>';
  book.appendChild(d);return d;}
function turn(d,to,dur,delay,fade){var o={duration:dur,delay:delay||0,easing:'cubic-bezier(.42,.02,.28,1)',fill:'both'};
  var k=[{transform:'rotateY(0deg)'},{transform:'rotateY('+to+'deg)'}];if(fade){k[0].opacity=1;k.splice(1,0,{opacity:1,offset:.55});k[2].opacity=0;}
  var sh=d.querySelectorAll('.bk-sh');sh[0].animate([{opacity:0},{opacity:.5,offset:.5},{opacity:.5}],o);sh[1].animate([{opacity:.5},{opacity:.5,offset:.5},{opacity:0}],o);
  return d.animate(k,o);}
function later(f,ms){timers.push(setTimeout(f,ms));}
function clear(){timers.forEach(clearTimeout);timers=[];book.getAnimations({subtree:true}).forEach(function(a){a.cancel();});
  [].slice.call(book.querySelectorAll('.bk-leaf')).forEach(function(d){d.remove();});book.classList.remove('closed');busy=false;}
var COVER=function(){return '<p class="k">SwAI 도서관 · 대출 중</p><h3>'+cur.t+'</h3><p class="k">'+cur.ck.replace(/</g,'&lt;')+'</p><p class="c" aria-hidden="true">🐈‍⬛</p>';};
function open(key,href,a){
  clear();cur=BK[key];ph=mq.matches;pg=0;src=a;full.href=href;
  show(false);dlg.setAttribute('aria-label',cur.ck+' 미리보기');dlg.showModal();H.classList.add('bk-open');
  if(quiet()){show(true);return;}
  busy=true;book.classList.add('closed');
  var S=ph?'0':'-25%',N=ph?6:8,t0=420,cv=680,gap=ph?80:70,dur=ph?520:600;
  book.animate([{transform:'translateX('+S+') translateY(40px) scale(.72)',opacity:0,easing:'cubic-bezier(.2,.8,.2,1)'},
    {transform:'translateX('+S+') translateY(0) scale(1)',opacity:1,offset:t0/(t0+cv),easing:'cubic-bezier(.45,0,.25,1)'},
    {transform:'translateX(0) translateY(0) scale(1)',opacity:1}],{duration:t0+cv,fill:'both'});
  var cov=leaf('r',COVER(),'','bk-cov','bk-endp');cov.style.zIndex=50;turn(cov,ph?-165:-180,cv,t0,ph);
  later(function(){cov.style.zIndex=60;},t0+cv/2);
  for(var i=0;i<N;i++)(function(i){var lastOne=i===N-1;
    var d=leaf('r','',lastOne&&!ph?html(0):'','bk-blank',lastOne&&!ph?'':'bk-blank');d.style.zIndex=40-i;
    var st=t0+cv*0.62+i*gap;turn(d,ph?-165:-180,dur,st,ph);later(function(){d.style.zIndex=61+i;},st+dur/2);})(i);
  later(function(){clear();show(true);},t0+cv*0.62+(N-1)*gap+dur+40);
}
function go(dir){
  if(busy||!cur)return;var to=pg+dir*(ph?1:2);if(to<0||to>last())return;
  if(quiet()){pg=to;show(true);return;}
  busy=true;var d,a;
  if(ph&&dir>0){d=leaf('r',html(pg),'');pg=to;fill(Rp,pg,true);a=turn(d,-165,560,0,true);}
  else if(ph){d=leaf('r',html(to),'');d.animate([{transform:'rotateY(-165deg)',opacity:0},{transform:'rotateY(-60deg)',opacity:1,offset:.45},{transform:'rotateY(0deg)',opacity:1}],{duration:560,easing:'cubic-bezier(.42,.02,.28,1)',fill:'both'});
    pg=to;a={finished:new Promise(function(r){later(r,580);})};later(function(){fill(Rp,pg,false);},560);}
  else if(dir>0){d=leaf('r',html(pg+1),html(to));d.style.zIndex=30;fill(Rp,to+1,true);a=turn(d,-180,700);pg=to;later(function(){fill(Lp,pg,false);},700);}
  else{d=leaf('l',html(pg),html(to+1));d.style.zIndex=30;fill(Lp,to,true);a=turn(d,180,700);pg=to;later(function(){fill(Rp,pg+1,false);},700);}
  setNo();
  a.finished.then(function(){later(function(){d.remove();busy=false;},20);});
}
prev.addEventListener('click',function(){go(-1);});next.addEventListener('click',function(){go(1);});
dlg.querySelector('.bk-x').addEventListener('click',function(){dlg.close();});
dlg.addEventListener('click',function(e){if(e.target===dlg)dlg.close();});
dlg.addEventListener('keydown',function(e){if(e.key==='ArrowRight'){e.preventDefault();go(1);}else if(e.key==='ArrowLeft'){e.preventDefault();go(-1);}});
dlg.addEventListener('close',function(){clear();H.classList.remove('bk-open');if(src&&src.isConnected)try{src.focus({preventScroll:true});}catch(e){}});
var wacc=0,wt=0;dlg.addEventListener('wheel',function(e){if(e.target.closest('.bk-in')){var s=e.target.closest('.bk-in');if(s.scrollHeight>s.clientHeight+2)return;}
  e.preventDefault();var now=Date.now();if(now-wt>300)wacc=0;wt=now;wacc+=Math.abs(e.deltaY)>Math.abs(e.deltaX)?e.deltaY:e.deltaX;
  if(Math.abs(wacc)>50){go(wacc>0?1:-1);wacc=0;}},{passive:false});
var sx=null,sy=0;book.addEventListener('pointerdown',function(e){if(e.pointerType==='mouse')return;sx=e.clientX;sy=e.clientY;});
book.addEventListener('pointerup',function(e){if(sx===null)return;var dx=e.clientX-sx,dy=e.clientY-sy;sx=null;if(Math.abs(dx)>45&&Math.abs(dx)>Math.abs(dy)*1.3)go(dx<0?1:-1);});
book.addEventListener('pointercancel',function(){sx=null;});
document.addEventListener('click',function(e){
  if(e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
  var a=e.target.closest&&e.target.closest('a[href]');if(!a||dlg.contains(a))return;
  var m=/(?:^|\/)(days|weeks)\/(\d{4}-\d{2}-\d{2})\//.exec(a.getAttribute('href'));if(!m||!BK[m[1]+'/'+m[2]])return;
  e.preventDefault();var dw=a.closest('dialog');if(dw&&dw.open)dw.close();
  open(m[1]+'/'+m[2],a.href,a);
});
})();
/* 3D 장면 준비가 6초 안에 안 되면 카드만 보여 줌 */
setTimeout(function(){if(!window.__l3ready&&!window.__l3boot)H.classList.add('l3-nogl');},8000);
setTimeout(function(){if(!window.__l3ready)H.classList.add('l3-nogl');},30000);
})();
"""


def build_library(B, site):
    days, weeks = list(site.days), list(site.weeks)
    today = days[-1] if days else None
    week = weeks[-1] if weeks else None

    # 사서 데스크: 일간/주간 고르는 카드
    if today or week:
        first = today or week
        t_d = ('<button type="button" role="tab" id="l3-t-d" aria-controls="l3-p-d" aria-selected="%s"%s%s>📰 일간 <small>%s</small></button>'
               % ("true" if today else "false", "" if today else " disabled", "" if today else ' tabindex="-1"',
                  B.esc(today["data"]["label"]) if today else "없음"))
        t_w = ('<button type="button" role="tab" id="l3-t-w" aria-controls="l3-p-w" aria-selected="%s" tabindex="%s"%s>🗓 주간 <small>%s</small></button>'
               % ("true" if first is week else "false", "0" if first is week else "-1", "" if week else " disabled",
                  B.esc(week["data"]["label"]) if week else "아직 없음"))
        panels = (_issue_panel(B, today, "l3-p-d", "l3-t-d", False) if today else '<div class="l3-pnl" role="tabpanel" id="l3-p-d" aria-labelledby="l3-t-d" hidden></div>')
        panels += (_issue_panel(B, week, "l3-p-w", "l3-t-w", first is not week) if week else '<div class="l3-pnl" role="tabpanel" id="l3-p-w" aria-labelledby="l3-t-w" hidden></div>')
        desk = '<div class="l3-tabs" role="tablist" aria-label="뭐 읽을지 고르기">%s%s</div>%s' % (t_d, t_w, panels)
        say = "어서 와냥! 오늘 뭐 읽을래?"
    else:
        desk = '<p class="l3-pnl">아직 입고된 호 없음</p>'
        say = "아직 입고된 책이 없다냥… 내일 아침 7시에 다시 와!"

    # 인기 대출 게시판: 깃허브 오늘 TOP 5 (3D 게시판 메모에도 같은 데이터)
    notes, gh = "", []
    if site.gh:
        repos = site.gh["repos"]
        for k, it in enumerate(site.gh["rank"]["daily"]["items"][:5]):
            body = repos.get(it["name"], {}).get("body", "")
            gh.append({"n": it["name"], "v": it["value"]})
            notes += ('<li><a href="%sgithub/index.html" style="--pin:%s"><span class="rk">%d</span><b>%s</b>'
                      '<span class="stv">%s</span><p>%s</p></a></li>'
                      % (P, PINS[k % len(PINS)], k + 1, B.esc(it["name"]), B.esc(it["value"]), B.esc(_first_sentence(body))))
    board = ('<ol class="l3-notes">%s</ol>' % notes) if notes else '<p class="l3-pnl">%s</p>' % B.esc(B.GH_EMPTY)

    shelf = _up(B.shelf_html(site))
    npast = len(B.past_issues(site))
    SW = ('<button type="button" class="mswitch" role="switch" aria-checked="true">'
          '<span class="sw-l">배경 움직임</span><span class="sw-t" aria-hidden="true"><i></i></span></button>')
    data = json.dumps({"gh": gh, "say": say, "npast": npast}, ensure_ascii=False).replace("</", "<\\/")
    issues = sorted(days + weeks, key=lambda i: i["date"], reverse=True)[:BOOK_MAX]
    books = json.dumps({"%s/%s" % (i["kind"], i["date"]): _book(B, i) for i in issues}, ensure_ascii=False).replace("</", "<\\/")
    # modulepreload 는 "three" 이름표가 없는 본체만. 나머지는 'three'를 불러서, 미리 해석되면 이름표 지도보다 먼저 실패할 수 있음
    # → 내려받기만 미리(preload, 해석 안 함) 해 둠
    pre = '<link rel="modulepreload" href="%sbuild/three.module.js">' % THREE + "".join('<link rel="preload" as="script" crossorigin href="%s%s">' % (THREE, f) for f in ("examples/jsm/postprocessing/EffectComposer.js", "examples/jsm/postprocessing/UnrealBloomPass.js",
            "examples/jsm/postprocessing/RenderPass.js", "examples/jsm/postprocessing/OutputPass.js", "examples/jsm/postprocessing/Pass.js",
            "examples/jsm/postprocessing/ShaderPass.js", "examples/jsm/postprocessing/MaskPass.js", "examples/jsm/shaders/CopyShader.js",
            "examples/jsm/shaders/LuminosityHighPassShader.js", "examples/jsm/shaders/OutputShader.js",
            "examples/jsm/geometries/RoundedBoxGeometry.js", "examples/jsm/environments/RoomEnvironment.js")) + '<link rel="preload" as="script" crossorigin href="library3d.js">'
    bk = ('<dialog class="bk" id="bk" aria-label="책 미리보기"><div class="bk-book" id="bk-book">'
          '<div class="bk-pg bk-l"><div class="bk-in"></div></div><div class="bk-pg bk-r"><div class="bk-in"></div></div></div>'
          '<div class="bk-bar"><button type="button" class="bk-nav" data-d="-1" aria-label="이전 쪽">‹</button>'
          '<span class="bk-no" aria-live="polite"></span><button type="button" class="bk-nav" data-d="1" aria-label="다음 쪽">›</button>'
          '<a class="bk-full" href="#">전체 기사 →</a></div><p class="bk-hint">옆으로 밀거나 휠 굴리면 한 장씩 넘어감</p>'
          '<button type="button" class="bk-x" aria-label="책 덮기">✕</button></dialog>')

    body = (
        '<canvas id="l3-cv" aria-hidden="true"></canvas><div id="l3-load">도서관 불 켜는 중…</div>'
        '<div id="l3-say" role="status" aria-live="polite"></div>'
        '<nav aria-label="관내 안내"><ol class="l3-guide">'
        '<li><a href="#door" aria-label="정문" title="정문">🚪</a></li><li><a href="#desk" aria-label="사서 데스크" title="사서 데스크">🐈‍⬛</a></li>'
        '<li><a href="#board" aria-label="인기 대출 게시판" title="인기 대출 게시판">🔥</a></li><li><a href="#stacks" aria-label="서가 · 지난 호" title="서가 · 지난 호">📚</a></li></ol></nav>'
        '<main class="l3">'
        '<section class="l3-stop l3-door" id="door" data-stop="0" aria-labelledby="l3-h"><div class="l3-stick">'
        '<div class="l3-hero"><p class="l3-kick"><span>Sw<b>AI</b> 도서관 · 24시 운영</span></p>'
        '<h1 id="l3-h">AI판 소식,<br>다 여기 <em>꽂혀 있음</em></h1>'
        '<p>밤새 터진 건 고양이 사서가 아침 7시에 입고해 둠. 내리면 문 열림 🚪</p>'
        '<a class="l3-enter" href="#desk">문 열고 입장 ↓</a></div>'
        '<p class="l3-scroll" aria-hidden="true">SCROLL ↓</p></div></section>'
        '<section class="l3-stop l3-desk" id="desk" data-stop="1" aria-labelledby="l3-h1"><div class="l3-stick"><div class="l3-card">'
        '<h2 class="l3-hd" id="l3-h1"><span class="f">1F</span>사서 데스크<small>고양이 누르면 대답함</small></h2>%s'
        '<div class="l3-ways"><a class="l3-way" href="#board">🔥 깃허브 떡상</a><a class="l3-way" href="#stacks">📚 지난 호 %d권</a></div>'
        '</div></div></section>'
        '<section class="l3-stop l3-board" id="board" data-stop="2" aria-labelledby="l3-h2"><div class="l3-stick"><div class="l3-card">'
        '<h2 class="l3-hd" id="l3-h2"><span class="f">2F</span>인기 대출 게시판<small>깃허브 오늘 떡상 AI</small></h2>%s'
        '<div class="l3-ways"><a class="l3-way" href="%sgithub/index.html">순위 전체 구경 ㄱㄱ →</a></div>'
        '</div></div></section>'
        '<section class="l3-stop l3-stacks last" id="stacks" data-stop="3" aria-labelledby="l3-h3"><div class="l3-stick"><div class="l3-card">'
        '<h2 class="l3-hd" id="l3-h3"><span class="f">3F</span>서가 · 지난 호<small>%d권 입고</small></h2><div class="l3-in">%s</div></div>'
        '<div class="l3-foot">%s<p>🧪 3D 시험용 화면 · <a href="%s">지금 첫 화면 보기</a></p></div>'
        '</div></section>'
        '</main>'
        '%s<script id="l3-books" type="application/json">%s</script>'
        '<script id="l3-data" type="application/json">%s</script>'
        '<script type="importmap">{"imports":{"three":"%sbuild/three.module.js","three/addons/":"%sexamples/jsm/"}}</script>'
        '%s<script type="module" src="library3d.js"></script>'
        % (desk, npast, board, P, npast, shelf, SW, P, bk, books, data, THREE, THREE, pre))
    return B.shell("스와이 · 3D 도서관 (시험용)", "router", B.CSS_BASE + B.CSS_SHELF + CSS, body, B.DETECT_JS + JS + B.JS_SHELF)
