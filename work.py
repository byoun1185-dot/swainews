"""회사 모드: issue.json 을 엑셀 장표처럼 글만 읽는 화면으로 (work/ 폴더).

build.py 가 main() 끝에서 build_work(B, site, root) 를 부른다. 매일 추가 토큰 없음(같은 issue.json 사용).
꾸밈 없음: 3D·움직임·이모지·네온 없음. 흰 바탕 + 회색 격자 + 작은 글씨.
"""
import re
from urllib.parse import urlparse

DAY_TABS = 10   # 아래 시트 탭에 보이는 일간 개수 (나머지는 '목록' 시트에서)
WEEK_TABS = 4

EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2700-\u27BF\uFE0F\u200D\u2600-\u2604\u2606-\u26FF"
                      "\u2B50\u2B55\u231A\u231B\u23E9-\u23FA\u2190-\u2199\uFE0E]")

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E"
           "%3Crect x='1' y='1' width='14' height='14' rx='2' fill='%23fff' stroke='%23667' /%3E"
           "%3Cpath d='M1 6h14M1 10.5h14M6 1v14' stroke='%23667' /%3E%3C/svg%3E")


def _clean(s):
    s = EMOJI_RE.sub("", str(s or ""))
    return re.sub(r"[ \t]{2,}", " ", s).strip()


class Rows:
    def __init__(self, B):
        self.B = B
        self.rows = []   # (cls, a, b_html, c_html, copy)

    def add(self, a="", b="", c="", cls="", copy=None, b_is_html=False):
        bh = b if b_is_html else self.B.rich(_clean(b))
        self.rows.append((cls, self.B.esc(_clean(a)), bh, c, _clean(copy) if copy else None))

    def blank(self):
        self.rows.append(("gap", "", "", "", None))

    def link(self, url, text=None):
        url = (url or "").strip()
        if not url.startswith(("http://", "https://")):
            return ""
        t = text or (urlparse(url).netloc or url).replace("www.", "")
        return '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (self.B.esc(url), self.B.esc(t))


def _join(*parts, sep=" — "):
    return sep.join(_clean(p) for p in parts if _clean(p))


def _block_rows(R, b):
    t, title = b.get("type"), _clean(b.get("title") or "")
    if t == "text":
        R.add(title or "내용", b["text"])
    elif t == "note":
        R.add(title or "참고", b["text"], cls="note")
    elif t in ("list", "limits"):
        name = title or ("한계" if t == "limits" else "목록")
        for k, s in enumerate(b["items"]):
            R.add(name if k == 0 else "", s)
    elif t == "cards":
        for it in b["items"]:
            R.add(it.get("tag") or title or "항목", _join(it["title"], it["body"]))
    elif t == "steps":
        for k, it in enumerate(b["items"], 1):
            R.add("%s %d" % (title or "단계", k), _join(it["title"], it["body"]))
    elif t == "details":
        for it in b["items"]:
            R.add(it["title"], it["body"])
    elif t == "numbers":
        for it in b["items"]:
            v = _clean(it["value"]) + (" (%s)" % _clean(it["sub"]) if _clean(it.get("sub")) else "")
            R.add(it["label"], v, cls="num")
    elif t == "compare":
        bf, af = b["before"], b["after"]
        R.add(title or "비교", "%s: %s → %s: %s" % (_clean(bf["label"]), _clean(bf["value"]),
                                                   _clean(af["label"]), _clean(af["value"])))
        if _clean(b.get("note")):
            R.add("", b["note"], cls="note")
    elif t == "flip":
        for it in b["items"]:
            R.add(it["front"], it["back"])
    elif t == "rank":
        for k, it in enumerate(b["items"], 1):
            _rank_row(R, k, it["name"], it["value"], it["body"], it.get("url"), it.get("prompt"))
    elif t == "prompts":
        for it in b["items"]:
            R.add("프롬프트", '<span class="pt">%s</span> %s' % (R.B.esc(_clean(it["title"])), R.B.esc(_clean(it["text"]))),
                  cls="copy", copy=it["text"], b_is_html=True)
    elif t == "sources":
        for it in b["items"]:
            R.add("출처", it["title"], R.link(it["url"]), cls="src")


def _rank_row(R, k, name, value, body, url=None, prompt=None):
    R.add("%d위" % k, _join(name + " · " + _clean(value), body), R.link(url or "https://github.com/" + name, "github"))
    if prompt:
        R.add("설치 프롬프트", prompt, cls="copy", copy=prompt)


def issue_rows(B, it):
    R, issue = Rows(B), it["data"]
    kind = "일간" if issue["type"] == "daily" else "주간"
    label = issue.get("label") or issue["date"]
    if issue["type"] == "weekly":
        a, b = B.week_range(it["date"])
        label = "%s ~ %s" % (a.strftime("%m/%d"), b.strftime("%m/%d"))
    R.add("호", "%s · %s" % (kind, label), cls="meta")
    R.add("주제", issue.get("theme", ""), cls="meta")
    if issue.get("intro"):
        R.add("요약", issue["intro"], cls="meta")
    for n, s in enumerate(issue.get("sections", []), 1):
        R.blank()
        R.add(s.get("tag") or kind, "%d. %s" % (n, _clean(s.get("title", ""))), cls="sec")
        if s.get("subtitle"):
            R.add("", s["subtitle"], cls="sub")
        for b in s.get("blocks", []):
            _block_rows(R, b)
    return R.rows


def github_rows(B, gh):
    R = Rows(B)
    rank, repos = gh["rank"], gh["repos"]
    names = {"daily": "일간", "weekly": "주간", "monthly": "월간"}
    R.add("구분", "GitHub 인기 AI 저장소 (%s 기준)" % rank.get("updated", ""), cls="meta")
    for key, nm in names.items():
        sec = rank.get(key) or {}
        R.blank()
        R.add("GitHub", "%s 순위 · 기준: %s, %s" % (nm, B.GH_BASIS.get(key, ""), sec.get("as_of", "")), cls="sec")
        items = sec.get("items") or []
        if not items:
            R.add("", B.GH_EMPTY, cls="sub")
        for k, it in enumerate(items, 1):
            rp = repos.get(it["name"], {})
            _rank_row(R, k, it["name"], it["value"], rp.get("body", ""), None, rp.get("prompt"))
    for m in B.gh_months(gh):
        R.blank()
        R.add("GitHub", "%d월 TOP 10 · 기준: %s" % (int(m["month"][5:]), _clean(m.get("basis"))), m.get("source") and R.link(m["source"], "저장본") or "", cls="sec")
        for k, it in enumerate(m["items"], 1):
            rp = repos.get(it["name"], {})
            _rank_row(R, k, it["name"], it["value"], rp.get("body", ""))
    return R.rows


def list_rows(B, site):
    R = Rows(B)
    R.add("구분", "전체 목록 (최근 것부터)", cls="meta")
    R.blank()
    for it in reversed(site.weeks):
        a, b = B.week_range(it["date"])
        R.add("주간", '<a href="%s">%s ~ %s</a> %s' % (fname(it), a.strftime("%m/%d"), b.strftime("%m/%d"),
                                                   B.esc(_clean(it["data"].get("theme", "")))), b_is_html=True)
    R.blank()
    for it in reversed(site.days):
        R.add("일간", '<a href="%s">%s</a> %s' % (fname(it, site), B.esc(_clean(it["data"].get("label") or it["date"])),
                                                B.esc(_clean(it["data"].get("theme", "")))), b_is_html=True)
    return R.rows


def fname(issue, site=None):
    if issue["type"] == "weekly":
        return "w-%s.html" % issue["date"]
    if site and site.days and issue is site.days[-1]:
        return "./"
    return "d-%s.html" % issue["date"]


def tabs(B, site, current):
    pin, out = [], []
    if site.gh:
        pin.append(("github.html", "GitHub", current == "gh"))
    pin.append(("list.html", "목록", current == "list"))
    for d in list(reversed(site.days))[:DAY_TABS]:
        out.append((fname(d, site), d["date"][5:], d is current))
    for w in list(reversed(site.weeks))[:WEEK_TABS]:
        out.append((fname(w), "주간 " + w["date"][5:], w is current))
    a = lambda xs: "".join('<a href="%s"%s>%s</a>' % (h, ' class="on" aria-current="page"' if on else "", B.esc(t))
                           for h, t, on in xs)
    return '<span class="pin">%s</span>%s' % (a(pin), a(out))   # GitHub·목록은 왼쪽에 고정(밀어도 보임)


def page(B, site, rows, current, sheet, head=("구분", "내용", "출처")):
    year = (site.days[-1]["date"] if site.days else "2026")[:4]
    body = []
    for i, (cls, a, b, c, copy) in enumerate(rows, 2):
        cp = ' data-copy="%s" title="누르면 복사"' % B.esc(copy) if copy else ""
        body.append('<tr%s><th>%d</th><td>%s</td><td%s>%s</td><td>%s</td></tr>'
                    % (' class="%s"' % cls if cls else "", i, a, cp, b, c))
    return ("""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex"><meta name="color-scheme" content="light">
<title>%(year)s_AI동향.xlsx</title><link rel="icon" href="%(fav)s">
<style>%(css)s</style>
<script>try{var z=localStorage.getItem('swai.wrap');if(z==='1'||(z===null&&innerWidth<700))document.documentElement.classList.add('wrap');
var f=localStorage.getItem('swai.zoom');if(f)document.documentElement.style.setProperty('--fs',f+'px');}catch(e){}</script>
</head><body>
<div class="app">
<header class="tb"><span class="fn">%(year)s_AI동향.xlsx</span><span class="ro">읽기 전용</span>
<label class="wk" title="체크를 풀면 원래 화면으로"><input type="checkbox" id="vwork" checked> 회사 모드</label></header>
<div class="rib"><button type="button" id="bwrap" aria-pressed="false">자동 줄 바꿈</button><span class="sh">%(sheet)s</span></div>
<div class="fx"><span class="ref" id="ref">B2</span><span class="fxi">fx</span><div class="fxv" id="fxv"></div></div>
<div class="gw" id="gw"><table class="g"><colgroup><col class="c0"><col class="ca"><col class="cb"><col class="cc"></colgroup>
<thead><tr><th class="cn"></th><th>A</th><th>B</th><th>C</th></tr>
<tr class="hd"><th>1</th><th>%(h0)s</th><th>%(h1)s</th><th>%(h2)s</th></tr></thead>
<tbody>%(rows)s</tbody></table></div>
<footer class="ft"><nav class="tabs" aria-label="시트">%(tabs)s</nav>
<div class="sb"><span id="st">준비</span><span class="zm"><button type="button" id="zo" aria-label="글자 작게">−</button><b id="zv">100%%</b><button type="button" id="zi" aria-label="글자 크게">+</button></span></div></footer>
</div>
<script>%(js)s</script>
</body></html>
""" % {"year": year, "fav": FAVICON, "css": CSS, "sheet": B.esc(sheet), "rows": "".join(body),
       "tabs": tabs(B, site, current), "js": JS, "h0": head[0], "h1": head[1], "h2": head[2]})


def build_work(B, site, root):
    out = root / "work"
    out.mkdir(exist_ok=True)
    keep = set()

    def w(name, text):
        keep.add(name)
        B.write(out / name, text)

    for d in site.days:
        html_ = page(B, site, issue_rows(B, d), d, "일간 " + (d["data"].get("label") or d["date"]))
        if d is site.days[-1]:
            w("index.html", html_)
        w("d-%s.html" % d["date"], html_)
    for wk in site.weeks:
        w("w-%s.html" % wk["date"], page(B, site, issue_rows(B, wk), wk, "주간 " + wk["date"]))
    if site.gh:
        w("github.html", page(B, site, github_rows(B, site.gh), "gh", "GitHub 순위"))
    w("list.html", page(B, site, list_rows(B, site), "list", "전체 목록", ("구분", "제목", "")))
    for p in out.glob("*.html"):   # 지워진 호의 낡은 시트 정리
        if p.name not in keep:
            p.unlink()
    return len(keep)


CSS = r"""
:root{--fs:13px;--line:#e2e2e2;--hd:#f3f3f3;--hdl:#cfcfcf;--acc:#1f7a4d;--txt:#222;--sub:#666}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#fff;color:var(--txt);font:var(--fs)/1.45 "Malgun Gothic","맑은 고딕","Apple SD Gothic Neo",system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-text-size-adjust:100%}
.app{display:flex;flex-direction:column;height:100vh;height:100dvh}
.tb{display:flex;align-items:center;gap:10px;padding:6px 12px;padding-top:max(6px,env(safe-area-inset-top));background:#f7f7f7;border-bottom:1px solid var(--hdl);font-size:12px}
.fn{font-weight:700}
.ro{color:var(--sub);border:1px solid var(--hdl);border-radius:3px;padding:0 5px;font-size:11px}
.wk{margin-left:auto;display:flex;align-items:center;gap:6px;cursor:pointer;-webkit-user-select:none;user-select:none;min-height:30px}
.wk input{width:15px;height:15px;margin:0;accent-color:var(--acc)}
.rib{display:flex;align-items:center;gap:8px;padding:4px 10px;border-bottom:1px solid var(--line);background:#fff;font-size:12px}
.rib button,.zm button{font:inherit;font-size:12px;color:var(--txt);background:#fff;border:1px solid var(--hdl);border-radius:3px;padding:3px 9px;cursor:pointer;min-height:28px}
.rib button[aria-pressed=true]{background:#e3efe8;border-color:var(--acc);color:var(--acc)}
.rib .sh{margin-left:auto;color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fx{display:flex;align-items:stretch;border-bottom:1px solid var(--hdl);font-size:12px;min-height:28px}
.ref{flex:none;width:64px;padding:5px 8px;border-right:1px solid var(--hdl);color:var(--sub)}
.fxi{flex:none;padding:5px 9px;border-right:1px solid var(--line);color:#999;font-style:italic;font-family:Georgia,serif}
.fxv{flex:1;padding:5px 8px;max-height:6.5em;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere}
.gw{flex:1;overflow:auto;-webkit-overflow-scrolling:touch;background:#fff}
.g{border-collapse:separate;border-spacing:0;table-layout:fixed;width:100%;min-width:620px}
.c0{width:40px}.ca{width:110px}.cc{width:150px}
.g th,.g td{border-right:1px solid var(--line);border-bottom:1px solid var(--line);padding:3px 7px;text-align:left;vertical-align:top;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.g thead th{position:sticky;top:0;z-index:2;background:var(--hd);border-color:var(--hdl);font-weight:400;color:#555;text-align:center;height:22px;padding:2px 4px}
.g thead tr.hd th{top:22px;text-align:left;font-weight:700;color:var(--txt);background:#fafafa;padding:3px 7px}
.g thead tr.hd th:first-child,.g thead th.cn{text-align:center;color:#555;font-weight:400}
.g tbody th{position:sticky;left:0;z-index:1;background:var(--hd);border-color:var(--hdl);color:#555;font-weight:400;text-align:center;padding:3px 2px}
.g thead th:first-child{left:0;z-index:3}
.g td:first-child{color:#444}
html.wrap .g td,.g tr.open td{white-space:normal;overflow-wrap:anywhere;word-break:keep-all}
.g td{cursor:cell}
.g tr.sec td{font-weight:700;background:#f4f8f5}
.g tr.meta td:first-child{font-weight:700}
.g tr.sub td,.g tr.note td:nth-child(3){color:var(--sub)}
.g tr.num td:nth-child(3){font-variant-numeric:tabular-nums}
.g tr.gap td{height:1.45em}
.g td[data-copy]{cursor:copy;background:#fbfbf6}
.g td[data-copy] .pt{font-weight:700}
.g td a{color:#1a5fb4;text-decoration:none}.g td a:hover{text-decoration:underline}
.g td.sel{outline:2px solid var(--acc);outline-offset:-2px}
.g tr.selrow th{background:#dbe9e1;color:var(--acc);font-weight:700}
.g strong{font-weight:700}
.ft{border-top:1px solid var(--hdl);background:#f7f7f7;padding-bottom:env(safe-area-inset-bottom)}
.tabs{display:flex;overflow-x:auto;scrollbar-width:thin;border-bottom:1px solid var(--line)}
.tabs a{flex:none;padding:6px 14px;font-size:12px;color:#444;text-decoration:none;border-right:1px solid var(--line);white-space:nowrap}
.tabs a:hover{background:#eee}
.tabs a.on{background:#fff;color:var(--acc);font-weight:700;box-shadow:inset 0 -2px 0 var(--acc)}
.tabs .pin{position:sticky;left:0;z-index:1;flex:none;display:flex;background:#f7f7f7;border-right:2px solid var(--hdl);box-shadow:4px 0 6px -4px rgba(0,0,0,.18)}
.tabs .pin a.on{background:#fff}
.sb{display:flex;align-items:center;justify-content:space-between;padding:2px 10px;font-size:11px;color:var(--sub);min-height:28px}
.zm{display:flex;align-items:center;gap:6px}.zm button{padding:0 8px;min-height:24px}.zm b{font-weight:400;min-width:3em;text-align:center}
:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
@media (max-width:699px){.g{min-width:0}.c0{width:30px}.ca{width:66px}.cc{width:70px}.g th,.g td{padding:3px 5px}.ref{width:48px}.rib .sh{max-width:50vw}}
"""

JS = r"""
(function(){
var H=document.documentElement,gw=document.getElementById('gw'),ref=document.getElementById('ref'),fxv=document.getElementById('fxv'),st=document.getElementById('st');
var bw=document.getElementById('bwrap'),cur=null,tm=0;
function say(t){st.textContent=t;clearTimeout(tm);tm=setTimeout(function(){st.textContent='준비';},2200);}
function sync(){bw.setAttribute('aria-pressed',H.classList.contains('wrap')?'true':'false');}
sync();
bw.addEventListener('click',function(){H.classList.toggle('wrap');sync();try{localStorage.setItem('swai.wrap',H.classList.contains('wrap')?'1':'0');}catch(e){}});
function pick(td,scroll){
  if(cur){cur.classList.remove('sel');cur.parentNode.classList.remove('selrow');}
  cur=td;td.classList.add('sel');td.parentNode.classList.add('selrow');
  ref.textContent='ABC'.charAt(td.cellIndex-1)+td.parentNode.firstChild.textContent;
  fxv.textContent=td.getAttribute('data-copy')||td.textContent;
  if(scroll)td.scrollIntoView({block:'nearest'});
}
function copy(t){
  function ok(){say('복사했음 · 붙여넣기 하면 됨');}
  if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(ok,function(){old(t)&&ok();});}
  else if(old(t))ok();
}
function old(t){var a=document.createElement('textarea');a.value=t;a.setAttribute('readonly','');a.style.position='fixed';a.style.opacity='0';document.body.appendChild(a);a.select();
  var r=false;try{r=document.execCommand('copy');}catch(e){}a.remove();return r;}
gw.addEventListener('click',function(e){
  var td=e.target.closest('td');if(!td||e.target.closest('a'))return;
  var again=td===cur;pick(td);
  if(td.hasAttribute('data-copy')){copy(td.getAttribute('data-copy'));}
  if(!H.classList.contains('wrap')){if(again)td.parentNode.classList.toggle('open');else if(td.scrollWidth>td.clientWidth)td.parentNode.classList.add('open');}
});
document.addEventListener('keydown',function(e){
  if(!cur||e.altKey||e.ctrlKey||e.metaKey)return;
  var tr=cur.parentNode,i=cur.cellIndex,n=null;
  if(e.key==='ArrowDown'){n=tr.nextElementSibling;n=n&&n.cells[i];}
  else if(e.key==='ArrowUp'){n=tr.previousElementSibling;n=n&&n.cells[i];}
  else if(e.key==='ArrowRight'&&i<3)n=tr.cells[i+1];
  else if(e.key==='ArrowLeft'&&i>1)n=tr.cells[i-1];
  else if(e.key==='Enter'){tr.classList.toggle('open');e.preventDefault();return;}
  if(n){pick(n,true);e.preventDefault();}
});
var fs=parseFloat(getComputedStyle(H).getPropertyValue('--fs'))||13,zv=document.getElementById('zv');
function zoom(d){fs=Math.max(11,Math.min(18,fs+d));H.style.setProperty('--fs',fs+'px');zv.textContent=Math.round(fs/13*100)+'%';try{localStorage.setItem('swai.zoom',fs);}catch(e){}}
zoom(0);
document.getElementById('zo').addEventListener('click',function(){zoom(-1);});
document.getElementById('zi').addEventListener('click',function(){zoom(1);});
var c=document.getElementById('vwork');
c.addEventListener('change',function(){if(c.checked)return;
  var cl=false;try{localStorage.removeItem('swai.work');cl=localStorage.getItem('swai.classic')==='1';}catch(e){}
  location.href=cl?'../classic.html':'../?3d';});
addEventListener('pageshow',function(){c.checked=true;});
var first=document.querySelector('.g tbody td:nth-child(3)');if(first)pick(first);
})();
"""
