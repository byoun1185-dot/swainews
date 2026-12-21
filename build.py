#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 현황 정적 사이트 생성기 (표준 라이브러리만 사용).

사용법:  py build.py [--root PATH]
  root/days/*/issue.json, root/weeks/*/issue.json 을 읽어
  각 폴더에 index.html(자동 연결), pc.html, phone.html 을, root 에 index.html 을 만든다.
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

# ----------------------------------------------------------------------------
# 상수
# ----------------------------------------------------------------------------
TAG_COLORS = {
    "Anthropic": "#FF8A4C", "OpenAI": "#3DFFB4", "Google": "#4CB6FF",
    "Meta": "#7C8CFF", "Microsoft": "#2EE6FF", "xAI": "#B8B8C8",
    "국내": "#FF5C8A", "오픈소스": "#C6FF3D", "도구": "#B98CFF",
    "정책": "#FFD23D", "활용": "#C6FF3D", "GitHub": "#E6E6F0",
}
DEFAULT_TAG_COLOR = "#9A9AA6"
BLOCK_TYPES = ("text", "list", "cards", "steps", "numbers", "compare", "flip",
               "details", "rank", "limits", "note", "prompts", "sources")
FONT_URL = ("https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/"
            "variable/pretendardvariable-dynamic-subset.min.css")
DISP_FONT_URL = "https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Space+Grotesk:wght@500;600;700&display=swap"
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
NUM_RE = re.compile(r"[-+]?\d[\d,]*\.?\d*")
WARNINGS = []


# ----------------------------------------------------------------------------
# 검증
# ----------------------------------------------------------------------------
class Errs:
    def __init__(self, path):
        self.path = path
        self.items = []

    def add(self, field, msg):
        self.items.append("%s :: %s : %s" % (self.path, field, msg))


def is_str(v):
    return isinstance(v, str) and v.strip() != ""


def need_str(e, obj, key, field, required=True):
    v = obj.get(key) if isinstance(obj, dict) else None
    if v is None or v == "":
        if required:
            e.add(field + "." + key if field else key, "필수 항목이 없습니다")
        return
    if not isinstance(v, str):
        e.add(field + "." + key if field else key, "문자열이어야 합니다")


def need_list(e, obj, key, field, required=True):
    v = obj.get(key)
    if not isinstance(v, list) or (required and not v):
        e.add("%s.%s" % (field, key), "비어 있지 않은 목록이어야 합니다")
        return []
    return v


def validate_items(e, items, field, keys, optional=()):
    for i, it in enumerate(items):
        f = "%s[%d]" % (field, i)
        if not isinstance(it, dict):
            e.add(f, "객체여야 합니다")
            continue
        for k in keys:
            if k not in it or it[k] in (None, ""):
                e.add(f + "." + k, "필수 항목이 없습니다")
            elif not isinstance(it[k], (str, int, float)) or isinstance(it[k], bool):
                e.add(f + "." + k, "문자열이어야 합니다")
        for k in optional:
            if k in it and it[k] is not None and not isinstance(it[k], (str, int, float)):
                e.add(f + "." + k, "문자열이어야 합니다")


def validate_block(e, b, field):
    if not isinstance(b, dict):
        e.add(field, "블록은 객체여야 합니다")
        return
    t = b.get("type")
    if t not in BLOCK_TYPES:
        e.add(field + ".type", "알 수 없는 블록 종류: %r (허용: %s)" % (t, ", ".join(BLOCK_TYPES)))
        return
    if "title" in b and b["title"] is not None and not isinstance(b["title"], str):
        e.add(field + ".title", "문자열이어야 합니다")
    if t in ("text", "note"):
        need_str(e, b, "text", field)
    elif t in ("list", "limits"):
        items = need_list(e, b, "items", field)
        for i, s in enumerate(items):
            if not isinstance(s, str) or not s.strip():
                e.add("%s.items[%d]" % (field, i), "문자열이어야 합니다")
    elif t == "cards":
        validate_items(e, need_list(e, b, "items", field), field + ".items", ("title", "body"), ("tag",))
    elif t in ("steps", "details"):
        validate_items(e, need_list(e, b, "items", field), field + ".items", ("title", "body"))
    elif t == "numbers":
        validate_items(e, need_list(e, b, "items", field), field + ".items", ("value", "label"), ("sub",))
    elif t == "compare":
        for side in ("before", "after"):
            o = b.get(side)
            if not isinstance(o, dict):
                e.add("%s.%s" % (field, side), "필수 객체가 없습니다 ({label, value})")
                continue
            for k in ("label", "value"):
                if o.get(k) in (None, ""):
                    e.add("%s.%s.%s" % (field, side, k), "필수 항목이 없습니다")
        if "note" in b and b["note"] is not None and not isinstance(b["note"], str):
            e.add(field + ".note", "문자열이어야 합니다")
    elif t == "flip":
        validate_items(e, need_list(e, b, "items", field), field + ".items", ("front", "back"))
    elif t == "rank":
        items = need_list(e, b, "items", field)
        validate_items(e, items, field + ".items", ("name", "value", "body"))
        for k, it in enumerate(items or []):
            if not isinstance(it, dict):
                continue
            for opt in ("url", "prompt", "prompt_title"):
                if opt in it and not isinstance(it[opt], str):
                    e.add("%s.items[%d].%s" % (field, k, opt), "문자열이어야 합니다")
            if isinstance(it.get("url"), str) and not it["url"].strip().startswith(("http://", "https://")):
                e.add("%s.items[%d].url" % (field, k), "http(s) 주소여야 합니다")
    elif t == "prompts":
        validate_items(e, need_list(e, b, "items", field), field + ".items", ("title", "text"))
    elif t == "sources":
        items = need_list(e, b, "items", field)
        validate_items(e, items, field + ".items", ("title", "url"))
        for i, it in enumerate(items):
            if isinstance(it, dict) and isinstance(it.get("url"), str) \
                    and not re.match(r"^https?://", it["url"].strip()):
                e.add("%s.items[%d].url" % (field, i), "http:// 또는 https:// 로 시작해야 합니다")


VOICE_MAX = {"sign": 26, "cat": 36, "outro": 48}  # 첫 화면 큰 제목 / 고양이 말풍선 / 기사 끝인사


def voice(issue, key, default):
    v = issue["data"].get("voice") or {}
    s = v.get(key)
    return s.strip() if isinstance(s, str) and s.strip() else default


def validate_issue(path, data, kind, folder_name):
    e = Errs(path)
    if not isinstance(data, dict):
        e.add("(최상위)", "객체여야 합니다")
        return e
    want = "daily" if kind == "days" else "weekly"
    if data.get("type") != want:
        e.add("type", "%r 이어야 합니다 (폴더 %s/)" % (want, kind))
    for k in ("date", "covers", "label", "theme", "intro"):
        need_str(e, data, k, "")
    d = data.get("date")
    if isinstance(d, str):
        try:
            dt.date.fromisoformat(d)
        except ValueError:
            e.add("date", "YYYY-MM-DD 형식이어야 합니다: %r" % d)
        else:
            if d != folder_name:
                e.add("date", "폴더 이름(%s)과 같아야 합니다: %r" % (folder_name, d))
    if "updated" in data and data["updated"] is not None and not isinstance(data["updated"], str):
        e.add("updated", "문자열이어야 합니다")
    v = data.get("voice")
    if v is not None:
        if not isinstance(v, dict):
            e.add("voice", "객체여야 합니다 (sign, cat, outro)")
        else:
            for k in v:
                if k not in VOICE_MAX:
                    e.add("voice." + k, "알 수 없는 항목 (쓸 수 있는 것: sign, cat, outro)")
            for k, mx in VOICE_MAX.items():
                if k in v and v[k] is not None:
                    if not is_str(v[k]):
                        e.add("voice." + k, "비어 있지 않은 문자열이어야 합니다")
                    elif len(v[k]) > mx:
                        e.add("voice." + k, "%d자 이하로 줄여야 합니다 (지금 %d자)" % (mx, len(v[k])))
    secs = data.get("sections")
    if not isinstance(secs, list) or not secs:
        e.add("sections", "비어 있지 않은 목록이어야 합니다")
        return e
    seen = set()
    for i, s in enumerate(secs):
        f = "sections[%d]" % i
        if not isinstance(s, dict):
            e.add(f, "객체여야 합니다")
            continue
        for k in ("id", "tag", "title"):
            need_str(e, s, k, f)
        if "subtitle" in s and s["subtitle"] is not None and not isinstance(s["subtitle"], str):
            e.add(f + ".subtitle", "문자열이어야 합니다")
        sid = s.get("id")
        if isinstance(sid, str):
            if not ID_RE.match(sid):
                e.add(f + ".id", "영문자로 시작하고 영문·숫자·_- 만 쓸 수 있습니다: %r" % sid)
            if sid in seen:
                e.add(f + ".id", "중복된 id: %r" % sid)
            seen.add(sid)
        tag = s.get("tag")
        if isinstance(tag, str) and tag not in TAG_COLORS:
            WARNINGS.append("%s :: %s.tag : 알 수 없는 태그 %r (회색 점으로 표시)" % (path, f, tag))
        blocks = s.get("blocks")
        if not isinstance(blocks, list) or not blocks:
            e.add(f + ".blocks", "비어 있지 않은 목록이어야 합니다")
            continue
        for j, b in enumerate(blocks):
            validate_block(e, b, "%s.blocks[%d]" % (f, j))
    return e


def load_issues(root):
    issues, errors = [], []
    for kind in ("days", "weeks"):
        base = root / kind
        if not base.is_dir():
            continue
        for folder in sorted(p for p in base.iterdir() if p.is_dir()):
            jp = folder / "issue.json"
            if not jp.is_file():
                continue
            try:
                data = json.loads(jp.read_text(encoding="utf-8-sig"))  # BOM 있어도 허용
            except json.JSONDecodeError as ex:
                errors.append("%s :: (json 문법) : %d행 %d열 - %s" % (jp, ex.lineno, ex.colno, ex.msg))
                continue
            except UnicodeDecodeError as ex:
                errors.append("%s :: (인코딩) : UTF-8 이 아닙니다 (%s)" % (jp, ex))
                continue
            e = validate_issue(jp, data, kind, folder.name)
            if e.items:
                errors.extend(e.items)
                continue
            issues.append({"kind": kind, "dir": folder, "date": folder.name, "data": data,
                           "type": data["type"]})
    return issues, errors


# ----------------------------------------------------------------------------
# 텍스트 도우미
# ----------------------------------------------------------------------------
def esc(s):
    return html.escape(str(s), quote=True)


def rich(s):
    """이스케이프 후 **굵게** 만 <strong> 으로."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(s))


def first_num(v):
    m = NUM_RE.search(str(v))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", ""))
    except ValueError:
        return None


def tag_html(tag):
    c = TAG_COLORS.get(tag, DEFAULT_TAG_COLOR)
    return '<span class="tag" style="--tc:%s"><i></i>%s</span>' % (c, esc(tag))


def dot_html(tag):
    c = TAG_COLORS.get(tag, DEFAULT_TAG_COLOR)
    return '<i class="tdot" style="--tc:%s" aria-hidden="true"></i>' % c


def fmt_updated(s):
    if not s:
        return ""
    try:
        d = dt.datetime.fromisoformat(s)
        return d.strftime("%Y-%m-%d %H:%M") + " 업데이트"
    except ValueError:
        return esc(s)


# ----------------------------------------------------------------------------
# 블록 렌더링
# ----------------------------------------------------------------------------
class Ctx:
    def __init__(self):
        self.n = 0

    def uid(self, p):
        self.n += 1
        return "%s%d" % (p, self.n)


def block_title(b, default=None):
    t = b.get("title") or default
    return '<h4 class="b-title">%s</h4>' % rich(t) if t else ""


def render_block(b, cx):
    t = b["type"]
    o = []
    if t == "text":
        o.append('<p class="b-text">%s</p>' % rich(b["text"]))
    elif t == "list":
        o.append('<ul class="b-list">%s</ul>' % "".join("<li>%s</li>" % rich(x) for x in b["items"]))
    elif t == "cards":
        o.append('<div class="b-cards">')
        for it in b["items"]:
            tg = tag_html(it["tag"]) if it.get("tag") else ""
            o.append('<div class="card">%s<h4>%s</h4><p>%s</p></div>' % (tg, rich(it["title"]), rich(it["body"])))
        o.append("</div>")
    elif t == "steps":
        sid = cx.uid("st")
        o.append('<div class="b-steps" data-steps>' + block_title(b))
        o.append('<div class="chips" role="tablist" aria-label="%s">' % esc(b.get("title") or "단계"))
        for i, it in enumerate(b["items"]):
            on = i == 0
            o.append('<button type="button" class="chip" role="tab" id="%s-t%d" aria-controls="%s-p%d" '
                     'aria-selected="%s" tabindex="%d"><span class="n">%d</span><span>%s</span></button>'
                     % (sid, i, sid, i, "true" if on else "false", 0 if on else -1, i + 1, rich(it["title"])))
        o.append("</div>")
        for i, it in enumerate(b["items"]):
            o.append('<div class="step-panel" role="tabpanel" id="%s-p%d" aria-labelledby="%s-t%d"%s>'
                     '<h5>%s</h5><p>%s</p></div>'
                     % (sid, i, sid, i, "" if i == 0 else " hidden", rich(it["title"]), rich(it["body"])))
        o.append("</div>")
    elif t == "numbers":
        o.append('<div class="b-numbers">')
        for it in b["items"]:
            sub = '<small>%s</small>' % rich(it["sub"]) if it.get("sub") else ""
            o.append('<div class="num"><b>%s</b><span>%s</span>%s</div>' % (rich(it["value"]), rich(it["label"]), sub))
        o.append("</div>")
    elif t == "compare":
        bf, af = b["before"], b["after"]
        nb, na = first_num(bf["value"]), first_num(af["value"])
        if nb is not None and na is not None and max(nb, na) > 0:
            m = max(nb, na)
            pb, pa = max(6, round(nb / m * 100)), max(6, round(na / m * 100))
        else:
            pb = pa = 100
        o.append('<div class="b-compare">' + block_title(b) + '<div class="cmp">')
        o.append('<div class="side before"><div class="barbox"><div class="bar" style="--p:%d"></div></div>'
                 '<div class="cl"><b>%s</b><span>%s</span></div></div>' % (pb, rich(bf["value"]), rich(bf["label"])))
        o.append('<div class="side after"><div class="barbox"><div class="bar" style="--p:%d"></div></div>'
                 '<div class="cl"><b>%s</b><span>%s</span></div></div>' % (pa, rich(af["value"]), rich(af["label"])))
        o.append("</div>")
        if b.get("note"):
            o.append('<p class="cmp-note">%s</p>' % rich(b["note"]))
        o.append("</div>")
    elif t == "flip":
        o.append('<div class="b-flip">' + block_title(b))
        o.append('<p class="hint">눌러서 뒤집어 보기</p><div class="flip-grid">')
        for it in b["items"]:
            o.append('<button type="button" class="flip" aria-pressed="false"><span class="flip-in">'
                     '<span class="face front">%s</span><span class="face back" aria-hidden="true">%s</span>'
                     '</span></button>' % (rich(it["front"]), rich(it["back"])))
        o.append("</div></div>")
    elif t == "details":
        o.append('<div class="b-details">' + block_title(b))
        for it in b["items"]:
            o.append('<details class="dt"><summary>%s</summary><div class="dt-body"><p>%s</p></div></details>'
                     % (rich(it["title"]), rich(it["body"])))
        o.append("</div>")
    elif t == "rank":
        nums = [first_num(it["value"]) for it in b["items"]]
        ok = all(n is not None for n in nums) and max(nums) > 0
        cnt = len(b["items"])
        o.append('<div class="b-rank">' + block_title(b))
        for i, it in enumerate(b["items"]):
            p = max(5, round(nums[i] / max(nums) * 100)) if ok else max(8, round(100 - i * (80 / max(cnt, 1))))
            extra = ""
            if it.get("prompt"):  # 선택: 복사용 설치 프롬프트
                extra += ('<div class="prompt"><div class="ph"><h5>%s</h5>'
                          '<button type="button" class="copy">복사</button></div>'
                          '<pre><code>%s</code></pre></div>'
                          % (rich(it.get("prompt_title") or "설치 프롬프트"), esc(it["prompt"])))
            if it.get("url"):  # 선택: 저장소 링크
                extra += ('<p class="rk-link"><a href="%s" target="_blank" rel="noopener noreferrer">GitHub에서 보기 ↗</a></p>'
                          % esc(it["url"].strip()))
            o.append('<details class="rk"><summary><span class="no">%d</span><span class="nm">%s</span>'
                     '<span class="bw"><span class="bar" style="--p:%d"></span></span>'
                     '<span class="val">%s</span></summary><div class="dt-body"><p>%s</p>%s</div></details>'
                     % (i + 1, rich(it["name"]).replace("/", "/<wbr>"), p, rich(it["value"]), rich(it["body"]), extra))
        o.append("</div>")
    elif t == "limits":
        o.append('<div class="b-limits"><h4 class="b-title">%s</h4><ul>%s</ul></div>' % (
            rich(b.get("title") or "아직 못 하는 것"), "".join("<li>%s</li>" % rich(x) for x in b["items"])))
    elif t == "note":
        o.append('<div class="b-note" role="note"><span class="ni" aria-hidden="true">!</span><p>%s</p></div>'
                 % rich(b["text"]))
    elif t == "prompts":
        o.append('<div class="b-prompts">' + block_title(b))
        for it in b["items"]:
            o.append('<div class="prompt"><div class="ph"><h5>%s</h5>'
                     '<button type="button" class="copy">복사</button></div>'
                     '<pre><code>%s</code></pre></div>' % (rich(it["title"]), esc(it["text"])))
        o.append("</div>")
    elif t == "sources":
        o.append('<div class="b-sources"><h4>출처</h4><ul>%s</ul></div>' % "".join(
            '<li><a href="%s" target="_blank" rel="noopener noreferrer">%s</a></li>'
            % (esc(it["url"].strip()), rich(it["title"])) for it in b["items"]))
    return "".join(o)


def render_blocks(sec, cx):
    return "\n".join(render_block(b, cx) for b in sec["blocks"])


# ----------------------------------------------------------------------------
# CSS / JS
# ----------------------------------------------------------------------------
CSS_BASE = r"""
:root{--bg:#09090C;--surface:#131318;--surface2:#1B1B22;--text:#F3F3F6;--muted:#9C9CA8;--line:rgba(255,255,255,.09);
--accent:#C6FF3D;--accent-soft:rgba(198,255,61,.10);--on-accent:#0A0B05;--violet:#8B7CFF;--violet-soft:rgba(139,124,255,.14);
--gray:#1E1E26;--warn-bg:rgba(255,210,61,.08);--warn-line:#FFD23D;--warn-text:#FFE89A;--r:18px;
--glow:0 0 0 1px rgba(198,255,61,.55),0 10px 40px -10px rgba(198,255,61,.35);
--font:"Pretendard Variable",Pretendard,system-ui,-apple-system,"Malgun Gothic",sans-serif;
--disp:"Space Grotesk","Pretendard Variable",Pretendard,system-ui,sans-serif;--mono:"JetBrains Mono","Pretendard Variable",ui-monospace,monospace;color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--font);font-size:1rem;line-height:1.65;word-break:keep-all;overflow-wrap:anywhere}
h1,h2,h3,h4,h5,p,ul,ol,pre{margin:0}
ul,ol{padding:0}
a{color:var(--accent)}
button{font:inherit;color:inherit;cursor:pointer}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
strong{font-weight:700}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.tag{display:inline-flex;align-items:center;gap:6px;font-size:.8125rem;font-weight:600;color:var(--muted);background:var(--gray);border-radius:999px;padding:2px 10px 2px 8px}
.tag i,.tdot{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--tc);flex:none}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:44px;padding:0 18px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--text);text-decoration:none;font-weight:600}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.btn.primary:hover{color:var(--on-accent);filter:brightness(1.08)}
/* blocks */
.blocks{display:flex;flex-direction:column;gap:22px}
.b-title{font-size:1.0625rem;margin-bottom:10px}
.b-text{font-size:1.0625rem}
.b-list{list-style:none;display:flex;flex-direction:column;gap:6px}
.b-list li{position:relative;padding-left:20px}
.b-list li::before{content:"";position:absolute;left:4px;top:.72em;width:6px;height:6px;border-radius:50%;background:var(--accent)}
.b-cards{display:grid;gap:12px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:16px;display:flex;flex-direction:column;gap:6px;align-items:flex-start}
.card h4{font-size:1.0625rem}
.card p{color:var(--muted)}
.chips{display:flex;gap:8px}
.chip{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px 0 10px;border-radius:999px;border:1px solid var(--line);background:var(--surface);font-weight:600;white-space:nowrap;flex:none}
.chip .n{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--gray);font-size:.8125rem}
.chip[aria-selected=true]{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.chip[aria-selected=true] .n{background:rgba(255,255,255,.25);color:inherit}
.step-panel{margin-top:12px;background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:var(--r);padding:16px 18px}
.step-panel h5{font-size:1.0625rem;margin-bottom:4px}
.b-numbers{display:grid;gap:12px}
.num{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:16px;display:flex;flex-direction:column}
.num b{font-size:2.25rem;line-height:1.15;color:var(--accent);letter-spacing:-.02em}
.num span{font-weight:600}
.num small{color:var(--muted);font-size:.875rem}
.cmp{display:grid;gap:14px}
.cmp .side{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:14px 16px}
.cmp .bar{background:var(--muted);border-radius:6px}
.cmp .after .bar{background:var(--accent)}
.cl{display:flex;flex-direction:column}
.cl b{font-size:1.5rem;line-height:1.2}
.cl span{color:var(--muted);font-size:.9375rem}
.cmp-note{color:var(--muted);margin-top:8px;font-size:.9375rem}
.hint{color:var(--muted);font-size:.875rem;margin:-4px 0 8px}
.flip-grid{display:grid;gap:12px}
.flip{padding:0;border:0;background:none;text-align:left;perspective:900px;min-height:120px;display:block;border-radius:var(--r)}
.flip-in{display:grid;position:relative;height:100%;min-height:120px;transform-style:preserve-3d;transition:transform .5s}
.flip.is-flipped .flip-in{transform:rotateY(180deg)}
.face{grid-area:1/1;display:flex;align-items:center;padding:16px 18px;border-radius:var(--r);border:1px solid var(--line);backface-visibility:hidden;-webkit-backface-visibility:hidden;font-size:1.0625rem}
.front{background:var(--surface)}
.back{background:var(--accent-soft);border-color:var(--accent);transform:rotateY(180deg)}
@media (prefers-reduced-motion:reduce){
 .flip-in{transition:none}
 .flip.is-flipped .flip-in{transform:none}
 .back{transform:none;display:none}
 .flip.is-flipped .back{display:flex}
 .flip.is-flipped .front{display:none}
}
details.dt,details.rk{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);margin-bottom:8px;overflow:hidden}
summary{list-style:none;cursor:pointer;min-height:44px;padding:8px 44px 8px 16px;font-weight:600;position:relative;display:flex;align-items:center}
summary::-webkit-details-marker{display:none}
summary::after{content:"";position:absolute;right:18px;top:50%;width:8px;height:8px;border-right:2px solid var(--muted);border-bottom:2px solid var(--muted);transform:translateY(-70%) rotate(45deg);transition:transform .2s}
details[open]>summary::after{transform:translateY(-30%) rotate(-135deg)}
@media (prefers-reduced-motion:reduce){summary::after{transition:none}}
.dt-body{padding:0 16px 14px;color:var(--muted)}
details.rk summary{display:grid;grid-template-columns:2rem 1fr minmax(60px,34%) auto;gap:4px 12px;align-items:center}
.rk .no{color:var(--accent);font-weight:700}
.rk .bw{height:10px;background:var(--gray);border-radius:5px;overflow:hidden}
.rk .bar{display:block;height:100%;width:calc(var(--p)*1%);background:var(--accent);border-radius:5px}
.rk .val{font-variant-numeric:tabular-nums;color:var(--muted);font-weight:600;min-width:3em;text-align:right}
.b-limits{background:var(--gray);border-radius:var(--r);padding:16px 18px}
.b-limits ul{list-style:none;display:flex;flex-direction:column;gap:6px}
.b-limits li{position:relative;padding-left:22px}
.b-limits li::before{content:"–";position:absolute;left:4px;color:var(--muted)}
.b-note{display:flex;gap:12px;align-items:flex-start;background:var(--warn-bg);border:1px solid var(--warn-line);border-left-width:5px;border-radius:var(--r);padding:14px 16px;color:var(--warn-text)}
.ni{flex:none;display:inline-grid;place-items:center;width:22px;height:22px;border-radius:50%;background:var(--warn-line);color:#fff;font-weight:800;font-size:.8125rem;margin-top:2px}
.prompt{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);margin-bottom:10px;overflow:hidden}
.ph{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 8px 8px 16px;border-bottom:1px solid var(--line)}
.ph h5{font-size:1rem}
.copy{min-height:36px;padding:0 16px;border-radius:999px;border:1px solid var(--accent);background:var(--accent-soft);color:var(--accent);font-weight:700}
.copy:hover{background:var(--accent);color:var(--on-accent)}
.rk .prompt{margin-top:12px}.rk-link{margin-top:10px;font-size:14px}.rk-link a{color:var(--accent)}
.prompt pre{padding:14px 16px;white-space:pre-wrap;font-family:var(--font);font-size:.9375rem;background:var(--bg);margin:0}
.prompt code{font-family:inherit}
.b-sources{font-size:.875rem;color:var(--muted)}
.b-sources h4{font-size:.8125rem;text-transform:none;margin-bottom:4px}
.b-sources ul{list-style:none;display:flex;flex-direction:column;gap:2px}
.b-sources li::before{content:"↗ ";color:var(--muted)}
.sec-head{margin-bottom:22px}
.sec-head .row{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.sec-head .no{color:var(--accent);font-weight:800;font-variant-numeric:tabular-nums}
.sec-head h2{font-size:1.75rem;line-height:1.3;letter-spacing:-.01em}
.sec-head p{color:var(--muted);margin-top:6px;font-size:1.0625rem}
.toast{position:fixed;left:50%;bottom:28px;transform:translate(-50%,20px);background:var(--text);color:var(--bg);padding:12px 20px;border-radius:999px;font-weight:600;opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;z-index:100;max-width:90vw;text-align:center}
.toast.show{opacity:1;transform:translate(-50%,0)}
@media (prefers-reduced-motion:reduce){.toast{transition:none}}
.endnav{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.endnav .grow{flex:1 1 220px}
.endlist{margin-top:18px;color:var(--muted);font-size:.9375rem}
.endlist ul{list-style:none;display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:6px}
.endlist a{display:inline-block;min-height:32px;line-height:32px}
.upd{color:var(--muted);font-size:.8125rem;margin-top:16px}
"""

CSS_PC = r"""
html,body{height:100%}
body.pc{display:flex;flex-direction:column;height:100dvh;overflow:hidden}
.top{flex:none;height:52px;display:flex;align-items:center;gap:16px;padding:0 20px;border-bottom:1px solid var(--line);background:var(--surface)}
.top .brand{font-weight:800;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.top a{text-decoration:none;font-weight:600;font-size:.9375rem;padding:6px 12px;border-radius:999px;border:1px solid var(--line);white-space:nowrap}
.top a:hover{border-color:var(--accent)}
.deck{flex:1;min-height:0;position:relative;overflow-y:auto;overscroll-behavior:contain;scroll-snap-type:y proximity}
.deck:focus{outline:none}
.slide{min-height:100%;display:flex;flex-direction:column;scroll-snap-align:start}
.slide+.slide{border-top:1px solid var(--line)}
.slide-in{flex:1 0 auto;width:100%;max-width:1200px;margin:0 auto;padding:36px 96px 48px}
.next-cue{align-self:center;margin:0 0 30px;display:inline-flex;align-items:center;gap:10px;max-width:min(560px,90%);padding:9px 18px;border-radius:999px;border:1px solid var(--line);background:rgba(255,255,255,.04);color:var(--muted);font:inherit;font-size:.875rem;cursor:pointer}
.next-cue b{color:var(--text);font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.next-cue .nx{font-family:var(--mono);letter-spacing:.12em;font-size:.75rem;color:var(--accent);white-space:nowrap}
.next-cue i{font-style:normal;color:var(--accent)}
.next-cue:hover{border-color:var(--accent);color:var(--text)}
.next-cue .mouse{flex:none;width:16px;height:24px;border:1.5px solid var(--muted);border-radius:9px;position:relative}
.next-cue .mouse::after{content:"";position:absolute;left:50%;top:5px;width:2px;height:5px;border-radius:2px;background:var(--accent);translate:-50% 0}
@media (prefers-reduced-motion:no-preference){html:not(.still) .next-cue i{display:inline-block;animation:cue-bob 1.6s ease-in-out infinite}html:not(.still) .next-cue .mouse::after{animation:cue-wheel 1.6s ease-in infinite}}
@keyframes cue-bob{50%{translate:0 4px}}
@keyframes cue-wheel{0%{opacity:0;translate:-50% 0}30%{opacity:1}100%{opacity:0;translate:-50% 8px}}
.cover{min-height:100%;display:flex;flex-direction:column;justify-content:center;gap:18px}
.cover .kicker{color:var(--accent);font-weight:700}
.cover h1{font-size:3.25rem;line-height:1.2;letter-spacing:-.02em;max-width:18ch}
.cover .meta{color:var(--muted);font-size:1.125rem}
.cover .intro{font-size:1.25rem;max-width:44em}
.cover .actions{margin-top:10px;display:flex;gap:10px;flex-wrap:wrap}
.slide-title{font-size:2rem;margin-bottom:22px}
.toc-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.toc-card{text-align:left;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:20px;display:flex;flex-direction:column;gap:8px;min-height:150px}
.toc-card:hover{border-color:var(--accent);background:var(--accent-soft)}
.toc-card .tag{align-self:flex-start}
.toc-card .no{color:var(--accent);font-weight:800;font-size:1.25rem}
.toc-card b{font-size:1.1875rem;line-height:1.4}
.toc-card span.sub{color:var(--muted);font-size:.9375rem}
.endwrap{min-height:100%;display:flex;flex-direction:column;justify-content:center}
.endwrap h2{font-size:2.25rem;margin-bottom:10px}
.endwrap p{color:var(--muted);font-size:1.125rem}
.b-cards{grid-template-columns:repeat(auto-fill,minmax(230px,1fr))}
.chips{flex-wrap:wrap}
.b-numbers{grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
.num b{font-size:2.75rem}
.cmp{grid-template-columns:1fr 1fr}
.cmp .barbox{height:150px;display:flex;align-items:flex-end;margin-bottom:10px;background:var(--gray);border-radius:8px;padding:0 24%}
.cmp .bar{width:100%;height:calc(var(--p)*1%)}
.flip-grid{grid-template-columns:repeat(auto-fill,minmax(260px,1fr))}
.foot{flex:none;height:60px;display:flex;align-items:center;justify-content:center;gap:16px;border-top:1px solid var(--line);background:var(--surface)}
.dots{display:flex;gap:2px;align-items:center}
.dot{width:24px;height:24px;border:0;background:none;display:grid;place-items:center;padding:0}
.dot::before{content:"";width:10px;height:10px;border-radius:50%;background:var(--line);transition:background .2s,transform .2s}
.dot:hover::before{background:var(--muted)}
.dot[aria-current=true]::before{background:var(--accent);transform:scale(1.3)}
#counter{color:var(--muted);font-variant-numeric:tabular-nums;font-size:.875rem;min-width:4.5em;text-align:center}
@media (max-width:1000px){.slide-in{padding:28px 24px 40px}.cover h1{font-size:2.4rem}.cmp{grid-template-columns:1fr}}
"""

CSS_PHONE = r"""
body.phone{font-size:1rem}
.wrap{max-width:680px;margin:0 auto;padding:0 16px}
.bar{position:sticky;top:0;z-index:20;background:var(--surface);border-bottom:1px solid var(--line)}
.bar-in{max-width:680px;margin:0 auto;padding:0 8px;height:52px;display:flex;align-items:center;gap:4px}
.bar-back{width:44px;height:44px;display:grid;place-items:center;text-decoration:none;font-size:1.5rem;color:var(--text);border-radius:50%}
.bar-title{flex:1;font-weight:800;font-size:1rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bar-toc{min-height:44px;min-width:60px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--bg);font-weight:700}
.cover{padding:28px 0 8px}
.cover .links{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:22px}
.cover .kicker{color:var(--accent);font-weight:700}
.cover h1{font-size:1.875rem;line-height:1.3;letter-spacing:-.02em;margin:6px 0 10px}
.cover .meta{color:var(--muted)}
.cover .intro{margin-top:14px;font-size:1.0625rem}
.toc{margin:26px 0 8px}
.toc h2{font-size:1.125rem;margin-bottom:10px}
.toc ol{list-style:none;display:flex;flex-direction:column;gap:8px}
.toc a{display:flex;align-items:center;gap:12px;min-height:56px;padding:10px 14px;border-radius:var(--r);background:var(--surface);border:1px solid var(--line);text-decoration:none;color:var(--text);font-weight:600}
.toc .no{flex:none;width:32px;height:32px;border-radius:50%;background:var(--accent-soft);color:var(--accent);display:grid;place-items:center;font-weight:800;font-size:.875rem}
.toc a span.t{flex:1;line-height:1.4}
section.sec{padding:40px 0 8px;scroll-margin-top:60px;border-top:1px solid var(--line);margin-top:32px}
.sec-head .no{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--accent);color:var(--on-accent);font-size:.9375rem}
.sec-head h2{font-size:1.5rem}
.b-cards{grid-template-columns:1fr}
.chips{overflow-x:auto;scroll-snap-type:x proximity;margin:0 -16px;padding:2px 16px 8px;scrollbar-width:thin;-webkit-overflow-scrolling:touch}
.chip{scroll-snap-align:start}
.b-numbers{grid-template-columns:1fr 1fr}
.num b{font-size:2rem}
.cmp{grid-template-columns:1fr}
.cmp .barbox{height:16px;background:var(--gray);border-radius:8px;overflow:hidden;margin-bottom:8px}
.cmp .bar{height:100%;width:calc(var(--p)*1%)}
.flip-grid{grid-template-columns:1fr}
@media (min-width:480px){.flip-grid{grid-template-columns:1fr 1fr}}
.flip{min-height:130px}
.copy{min-height:44px;min-width:76px}
.ph{padding:6px 6px 6px 16px}
summary{min-height:48px}
details.rk summary{grid-template-columns:1.6rem 1fr auto;grid-template-areas:"no nm val" "bar bar bar";padding-right:40px}
.rk .no{grid-area:no}.rk .nm{grid-area:nm}.rk .val{grid-area:val}.rk .bw{grid-area:bar}
.end{padding:40px 0 64px;margin-top:32px;border-top:1px solid var(--line)}
.end h2{font-size:1.5rem;margin-bottom:6px}
.end p{color:var(--muted)}
.endnav .btn{flex:1 1 140px}
dialog#sheet{margin:auto auto 0;width:100%;max-width:680px;border:0;border-radius:18px 18px 0 0;padding:0;background:var(--surface);color:var(--text);max-height:80dvh}
dialog#sheet::backdrop{background:rgba(0,0,0,.45)}
.sheet-in{padding:8px 16px 24px}
.sheet-head{display:flex;align-items:center;justify-content:space-between;min-height:52px}
.sheet-head h2{font-size:1.125rem}
.sheet-close{min-width:44px;min-height:44px;border:0;background:none;font-size:1.5rem}
.sheet-in ol{list-style:none;display:flex;flex-direction:column;gap:6px}
.sheet-in a{display:flex;align-items:center;gap:12px;min-height:52px;padding:8px 10px;border-radius:var(--r);text-decoration:none;color:var(--text);font-weight:600}
.sheet-in a:hover{background:var(--accent-soft)}
.sheet-in .no{color:var(--accent);font-weight:800;min-width:1.6em}
html{scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
.toast{bottom:20px}
"""

CSS_INDEX = r"""
.wrap{max-width:1100px;margin:0 auto;padding:0 20px}
.hero{padding:44px 0 24px}
.hero h1{font-size:2.5rem;letter-spacing:-.02em;line-height:1.2}
.hero p{color:var(--muted);font-size:1.125rem;margin-top:6px}
.cols{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:32px;align-items:start;padding-bottom:20px}
@media (max-width:899px){.cols{grid-template-columns:minmax(0,1fr);gap:8px}}
h2.sh{font-size:1.125rem;margin:26px 0 12px;display:flex;align-items:center;gap:8px}
.cardx{position:relative;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:20px}
.cardx:hover{border-color:var(--accent)}
.cardx .stretch{color:inherit;text-decoration:none;font-weight:800}
.cardx .stretch::after{content:"";position:absolute;inset:0;border-radius:var(--r)}
.cardx .stretch:focus-visible{outline:none}
.cardx:has(.stretch:focus-visible){outline:3px solid var(--accent);outline-offset:2px}
.today .lab{color:var(--accent);font-weight:700;font-size:.9375rem}
.today .stretch{font-size:1.5rem;line-height:1.35;display:block;margin:4px 0 12px;letter-spacing:-.01em}
.mini{list-style:none;display:flex;flex-direction:column;gap:4px;color:var(--text)}
.mini li{display:flex;gap:8px;align-items:baseline}
.mini .tdot{transform:translateY(-1px)}
.small-links{position:relative;z-index:2;display:flex;gap:8px;margin-top:14px}
.small-links a{display:inline-flex;align-items:center;min-height:36px;padding:0 14px;border-radius:999px;border:1px solid var(--line);text-decoration:none;font-size:.875rem;font-weight:600;background:var(--surface)}
.small-links a:hover{border-color:var(--accent);background:var(--accent-soft)}
@media (pointer:coarse){.small-links a{min-height:44px}}
.rows{list-style:none;display:flex;flex-direction:column;gap:8px}
.rowx{position:relative;display:flex;align-items:center;gap:12px;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:8px 8px 8px 16px;min-height:56px}
.rowx:hover{border-color:var(--accent)}
.rowx:has(.stretch:focus-visible){outline:3px solid var(--accent);outline-offset:2px}
.rowx .stretch{flex:1;min-width:0;color:inherit;text-decoration:none;display:flex;flex-direction:column;line-height:1.4}
.rowx .stretch:focus-visible{outline:none}
.rowx .stretch::after{content:"";position:absolute;inset:0;border-radius:var(--r)}
.rowx .d{font-weight:700;font-size:.9375rem}
.rowx .th{color:var(--muted);font-size:.9375rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rowx .small-links{margin:0;flex:none}
@media (max-width:520px){.rowx{flex-wrap:wrap}.rowx .small-links{width:100%}}
.more{margin-top:10px;width:100%}
.wk{margin-bottom:14px}
.wk .top{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.badge{background:var(--accent);color:var(--on-accent);border-radius:999px;font-size:.75rem;font-weight:800;padding:1px 9px}
.wk .stretch{font-size:1.25rem;display:block;margin:2px 0 4px;line-height:1.35}
.wk .cov{color:var(--muted);font-size:.9375rem;margin-bottom:10px}
.empty{color:var(--muted);padding:18px;border:1px dashed var(--line);border-radius:var(--r)}
.gh{margin-top:26px;margin-bottom:6px}
.gh .lab{color:var(--accent);font-weight:700;font-size:.9375rem;margin-bottom:8px}
.ghmini li{justify-content:space-between}.ghmini b{overflow-wrap:anywhere}.ghmini span{color:var(--muted);font-variant-numeric:tabular-nums;white-space:nowrap}
.ghgo{display:block;margin-top:12px;font-size:.9375rem}
.foot-note{text-align:center;color:var(--muted);padding:28px 0 48px}
"""

CSS_NEON = r"""
/* ===== neon dark layer (마지막에 붙어 위 규칙을 덮어씀) ===== */
html{background:var(--bg)}
body{background:
 radial-gradient(900px 600px at 0% -10%,rgba(139,124,255,.16),transparent 60%),
 radial-gradient(800px 600px at 110% 110%,rgba(198,255,61,.08),transparent 60%),var(--bg);background-attachment:fixed;
 font-feature-settings:"ss01","tnum" 0;-webkit-font-smoothing:antialiased}
::selection{background:var(--accent);color:var(--on-accent)}
*{scrollbar-color:#2A2A33 transparent}
a{color:var(--accent);text-underline-offset:3px}
h1,h2,h3{letter-spacing:-.03em}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
/* surfaces */
.card,.num,.cmp .side,.toc-card,details.dt,details.rk,.prompt,.cardx,.rowx,.gh-side,.step-panel,.toc a,.face.front{
 background:linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.012)),var(--surface);border-color:var(--line)}
.card,.num,.toc-card,.cardx,.rowx,details.rk,details.dt,.toc a,.prompt{transition:border-color .2s,box-shadow .2s,transform .2s}
.cardx:hover,.rowx:hover,.toc-card:hover,.toc a:hover,details.rk:hover,details.dt:hover{border-color:transparent;box-shadow:var(--glow);background:linear-gradient(180deg,rgba(198,255,61,.06),rgba(255,255,255,.012)),var(--surface)}
@media (prefers-reduced-motion:no-preference){.cardx:hover,.toc-card:hover{transform:translateY(-2px)}}
/* buttons & chips */
.btn{background:rgba(255,255,255,.04);border-color:var(--line);font-weight:700}
.btn:hover{border-color:var(--accent);color:var(--accent);box-shadow:0 0 24px -6px rgba(198,255,61,.5)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--on-accent);box-shadow:0 0 30px -8px rgba(198,255,61,.7)}
.btn.primary:hover{color:var(--on-accent);filter:brightness(1.05);box-shadow:0 0 40px -6px rgba(198,255,61,.85)}
.chip{background:rgba(255,255,255,.04)}
.chip .n{background:rgba(255,255,255,.08);font-family:var(--disp)}
.chip[aria-selected=true]{box-shadow:0 0 26px -8px rgba(198,255,61,.8)}
.chip[aria-selected=true] .n{background:rgba(0,0,0,.18)}
.copy{border-color:rgba(198,255,61,.5);background:var(--accent-soft);color:var(--accent)}
.copy:hover{background:var(--accent);color:var(--on-accent);box-shadow:0 0 24px -6px rgba(198,255,61,.8)}
/* tags: glowing dot */
.tag{background:rgba(255,255,255,.06);color:#D6D6DE;border:1px solid var(--line);letter-spacing:.01em}
.tag i,.tdot{box-shadow:0 0 10px var(--tc),0 0 2px var(--tc)}
/* type */
.kicker,.today .lab,.gh .lab{font-family:var(--disp);text-transform:uppercase;letter-spacing:.08em;font-size:.8125rem!important;color:var(--accent)}
.num b,.cl b,.rk .val,.sec-head .no,.toc-card .no,.toc .no,.sheet-in .no,.rk .no,#counter{font-family:var(--disp)}
.num b{color:var(--accent);text-shadow:0 0 24px rgba(198,255,61,.45);font-weight:700}
.sec-head h2,.cover h1,.slide-title,.endwrap h2,.ghead h1,.hero h1{font-weight:800;letter-spacing:-.035em}
.sec-head .no{color:var(--accent)}
.step-panel{border-left:3px solid var(--accent)}
.b-list li::before{box-shadow:0 0 8px var(--accent)}
/* flip / compare / rank */
.back{background:linear-gradient(135deg,var(--violet-soft),rgba(198,255,61,.07)),var(--surface);border-color:var(--violet)}
.cmp .bar{background:#3A3A46}
.cmp .after .bar,.rk .bar{background:linear-gradient(90deg,var(--violet),var(--accent));box-shadow:0 0 14px rgba(198,255,61,.35)}
.rk .bw,.cmp .barbox{background:rgba(255,255,255,.06)}
.b-limits{background:rgba(255,255,255,.035);border:1px solid var(--line)}
.ni{color:#141005}
.prompt pre{background:rgba(0,0,0,.35);font-family:var(--font)}
.ph{border-bottom-color:var(--line)}
.toast{background:var(--accent);color:var(--on-accent);box-shadow:0 0 40px -6px rgba(198,255,61,.7)}
.badge{box-shadow:0 0 18px -4px rgba(198,255,61,.8);font-family:var(--disp);letter-spacing:.04em}
/* PC deck */
body.pc .top,body.pc .foot{background:rgba(9,9,12,.72);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-color:var(--line)}
body.pc .top .brand{font-family:var(--disp);letter-spacing:.02em}
body.pc .top a{background:rgba(255,255,255,.04);color:var(--text)}
body.pc .top a:hover{border-color:var(--accent);color:var(--accent)}
body.pc .cover h1{font-size:4rem;line-height:1.12;max-width:16ch;background:linear-gradient(180deg,#fff 30%,#C9C9D6);-webkit-background-clip:text;background-clip:text;color:transparent}
body.pc .cover .intro{color:#C9C9D3}
.toc-card .no{font-size:1.5rem}
.dot::before{background:#2E2E38}
.dot[aria-current=true]::before{background:var(--accent);box-shadow:0 0 12px var(--accent)}
/* phone */
body.phone div.bar{background:rgba(9,9,12,.75);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-color:var(--line)}
body.phone .bar-title{font-family:var(--disp);letter-spacing:.02em}
body.phone .bar-toc{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
body.phone .cover h1{font-size:2.125rem;line-height:1.22}
body.phone .sec-head .no{background:var(--accent);color:var(--on-accent);box-shadow:0 0 18px -2px rgba(198,255,61,.6)}
body.phone .toc .no{background:var(--accent-soft);color:var(--accent)}
section.sec,.end{border-top-color:var(--line)}
dialog#sheet{background:#121217;border-top:1px solid var(--line)}
dialog#sheet::backdrop{background:rgba(0,0,0,.6);backdrop-filter:blur(4px)}
.sheet-in a:hover{background:var(--accent-soft)}
/* index */
.hero{padding:48px 0 28px}
.logo{display:inline-flex;align-items:center;gap:8px;font-family:var(--disp);font-weight:700;font-size:1rem;letter-spacing:.06em;padding:6px 14px 6px 10px;border:1px solid var(--line);border-radius:999px;background:rgba(255,255,255,.04);margin-bottom:18px}
.logo b{color:var(--accent);font-weight:700}
.lg-dot{width:8px;height:8px;border-radius:50%;background:var(--accent);box-shadow:0 0 12px var(--accent)}
@media (prefers-reduced-motion:no-preference){.lg-dot{animation:pulse 2.4s ease-in-out infinite}}
@keyframes pulse{50%{opacity:.35}}
.hero h1{font-size:3.25rem;line-height:1.12}
.hero h1 em{font-style:normal;color:var(--accent);text-shadow:0 0 30px rgba(198,255,61,.35)}
.hero p{margin-top:12px}
@media (max-width:640px){.hero{padding:28px 0 12px}.hero h1{font-size:2.25rem}}
h2.sh{font-family:var(--disp);text-transform:uppercase;letter-spacing:.1em;font-size:.8125rem;color:var(--muted)}
.today{border-color:rgba(198,255,61,.35);box-shadow:0 0 0 1px rgba(198,255,61,.12),0 20px 60px -30px rgba(198,255,61,.4)}
.today .stretch{font-size:1.625rem}
.small-links a{background:rgba(255,255,255,.04);color:var(--text)}
.small-links a:hover{border-color:var(--accent);color:var(--accent);background:var(--accent-soft)}
.rowx .d{font-family:var(--disp);letter-spacing:.01em}
.empty{border-color:var(--line)}
/* GitHub page */
.gtabs{border-color:var(--line)}
body.phone .gtabs{background:rgba(19,19,24,.85);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
.gtab[aria-selected=true]{color:var(--accent)}
body.phone .gtab[aria-selected=true]{background:var(--accent);color:var(--on-accent);box-shadow:0 0 22px -6px rgba(198,255,61,.8)}
.gtop .gback,.gtop .sw a{background:rgba(255,255,255,.04);color:var(--text)}
.gtop .gback:hover,.gtop .sw a:hover{border-color:var(--accent);color:var(--accent)}
.gh-side li b{color:var(--accent)}
.gh-month h3{font-family:var(--disp);letter-spacing:.01em}
"""

STILL_JS = "try{if(localStorage.getItem('swai.still')==='1')document.documentElement.classList.add('still');}catch(e){}" + \
    "try{var H=document.documentElement;if('IntersectionObserver' in window&&!matchMedia('(prefers-reduced-motion: reduce)').matches){H.classList.add('bld-on');" \
    "addEventListener('load',function(){setTimeout(function(){if(!H.hasAttribute('data-bld'))H.classList.remove('bld-on');},1500);});}}catch(e){}"

DBG_JS = r"""
if(/[?&]dbg/.test(location.search)){(function(){
var H=document.documentElement,errs=[],mx=0,head0=H.className||'(없음)';
addEventListener('error',function(e){errs.push((e.message||'error')+(e.lineno?' @'+e.lineno:''));});
addEventListener('unhandledrejection',function(e){var r=e.reason;errs.push('promise: '+(r&&r.message||r));});
addEventListener('DOMContentLoaded',function(){
  var b=document.createElement('pre');
  b.style.cssText='position:fixed;left:8px;right:8px;bottom:8px;z-index:2147483647;margin:0;padding:10px 12px;background:rgba(0,0,0,.9);color:#C6FF3D;font:12px/1.55 ui-monospace,monospace;white-space:pre-wrap;word-break:break-all;border:1px solid #C6FF3D;border-radius:12px;pointer-events:none';
  document.body.appendChild(b);
  function f(){var n=document.querySelectorAll('.mc').length;if(n>mx)mx=n;var st;try{st=localStorage.getItem('swai.still');}catch(e){st='읽기 실패';}
    b.textContent=['[스와이 점검]','기기: '+navigator.userAgent.replace(/^Mozilla\/5\.0 /,''),
      '처음 class: '+head0,'지금 class: '+(H.className||'(없음)'),'움직임 끄기 저장값: '+st,
      '동작 줄이기: '+matchMedia('(prefers-reduced-motion: reduce)').matches,'IO 지원: '+('IntersectionObserver' in window),
      '스크롤 연동 CSS: '+(!!(window.CSS&&CSS.supports&&CSS.supports('animation-timeline: view()')))+(H.classList.contains('lb-jsfx')?' (스크립트로 대신 움직이는 중)':''),
      '커서 스크립트 실행: '+(H.getAttribute('data-bld')?'예':'아니오'),'커서 지금/최대: '+n+'/'+mx,
      '완성된 칸: '+document.querySelectorAll('.bld-done').length,'오류: '+(errs.length?errs.join(' | '):'없음')].join('\n');}
  f();setInterval(f,400);
});
})();}
"""

BUILD_JS = r"""
(function(){
var H=document.documentElement;
if(!H.classList.contains('bld-on'))return;
var CARD='.blocks .card,.blocks .num,.blocks .flip,.blocks .prompt,.blocks details,.blocks .b-note,.blocks .b-limits,.blocks .cmp .side,.blocks .step-panel,.toc-card,details.rk,details.dt,.gh-side',TEXT='.cover h1,.blocks .b-text,.blocks .b-title,.blocks .b-list,.sec-head h2,.sec-head p,.blk h2.sh',ALL=CARD+','+TEXT;
var P=[{n:'Claude',c:'#C6FF3D',f:'#0A0B05'},{n:'편집장',c:'#8B7CFF',f:'#fff'},{n:'스와이봇',c:'#4CB6FF',f:'#04121D'},{n:'디자이너',c:'#FF5C8A',f:'#fff'},{n:'리서처',c:'#3DFFB4',f:'#04140D'},{n:'인턴',c:'#FFD23D',f:'#1A1400'}];
var CARD_L=['카드 배치 중…','레이아웃 잡는 중…','블록 끌어오는 중…'],DONE_L=['완성 ✓','굿굿 ✓','배치 완료 ✓'];
var layer=document.createElement('div');layer.className='mc-layer';layer.setAttribute('aria-hidden','true');document.body.appendChild(layer);
H.setAttribute('data-bld','1');
function pick(a){return a[Math.floor(Math.random()*a.length)];}
function mk(cls,p,html){var e=document.createElement('div');e.className=cls;e.style.setProperty('--c',p.c);e.style.setProperty('--fg',p.f);if(html)e.innerHTML=html;layer.appendChild(e);return e;}
function at(e,x,y){e.style.transform='translate('+x.toFixed(1)+'px,'+y.toFixed(1)+'px)';}
function box(e,x,y,w,h){at(e,x,y);e.style.width=Math.max(0,w)+'px';e.style.height=Math.max(0,h)+'px';}
function eo(k){return 1-Math.pow(1-k,3);}function eio(k){return k<.5?4*k*k*k:1-Math.pow(-2*k+2,3)/2;}
function tw(ms,fn,ez){return new Promise(function(res){var t0=performance.now();function f(now){var k=Math.min(1,(now-t0)/ms);fn(ez?ez(k):k);if(k<1)requestAnimationFrame(f);else res();}requestAnimationFrame(f);});}
function wait(ms){return new Promise(function(r){setTimeout(r,ms);});}
function L(a,b,k){return a+(b-a)*k;}
function cursor(p){return mk('mc',p,'<svg viewBox="0 0 16 20"><path d="M1.5 1.5v15l4-3.8 2.7 6.1 2.6-1.1-2.7-6h5.6z"/></svg><span>'+p.n+'</span>');}
function start(R){var s=Math.random()<.5;return{x:s?R.left-110:R.right+60,y:R.top+R.height*(.25+Math.random()*.5)};}
function done(el){el.classList.add('bld-done');el.classList.remove('bld-in','typing');}
function reveal(el){el.classList.add('bld-in');setTimeout(function(){done(el);},1300);}
function leave(c,x,y){c.style.opacity='0';return tw(650,function(k){at(c,L(x,x+70,k),L(y,y+40,k));},eo).then(function(){c.remove();});}
async function card(el,p){
  var R=el.getBoundingClientRect(),z=R.height<130?.6:1,c=cursor(p),s=start(R),g=mk('mc-ghost',p),sel=mk('mc-sel',p,'<i></i><i></i><i></i><i></i><b>'+p.n+' · '+pick(CARD_L)+'</b>');
  box(g,R.left,R.top,R.width,R.height);at(c,s.x,s.y);
  requestAnimationFrame(function(){c.style.opacity='1';g.style.opacity='1';});
  await tw(650*z,function(k){var r=el.getBoundingClientRect();box(g,r.left,r.top,r.width,r.height);at(c,L(s.x,r.left-3,k),L(s.y,r.top-3,k));},eio);
  c.classList.add('click');await wait(140);sel.style.opacity='1';
  await tw(850*z,function(k){var r=el.getBoundingClientRect();box(g,r.left,r.top,r.width,r.height);box(sel,r.left,r.top,r.width*k,r.height*k);at(c,r.left+r.width*k-3,r.top+r.height*k-3);},eio);
  c.classList.remove('click');g.style.opacity='0';reveal(el);
  sel.querySelector('b').textContent=p.n+' · '+pick(DONE_L);
  var x=0,y=0;await tw(800*z,function(){var r=el.getBoundingClientRect();box(sel,r.left,r.top,r.width,r.height);x=r.right-3;y=r.bottom-3;at(c,x,y);});
  sel.style.opacity='0';await leave(c,x,y);sel.remove();g.remove();
}
function words(el){
  var list=[],tw2=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null),nodes=[],n;
  while((n=tw2.nextNode()))if(n.nodeValue.trim())nodes.push(n);
  nodes.forEach(function(nd){var f=document.createDocumentFragment();nd.nodeValue.split(/(\s+)/).forEach(function(s){if(!s)return;
    if(/^\s+$/.test(s)){f.appendChild(document.createTextNode(s));return;}var w=document.createElement('span');w.className='bw';w.textContent=s;f.appendChild(w);list.push(w);});
    nd.parentNode.replaceChild(f,nd);});
  return list;
}
async function type(el,p){
  var ws=words(el);if(!ws.length){reveal(el);return;}
  el.style.setProperty('--tc',p.c);el.classList.add('typing');
  var c=cursor(p),car=mk('mc-caret',p),R=el.getBoundingClientRect(),s=start(R),r0=ws[0].getBoundingClientRect();
  at(c,s.x,s.y);requestAnimationFrame(function(){c.style.opacity='1';});
  await tw(500,function(k){var r=ws[0].getBoundingClientRect();at(c,L(s.x,r.left+2,k),L(s.y,r.bottom-2,k));},eio);
  car.style.opacity='1';
  var big=/^H[1-3]$/.test(el.tagName)||el.classList.contains('b-title'),n=ws.length;
  var ms=big?Math.min(1500,n*130):Math.min(2400,Math.max(800,n*50)),i=0,x=0,y=0;
  await tw(ms,function(k){var m=Math.max(1,Math.ceil(k*n));while(i<m){ws[i].classList.add('on');i++;}
    var r=ws[i-1].getBoundingClientRect();box(car,r.right+2,r.top,2,r.height);x=r.right+6;y=r.bottom-4;at(c,x,y);});
  car.classList.add('blink');await wait(900);
  done(el);car.remove();await leave(c,x,y);
}
var free=P.slice(),q=[],run=0,next=performance.now()+650;
function instant(el){el.classList.add('bld-in');done(el);}
function pump(){
  while(q.length&&free.length&&run<5){
    var el=q.shift(),p=free.splice(Math.floor(Math.random()*free.length),1)[0],now=performance.now(),d=Math.max(0,next-now);
    next=Math.max(now,next)+260;run++;
    (function(el,p,d){setTimeout(function(){var job=el.matches(TEXT)?type(el,p):card(el,p);
      job.catch(function(){instant(el);}).then(function(){free.push(p);run--;pump();});},d);})(el,p,d);
  }
}
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(!e.isIntersecting)return;io.unobserve(e.target);
  q.push(e.target);while(q.length>6)instant(q.shift());});pump();},{rootMargin:'0px 0px -6% 0px',threshold:.12});
Array.prototype.forEach.call(document.querySelectorAll(ALL),function(el){
  if(el.parentElement&&el.parentElement.closest(ALL)){el.classList.add('bld-done');return;}
  io.observe(el);});
})();
"""

# 작은 움직임 3가지(인스타 '흔한 사이트 살리는 애니메이션' 참고): ① 누르면 쫀득 ② 탭 표시가 미끄러짐 ③ 깃허브 별 수 카운트업
CSS_MICRO = r"""
/* 홈 책갈피: 화면 왼쪽 위에 걸린 라임 책갈피, 누르면 도서관 첫 화면 */
a.homebm{position:fixed;top:0;left:max(14px,env(safe-area-inset-left));z-index:60;width:40px;height:58px;display:grid;place-items:end center;padding:0 0 17px;margin:0;
  background:linear-gradient(180deg,#8fd81a,#C6FF3D 55%,#d9ff7a);color:#0B0B0F!important;text-decoration:none;font-size:1.05rem;line-height:1;border:0!important;border-radius:0!important;
  clip-path:polygon(0 0,100% 0,100% 100%,50% 80%,0 100%);filter:drop-shadow(0 6px 10px rgba(0,0,0,.45));transition:transform .3s cubic-bezier(.3,1.5,.5,1)}
a.homebm:hover,a.homebm:focus-visible{transform:translateY(5px)}
a.homebm:focus-visible{outline:none;background:#fff}
.homebm-sp{flex:none;width:46px;height:1px}
/* 책 펼치고 넘어오면: 종이색에서 네온으로 스르륵 */
@media (prefers-reduced-motion:no-preference){
 html.from-book body::after{content:"";position:fixed;inset:0;z-index:2147483000;pointer-events:none;background:#F7F0DE;animation:paperout .65s cubic-bezier(.2,.7,.2,1) .05s both}
 @keyframes paperout{to{opacity:0;visibility:hidden}}
}
/* ① 누르면 살짝 눌림 */
a,button,summary,[role=tab],label{-webkit-tap-highlight-color:transparent}
button,summary,[role=tab]{touch-action:manipulation}
@media (prefers-reduced-motion:no-preference){
 :where(button,.btn,[role=tab],.copy,a.l3-enter,a.sv-go,a.l3-way){transition:scale .2s cubic-bezier(.23,1,.32,1)}
 :where(button,.btn,[role=tab],.copy,a.l3-enter,a.sv-go,a.l3-way):active{scale:.95;transition-duration:.08s}
 :where(summary,a.cardx,a.rowx,a.toc-card,.l3-notes a,.l3-ck,.sv-book,.ghmini a):active{scale:.985;transition:scale .08s}
}
/* ② 탭 표시(알약·밑줄)가 미끄러지듯 이동 */
.tab-ink{position:absolute;left:0;top:0;z-index:0;pointer-events:none;opacity:0}
@media (prefers-reduced-motion:no-preference){.tab-ink{transition:transform .42s cubic-bezier(.23,1,.32,1),width .42s cubic-bezier(.23,1,.32,1),height .42s cubic-bezier(.23,1,.32,1),opacity .2s}}
.ink-on>[role=tab]{position:relative;z-index:1}
.ink-pill>[role=tab][aria-selected=true]{background:transparent;border-color:transparent;box-shadow:none}
.ink-line>[role=tab][aria-selected=true]{border-bottom-color:transparent}
.l3-tabs.ink-on button[aria-selected=true]::after{display:none}
"""

JS_MICRO = r"""
(function(){
var H=document.documentElement,RM=window.matchMedia('(prefers-reduced-motion: reduce)');
function qa(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));}
/* ② 탭 표시 */
qa('[role=tablist]').forEach(function(tl){
  var tabs=qa('[role=tab]',tl).filter(function(x){return x.parentNode===tl;});if(tabs.length<2)return;
  var cs=getComputedStyle(tl);if(cs.position==='static')tl.style.position='relative';
  var t0=tabs.filter(function(x){return x.getAttribute('aria-selected')==='true';})[0];if(!t0)return;
  /* 선택된 탭의 원래 모양을 읽어서 같은 모양으로 움직임: 배경이 있으면 알약, 아니면 밑줄 */
  var s=getComputedStyle(t0),bg=s.backgroundColor,pill=!/^(transparent|rgba\(.*,\s*0\))$/.test(bg),lineH=2,lineC='',l3=tl.classList.contains('l3-tabs');
  if(!pill){
    if(l3){var af=getComputedStyle(t0,'::after');lineC=af.backgroundColor;lineH=parseFloat(af.height)||2;}
    else if(parseFloat(s.borderBottomWidth)>0){lineC=s.borderBottomColor;lineH=parseFloat(s.borderBottomWidth);}
    else return;
  }
  var ink=document.createElement('span'),snap=true;
  ink.className='tab-ink';ink.setAttribute('aria-hidden','true');
  if(pill){ink.style.background=bg;ink.style.boxShadow=s.boxShadow;}
  else{ink.style.background=lineC;ink.style.height=lineH+'px';ink.style.boxShadow='0 0 10px '+lineC;}
  tl.insertBefore(ink,tl.firstChild);tl.classList.add('ink-on',pill?'ink-pill':'ink-line');
  function place(){
    var t=tabs.filter(function(x){return x.getAttribute('aria-selected')==='true';})[0];
    if(!t||!t.offsetWidth){ink.style.opacity='0';snap=true;return;}
    if(snap)ink.style.transition='none';
    if(pill){ink.style.width=t.offsetWidth+'px';ink.style.height=t.offsetHeight+'px';ink.style.borderRadius=getComputedStyle(t).borderRadius;
      ink.style.transform='translate('+t.offsetLeft+'px,'+t.offsetTop+'px)';}
    else{var w=l3?Math.round(t.offsetWidth*.64):t.offsetWidth;ink.style.width=w+'px';
      ink.style.transform='translate('+(t.offsetLeft+(t.offsetWidth-w)/2)+'px,'+(t.offsetTop+t.offsetHeight-lineH+(l3?1:0))+'px)';}
    ink.style.opacity='1';
    if(snap){void ink.offsetWidth;ink.style.transition='';snap=false;}
  }
  new MutationObserver(place).observe(tl,{attributes:true,subtree:true,attributeFilter:['aria-selected']});
  if(window.ResizeObserver)new ResizeObserver(function(){snap=true;place();}).observe(tl);
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(function(){snap=true;place();});
  place();
});
/* ③ 별 수 카운트업: 보일 때 0부터 올라가고, 끝나면 원래 글자 그대로 */
var HOST='details.rk,details.dt,.toc-card,.gh-side,.blocks .card';
function ready(el,cb){
  var host=el.closest(HOST),stop=el.closest('.l3-stop'),vis=false,fired=false,mo=null,io;
  function ok(){
    if(fired||!vis)return;
    if(stop&&stop.classList.contains('away'))return;
    var bld=H.classList.contains('bld-on')&&host;
    if(bld&&!host.classList.contains('bld-in')&&!host.classList.contains('bld-done'))return;
    fired=true;io.disconnect();if(mo)mo.disconnect();setTimeout(cb,bld?200:0);
  }
  io=new IntersectionObserver(function(es){vis=es[es.length-1].isIntersecting;ok();},{threshold:.6});io.observe(el);
  var w=[host,stop].filter(Boolean);
  if(w.length){mo=new MutationObserver(ok);w.forEach(function(x){mo.observe(x,{attributes:true,attributeFilter:['class']});});}
}
function fmt(n,c){var s=String(Math.round(n));return c?s.replace(/\B(?=(\d{3})+(?!\d))/g,','):s;}
if(!RM.matches&&'IntersectionObserver' in window)qa('.rk .val,.ghmini span,.l3-notes .stv').forEach(function(el){
  if(el.childNodes.length!==1||el.firstChild.nodeType!==3)return;
  var txt=el.textContent,m=/^\s*(\d[\d,]*)★\s*$/.exec(txt);if(!m)return;
  var to=+m[1].replace(/,/g,''),c=m[1].indexOf(',')>=0;if(to<20)return;
  ready(el,function(){
    if(getComputedStyle(el).display==='inline'){el.style.display='inline-block';el.style.textAlign='right';}
    el.style.minWidth=el.offsetWidth+'px';el.style.fontVariantNumeric='tabular-nums';
    var t0=performance.now(),D=1200;
    (function f(now){var k=Math.min(1,(now-t0)/D),e=1-Math.pow(1-k,4);
      el.textContent=k<1?fmt(to*e,c)+'★':txt;if(k<1)requestAnimationFrame(f);})(t0);
  });
});
})();
"""

SPOT_JS = r"""
(function(){var tk=document.querySelector('.ticker');if(tk)tk.addEventListener('click',function(){tk.classList.toggle('paused');});})();
(function(){try{if(!matchMedia('(hover:hover) and (pointer:fine)').matches)return;}catch(e){return;}
var sel='.cardx,.rowx,.toc-card,.card,details.rk,details.dt,.toc a,.prompt,.num';
document.addEventListener('pointermove',function(e){var t=e.target;if(!t||!t.closest)return;var el=t.closest(sel);if(!el)return;
var r=el.getBoundingClientRect();el.style.setProperty('--mx',(e.clientX-r.left)+'px');el.style.setProperty('--my',(e.clientY-r.top)+'px');},{passive:true});
})();
"""

CSS_FX = r"""
/* ===== motion layer: 오로라 배경·입자감·줌 인트로·스크롤 등장·포인터 빛·페이지 전환 ===== */
html{background:radial-gradient(900px 600px at 0% -10%,rgba(139,124,255,.16),transparent 60%),radial-gradient(800px 600px at 110% 110%,rgba(198,255,61,.08),transparent 60%),var(--bg);background-attachment:fixed}
body{background:transparent}
body::before{content:"";position:fixed;inset:-25%;z-index:-1;pointer-events:none;
 background:radial-gradient(30% 26% at 22% 28%,rgba(139,124,255,.30),transparent 70%),radial-gradient(26% 24% at 78% 68%,rgba(198,255,61,.15),transparent 70%),
 radial-gradient(24% 26% at 62% 18%,rgba(76,182,255,.15),transparent 70%),radial-gradient(22% 20% at 30% 82%,rgba(255,92,138,.10),transparent 70%);filter:blur(30px)}
body::after{content:"";position:fixed;inset:0;z-index:2147483000;pointer-events:none;opacity:.08;mix-blend-mode:overlay;
 background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")}
@media (prefers-reduced-motion:no-preference){html:not(.still) body::before{animation:aurora 28s ease-in-out infinite alternate}}
@keyframes aurora{0%{transform:translate3d(0,0,0) rotate(0deg) scale(1)}50%{transform:translate3d(4%,-3%,0) rotate(8deg) scale(1.08)}100%{transform:translate3d(-4%,3%,0) rotate(-6deg) scale(1.02)}}
/* 빛이 지나가는 글자 */
.shine{background:linear-gradient(100deg,var(--accent) 0 38%,#FBFFE8 48%,var(--accent) 58% 100%);background-size:300% 100%;background-position:100% 0;
 -webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-fill-color:transparent;font-style:normal;filter:drop-shadow(0 0 26px rgba(198,255,61,.35))}
@media (prefers-reduced-motion:no-preference){html:not(.still) .shine{animation:shine 5s cubic-bezier(.6,0,.4,1) infinite}}
@keyframes shine{0%,30%{background-position:100% 0}100%{background-position:0% 0}}
/* 포인터를 따라가는 빛 */
@media (hover:hover){
 .cardx:hover,.rowx:hover,.toc-card:hover,.toc a:hover,details.rk:hover,details.dt:hover,.card:hover,.prompt:hover,.num:hover{
  background:radial-gradient(380px circle at var(--mx,50%) var(--my,50%),rgba(198,255,61,.11),transparent 55%),linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.012)),var(--surface)}
}
/* 오늘 카드: 테두리를 도는 빛 */
@property --ang{syntax:"<angle>";inherits:false;initial-value:0deg}
.cardx.today,.cardx.today:hover{border:1px solid transparent;background:linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.012)) padding-box,linear-gradient(var(--surface),var(--surface)) padding-box,
 conic-gradient(from var(--ang),rgba(198,255,61,.22),rgba(139,124,255,.3) 25%,#C6FF3D 40%,rgba(139,124,255,.3) 55%,rgba(198,255,61,.22)) border-box}
@media (prefers-reduced-motion:no-preference){html:not(.still) .cardx.today{animation:spin-ang 6s linear infinite}}
@keyframes spin-ang{to{--ang:360deg}}
/* 첫 화면 줌 인트로 */
.zoom{position:relative}
.zstage{position:relative;min-height:78svh;display:grid;place-items:center;text-align:center;padding:56px 20px 32px;overflow:hidden}
.zcopy{position:relative;z-index:1;display:flex;flex-direction:column;align-items:center}
.zcopy h1{font-size:clamp(2.5rem,7.2vw,6.5rem);line-height:1.04;letter-spacing:-.045em;font-weight:800}
.zcopy p{color:var(--muted);font-size:clamp(1rem,1.6vw,1.25rem);margin-top:18px}
.zgo{margin-top:28px}
.zring{position:absolute;left:50%;top:50%;width:min(72vmin,640px);aspect-ratio:1;translate:-50% -50%;border-radius:50%;pointer-events:none;
 border:1px solid rgba(198,255,61,.35);box-shadow:0 0 70px rgba(198,255,61,.14),inset 0 0 90px rgba(139,124,255,.2)}
.zring::before{content:"";position:absolute;inset:13%;border-radius:50%;border:1px solid rgba(139,124,255,.35)}
.zring::after{content:"";position:absolute;inset:30%;border-radius:50%;border:1px dashed rgba(255,255,255,.12)}
.zhint{display:none}
@media (prefers-reduced-motion:no-preference){
 @supports ((animation-timeline:scroll()) and (animation-range:0% 100%)){
  .zoom{height:200svh}
  #main{position:relative;z-index:2;margin-top:-100svh}
  .zstage{position:sticky;top:0;height:100svh;min-height:0}
  .zcopy{animation:z-copy linear both;animation-timeline:scroll(root);animation-range:0 65svh}
  .zring{animation:z-ring linear both;animation-timeline:scroll(root);animation-range:0 85svh}
  .zhint{display:flex;align-items:center;gap:10px;position:absolute;left:50%;bottom:28px;translate:-50% 0;color:var(--muted);font-size:.875rem;
   animation:z-hint linear both;animation-timeline:scroll(root);animation-range:0 15svh}
  .zhint span{position:relative;width:22px;height:34px;border:1.5px solid var(--muted);border-radius:12px}
  .zhint span::after{content:"";position:absolute;left:50%;top:7px;width:3px;height:7px;border-radius:2px;background:var(--accent);translate:-50% 0;animation:wheel 1.6s ease-in-out infinite}
 }
}
@keyframes z-copy{0%{scale:1;opacity:1;filter:blur(0)}35%{opacity:1}100%{scale:6;opacity:0;filter:blur(10px)}}
@keyframes z-ring{0%{scale:1;opacity:1}100%{scale:9;opacity:0}}
@keyframes z-hint{to{opacity:0}}
@keyframes wheel{0%{opacity:0;translate:-50% 0}30%{opacity:1}100%{opacity:0;translate:-50% 11px}}
.still-btn{margin-top:12px;background:none;border:1px solid var(--line);color:var(--muted);border-radius:999px;padding:0 14px;font-size:.8125rem;min-height:36px}
.still-btn:hover{color:var(--accent);border-color:var(--accent)}
@media (prefers-reduced-motion:reduce){.still-btn{display:none}}
/* 스크롤하면 떠오르는 카드 */
@media (prefers-reduced-motion:no-preference){
 @supports ((animation-timeline:view()) and (animation-range:entry)){
 }
}
@keyframes rise{from{opacity:0;translate:0 32px;scale:.97}to{opacity:1;translate:0 0;scale:1}}
/* PC 장표 넘김: 안쪽으로 빨려 들어가듯 */
@supports (animation-timeline:view()){@media (prefers-reduced-motion:no-preference){body.pc .slide>.slide-in{animation:pc-enter linear both;animation-timeline:view();animation-range:entry 0% entry 70%}}}
@keyframes pc-enter{from{opacity:.15;scale:.96;filter:blur(6px)}to{opacity:1;scale:1;filter:none}}
@keyframes slide-in{from{opacity:0;scale:1.035;filter:blur(8px)}to{opacity:1;scale:1;filter:blur(0)}}
/* 폰 읽기 진행 막대 */
@supports ((animation-timeline:scroll()) and (animation-range:0% 100%)){
 body.phone div.bar::after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:2px;background:linear-gradient(90deg,var(--violet),var(--accent));transform-origin:0 50%;scale:0 1;
  animation:prog linear both;animation-timeline:scroll(root)}
}
@keyframes prog{to{scale:1 1}}
/* 페이지 이동: 지금 화면은 다가오며 사라지고, 새 화면은 멀리서 다가옴 */
@media (prefers-reduced-motion:no-preference){
 @view-transition{navigation:auto}
 ::view-transition-old(root){animation:.55s cubic-bezier(.5,0,.75,0) both vt-out}
 ::view-transition-new(root){animation:1.1s cubic-bezier(.16,1,.3,1) both vt-in}
}
@keyframes vt-out{to{opacity:0;scale:1.12;filter:blur(10px)}}
@keyframes vt-in{from{opacity:0;scale:.92;filter:blur(8px)}}

/* ===== 첫 화면: 사이드바(PC)/위쪽 탭(폰), 토글 스위치, 카드 격자 ===== */
.shell{max-width:1240px;margin:0 auto;padding:0 20px}
.snav-logo{display:inline-flex;align-items:center;gap:8px;font-family:var(--disp);font-weight:700;letter-spacing:.06em;text-decoration:none;color:var(--text)}
.snav-logo b{color:var(--accent);font-weight:700}
.snav ul{list-style:none}
.snav ul a{text-decoration:none;color:var(--muted);font-weight:700;transition:color .2s,background .2s,box-shadow .2s}
.snav .n,.snav .c{font-family:var(--disp)}
.snav-upd{color:var(--muted);font-size:.8125rem;margin-top:6px}
.mswitch{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;min-height:44px;padding:0;background:none;border:0;color:var(--text);font-weight:700;font-size:.9375rem;text-align:left}
.sw-t{position:relative;flex:none;width:48px;height:28px;border-radius:999px;background:rgba(255,255,255,.12);border:1px solid var(--line);transition:background .25s,box-shadow .25s}
.sw-t i{position:absolute;top:3px;left:3px;width:20px;height:20px;border-radius:50%;background:#E8E8EE;transition:translate .3s cubic-bezier(.3,1.5,.5,1),background .25s}
.mswitch[aria-checked=true] .sw-t{background:var(--accent);border-color:var(--accent);box-shadow:0 0 18px -4px rgba(198,255,61,.8)}
.mswitch[aria-checked=true] .sw-t i{translate:20px 0;background:#0A0B05}
.mswitch:focus-visible{outline:2px solid var(--accent);outline-offset:4px;border-radius:10px}
@media (prefers-reduced-motion:reduce){.snav-set .mswitch,.fset{display:none}}
.fset{margin:28px 0 0;padding:6px 18px;border:1px solid var(--line);border-radius:var(--r);background:rgba(255,255,255,.03)}
.smain{min-width:0;padding-bottom:20px}
.blk{padding:6px 0 30px;scroll-margin-top:24px}
.blk h2.sh{display:flex;align-items:baseline;gap:10px;margin:14px 0 16px;font-size:.875rem;color:var(--text)}
.blk h2.sh .n{color:var(--accent);font-size:.8125rem}
.smain .today .stretch{font-size:clamp(1.5rem,2.4vw,2.125rem);line-height:1.25}
.smain .rows{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.smain .rowx{display:block;padding:18px 18px 16px;min-height:132px}
.smain .rowx .stretch{display:flex;flex-direction:column;gap:6px;height:100%}
.smain .rowx .d{font-family:var(--disp);font-size:.8125rem;color:var(--accent);font-weight:600}
.smain .rowx .th{white-space:normal;color:var(--text);font-weight:700;font-size:1.0625rem;line-height:1.4;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.smain .rowx .dots{display:flex;gap:7px;margin-top:auto;padding-top:10px}
.wkgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.wkgrid .wk{margin:0}
.smain .foot-note{padding:22px 0 48px}
@media (min-width:1000px){
 .shell{display:grid;grid-template-columns:232px minmax(0,1fr);gap:44px;align-items:start}
 .snav{position:sticky;top:24px;display:flex;flex-direction:column;gap:22px;padding:22px 16px 18px;min-height:calc(100svh - 48px);
  border:1px solid var(--line);border-radius:24px;background:rgba(19,19,24,.55);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
 .snav-logo{padding:0 8px}
 .snav ul{display:flex;flex-direction:column;gap:4px}
 .snav ul a{position:relative;display:flex;align-items:center;gap:12px;min-height:48px;padding:0 12px;border-radius:14px}
 .snav ul a:hover{color:var(--text);background:rgba(255,255,255,.05)}
 .snav ul a[aria-current=true]{color:var(--text);background:linear-gradient(90deg,rgba(198,255,61,.14),rgba(198,255,61,.02))}
 .snav ul a[aria-current=true]::before{content:"";position:absolute;left:0;top:12px;bottom:12px;width:3px;border-radius:3px;background:var(--accent);box-shadow:0 0 14px var(--accent)}
 .snav .n{font-size:.75rem;color:var(--muted);width:1.6em}
 .snav a[aria-current=true] .n{color:var(--accent)}
 .snav .c{margin-left:auto;font-size:.75rem;padding:1px 8px;border-radius:999px;background:rgba(255,255,255,.07);color:var(--muted)}
 .t-short{display:none}
 .snav-set{margin-top:auto;padding:14px 8px 0;border-top:1px solid var(--line)}
 .fset{display:none}
 .smain{padding-top:24px}
}
@media (max-width:999px){
 .snav{position:sticky;top:0;z-index:30;margin:0 -20px 6px;padding:10px 16px;background:rgba(9,9,12,.74);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);border-bottom:1px solid var(--line)}
 .snav-logo,.snav .n,.snav .c,.t-long,.snav-set{display:none}
 .snav ul{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none}
 .snav ul::-webkit-scrollbar{display:none}
 .snav ul a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:999px;white-space:nowrap;border:1px solid var(--line);background:rgba(255,255,255,.04)}
 .snav ul a[aria-current=true]{background:var(--accent);color:var(--on-accent);border-color:var(--accent);box-shadow:0 0 22px -6px rgba(198,255,61,.8)}
 .blk{scroll-margin-top:76px}
}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
/* ===== 스크롤에 맞춘 카드 전환: 기울어져 떠오르고, 나갈 땐 작아지며 흐려짐 ===== */
.blk,.rows,.wkgrid,.blocks,.b-cards,.b-numbers,.toc ol,.toc-grid,.gh-months{perspective:1200px}
@media (prefers-reduced-motion:no-preference){
 @supports ((animation-timeline:view()) and (animation-range:entry)){
  .cardx,.rowx,.toc a,.toc-card,.card,.num,.cmp .side,details.rk,details.dt,.prompt,.flip,.b-limits,.b-note,.step-panel,.gh-side{
   transform-origin:50% 100%;animation:rise3d linear both;animation-timeline:view();animation-range:entry 0% entry 100%}
  .smain .cardx,.smain .rowx{animation:card-io linear both;animation-timeline:view();animation-range:normal}
  .blk h2.sh,.sec-head h2{animation:wipe linear both;animation-timeline:view();animation-range:entry 10% entry 90%}
 }
}
@keyframes rise3d{from{opacity:0;translate:0 56px;scale:.94;rotate:x 16deg;filter:blur(5px)}to{opacity:1;translate:0 0;scale:1;rotate:x 0deg;filter:blur(0)}}
@keyframes card-io{
 entry 0%{opacity:0;translate:0 90px;scale:.9;rotate:x 20deg;filter:blur(8px)}
 entry 100%,exit 0%{opacity:1;translate:0 0;scale:1;rotate:x 0deg;filter:blur(0)}
 exit 100%{opacity:0;translate:0 -40px;scale:.92;rotate:x -10deg;filter:blur(6px)}}
@keyframes wipe{from{clip-path:inset(0 100% 0 0);opacity:.2}to{clip-path:inset(0 0 0 0);opacity:1}}

/* ===== 디지털 뉴스 + 도서관 (기사 페이지) ===== */
.ticker{overflow:hidden;height:30px;display:flex;align-items:center;border-bottom:1px solid var(--line);background:linear-gradient(90deg,rgba(198,255,61,.09),rgba(139,124,255,.06));
 font-family:var(--mono);font-size:.75rem;color:#D4D4DE;white-space:nowrap;cursor:default}
.tk-track{display:inline-flex;flex:none}
.tk-track>span{display:inline-flex;align-items:center;gap:8px;padding:0 22px 0 0}
.tk-live{color:var(--accent);font-weight:700;letter-spacing:.1em}
.tk-i b{color:var(--accent);font-weight:700}
.tk-i::after{content:"/";color:rgba(255,255,255,.25);margin-left:14px}
@media (prefers-reduced-motion:no-preference){html:not(.still) .tk-track{animation:ticker 38s linear infinite}}
.ticker:hover .tk-track,.ticker.paused .tk-track{animation-play-state:paused}
@keyframes ticker{to{translate:-50% 0}}
body.pc .ticker{flex:none}
.mast{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:6px 16px;padding:10px 0;border-top:3px double rgba(255,255,255,.28);border-bottom:1px solid rgba(255,255,255,.18);margin-bottom:6px}
.mast-brand{font-family:var(--disp);font-weight:700;letter-spacing:.14em;color:var(--accent)}
.mast-meta{font-family:var(--mono);font-size:.75rem;letter-spacing:.06em;color:var(--muted)}
.cover{position:relative}
.stamp{position:absolute;right:4px;top:64px;display:flex;flex-direction:column;align-items:center;gap:1px;padding:8px 14px;border:2px solid var(--accent);border-radius:10px;
 color:var(--accent);font-family:var(--mono);font-size:.625rem;letter-spacing:.08em;rotate:-9deg;opacity:.85;box-shadow:0 0 22px -6px rgba(198,255,61,.6),inset 0 0 12px rgba(198,255,61,.12);pointer-events:none}
.stamp b{font-family:var(--font);font-size:1.25rem;letter-spacing:.2em;font-weight:800;line-height:1.2}
body.pc .stamp{right:0;top:22%;scale:1.25}
@media (prefers-reduced-motion:no-preference){.stamp{animation:stamp-in .7s cubic-bezier(.2,1.6,.4,1) 1.6s backwards}}
@keyframes stamp-in{from{scale:2.4;opacity:0;rotate:-24deg}}
body.pc .cover h1{max-width:15ch}
body.phone .cover h1{padding-right:84px}
body.phone .wrap,.smain{overflow-x:clip}
body.phone .stamp{top:196px;right:0}
.sec-head .secl,.sec-tab .secl{font-family:var(--mono);font-size:.6875rem;letter-spacing:.14em;color:var(--muted)}
.sec-head .callno,.sec-tab .callno{font-family:var(--mono);font-size:.6875rem;color:var(--muted);margin-left:auto;border:1px solid var(--line);border-radius:6px;padding:1px 7px}
.sec-head .row{flex-wrap:wrap}
body.phone .sec-head .row{display:none}
.sec-tab{position:sticky;top:82px;z-index:15;display:flex;align-items:center;gap:8px;margin:0 -16px 18px;padding:8px 16px;
 background:rgba(9,9,12,.78);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--line);border-top:1px solid var(--line)}
.sec-tab b{font-family:var(--disp);color:var(--accent)}
.sec-tab .tt{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:.8125rem;font-weight:700;color:#D4D4DE}
body.phone section.sec{scroll-margin-top:84px;border-top:0;padding-top:24px}
/* 지난 근황 카드: 도서 목록 카드 */
.smain .rowx{background:repeating-linear-gradient(180deg,transparent 0 27px,rgba(255,255,255,.04) 27px 28px) 0 46px/100% calc(100% - 46px) no-repeat,
 linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.012)),var(--surface)}
.smain .rowx::before{content:"";position:absolute;bottom:10px;left:50%;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:var(--bg);border:1px solid var(--line);box-shadow:inset 0 1px 3px rgba(0,0,0,.7)}
.cno{font-family:var(--mono);color:var(--muted);margin-right:8px;font-weight:500}
/* 기사 속 카드: 서랍에서 꺼내듯 들어오고, 지나가면 살짝 들어감 */
@media (prefers-reduced-motion:no-preference){
 @supports ((animation-timeline:view()) and (animation-range:entry)){
  .blocks .card,.blocks .num,.blocks .flip,.blocks .prompt,.blocks details,.blocks .b-note,.blocks .b-limits,.blocks .cmp .side,.blocks .step-panel{
   animation:drawer linear both;animation-timeline:view();animation-range:normal}
  .blocks .b-text,.blocks .b-list,.blocks .b-title,.sec-head p{animation:ink linear both;animation-timeline:view();animation-range:entry 0% entry 70%}
 }
}
@keyframes drawer{
 entry 0%{opacity:0;translate:0 56px;scale:.94;rotate:x 16deg;filter:blur(5px)}
 entry 100%,exit 0%{opacity:1;translate:0 0;scale:1;rotate:x 0deg;filter:blur(0)}
 exit 100%{opacity:.2;translate:0 -24px;scale:.95;rotate:x -8deg;filter:blur(2px)}}
@keyframes ink{from{opacity:0;translate:0 14px;filter:blur(3px)}to{opacity:1;translate:0 0;filter:blur(0)}}

/* ===== 멀티 커서: 여러 명이 실시간으로 카드를 만드는 연출 (기사·깃허브 페이지) ===== */
html.bld-on :is(body.pc,body.phone) :is(.blocks .card,.blocks .num,.blocks .flip,.blocks .prompt,.blocks details,.blocks .b-note,.blocks .b-limits,.blocks .cmp .side,.blocks .step-panel,.toc-card,details.rk,details.dt,.gh-side,.cover h1,.blocks .b-text,.blocks .b-title,.blocks .b-list,.sec-head h2,.sec-head p,.blk h2.sh):not(.bld-done){animation:none!important;opacity:0;translate:0 26px;filter:blur(6px)}
html.bld-on .bld-in{opacity:1!important;translate:0 0!important;filter:blur(0)!important;
 transition:opacity 1s ease,translate 1.2s cubic-bezier(.16,1,.3,1),filter 1s ease}
html.bld-on .typing{opacity:1!important;translate:none!important;filter:none!important}
.typing .bw{opacity:0;transition:opacity .25s ease}
.typing .bw.on{opacity:1;animation:bw-flash .9s ease}
@keyframes bw-flash{from{color:var(--tc,#C6FF3D);text-shadow:0 0 10px var(--tc,#C6FF3D)}}
.mc-layer{position:fixed;inset:0;pointer-events:none;z-index:2147482000;overflow:hidden}
.mc,.mc-sel,.mc-ghost,.mc-caret{position:absolute;left:0;top:0;will-change:transform}
.mc{display:flex;align-items:flex-start;opacity:0;transition:opacity .35s ease}
.mc svg{width:18px;height:22px;fill:var(--c);stroke:#09090C;stroke-width:1.3;stroke-linejoin:round;transition:scale .15s ease;transform-origin:2px 2px;
 filter:drop-shadow(0 2px 5px rgba(0,0,0,.55)) drop-shadow(0 0 7px color-mix(in srgb,var(--c) 55%,transparent))}
.mc.click svg{scale:.78}
.mc span{margin:15px 0 0 -3px;padding:3px 8px 4px;border-radius:4px 999px 999px 999px;background:var(--c);color:var(--fg);
 font:700 11px/1.2 var(--font);white-space:nowrap;box-shadow:0 6px 16px -6px var(--c)}
body.phone .mc{scale:.86;transform-origin:0 0}
.mc-ghost{border:1.5px dashed rgba(255,255,255,.24);border-radius:16px;opacity:0;transition:opacity .45s ease;
 background:repeating-linear-gradient(135deg,rgba(255,255,255,.03) 0 8px,transparent 8px 16px)}
.mc-sel{border:1.5px solid var(--c);border-radius:12px;background:color-mix(in srgb,var(--c) 7%,transparent);opacity:0;transition:opacity .4s ease}
.mc-sel i{position:absolute;width:7px;height:7px;background:#09090C;border:1.5px solid var(--c);border-radius:2px}
.mc-sel i:nth-child(1){left:-5px;top:-5px}.mc-sel i:nth-child(2){right:-5px;top:-5px}.mc-sel i:nth-child(3){left:-5px;bottom:-5px}.mc-sel i:nth-child(4){right:-5px;bottom:-5px}
.mc-sel b{position:absolute;left:-1.5px;bottom:100%;margin-bottom:5px;padding:3px 7px;border-radius:5px 5px 5px 0;background:var(--c);color:var(--fg);
 font:600 10.5px/1.2 var(--mono);white-space:nowrap}
.mc-caret{width:2px;border-radius:1px;background:var(--c);box-shadow:0 0 8px var(--c);opacity:0;transition:opacity .2s}
.mc-caret.blink{animation:mc-blink .5s steps(1) 3}
@keyframes mc-blink{50%{opacity:0}}
"""

JS_COMMON = r"""
(function(){
var reduce=window.matchMedia('(prefers-reduced-motion: reduce)');
function qa(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));}
/* 단계 */
qa('[data-steps]').forEach(function(box){
  var tabs=qa('[role=tab]',box),panels=qa('[role=tabpanel]',box);
  function sel(i,focus){
    tabs.forEach(function(t,k){var on=k===i;t.setAttribute('aria-selected',on?'true':'false');t.tabIndex=on?0:-1;panels[k].hidden=!on;});
    if(focus)tabs[i].focus();
    var c=tabs[i].parentNode;
    if(c.scrollWidth>c.clientWidth){var l=tabs[i].offsetLeft-(c.clientWidth-tabs[i].offsetWidth)/2;c.scrollTo({left:l,behavior:reduce.matches?'auto':'smooth'});}
  }
  tabs.forEach(function(t,k){
    t.addEventListener('click',function(){sel(k,false);});
    t.addEventListener('keydown',function(e){
      var n=k,L=tabs.length;
      if(e.key==='ArrowRight')n=(k+1)%L;else if(e.key==='ArrowLeft')n=(k-1+L)%L;
      else if(e.key==='Home')n=0;else if(e.key==='End')n=L-1;else return;
      e.preventDefault();e.stopPropagation();sel(n,true);
    });
  });
});
/* 뒤집기 카드 */
qa('.flip').forEach(function(b){
  b.addEventListener('click',function(){
    var on=b.getAttribute('aria-pressed')!=='true';
    b.setAttribute('aria-pressed',on?'true':'false');
    b.classList.toggle('is-flipped',on);
    b.querySelector('.front').setAttribute('aria-hidden',on?'true':'false');
    b.querySelector('.back').setAttribute('aria-hidden',on?'false':'true');
  });
});
/* 복사 */
var toast=document.getElementById('toast'),tt;
function say(m){toast.textContent=m;toast.classList.add('show');clearTimeout(tt);tt=setTimeout(function(){toast.classList.remove('show');},1800);}
function fallbackCopy(t){
  var ta=document.createElement('textarea');ta.value=t;ta.setAttribute('readonly','');
  ta.style.cssText='position:fixed;top:0;left:0;opacity:0;font-size:16px';
  document.body.appendChild(ta);ta.select();ta.setSelectionRange(0,t.length);
  var ok=false;try{ok=document.execCommand('copy');}catch(e){}
  document.body.removeChild(ta);return ok;
}
function copyText(t){
  if(navigator.clipboard&&navigator.clipboard.writeText){
    return navigator.clipboard.writeText(t).then(function(){return true;},function(){return fallbackCopy(t);});
  }
  return Promise.resolve(fallbackCopy(t));
}
qa('.copy').forEach(function(b){
  b.addEventListener('click',function(){
    var t=b.closest('.prompt').querySelector('code').textContent;
    copyText(t).then(function(ok){
      if(ok){say('복사 완료, 땡큐 ✨');b.textContent='복사됨';setTimeout(function(){b.textContent='복사';},1500);}
      else say('복사 안 됨. 글을 길게 눌러서 직접 복사해 줘');
    });
  });
});
})();
"""

JS_PC = r"""
(function(){
var deck=document.getElementById('deck');
var slides=Array.prototype.slice.call(document.querySelectorAll('.slide'));
var dots=Array.prototype.slice.call(document.querySelectorAll('.dot'));
var counter=document.getElementById('counter');
var reduce=window.matchMedia('(prefers-reduced-motion: reduce)');
var cur=-1;
function clamp(i){return Math.max(0,Math.min(slides.length-1,i));}
function fromHash(){var n=parseInt((location.hash||'').slice(1),10);return(n>=1&&n<=slides.length)?n-1:0;}
function mark(i){
  if(i===cur)return;cur=i;
  dots.forEach(function(d,k){if(k===i)d.setAttribute('aria-current','true');else d.removeAttribute('aria-current');});
  counter.textContent=(i+1)+' / '+slides.length;
  try{history.replaceState(null,'','#'+(i+1));}catch(e){}
}
function go(i,instant){
  i=clamp(i);
  deck.scrollTo({top:slides[i].offsetTop,behavior:(instant||reduce.matches)?'auto':'smooth'});
  mark(i);
}
if('IntersectionObserver' in window){
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting)mark(slides.indexOf(e.target));});},
    {root:deck,rootMargin:'-45% 0px -54% 0px',threshold:0});
  slides.forEach(function(s){io.observe(s);});
}else{
  deck.addEventListener('scroll',function(){var y=deck.scrollTop+deck.clientHeight/2,k=0;
    slides.forEach(function(s,j){if(s.offsetTop<=y)k=j;});mark(k);},{passive:true});
}
dots.forEach(function(d,k){d.addEventListener('click',function(){go(k);});});
Array.prototype.forEach.call(document.querySelectorAll('[data-go]'),function(b){
  b.addEventListener('click',function(){go(parseInt(b.getAttribute('data-go'),10)-1);deck.focus({preventScroll:true});});
});
window.addEventListener('hashchange',function(){go(fromHash());});
document.addEventListener('keydown',function(e){
  if(e.ctrlKey||e.metaKey||e.altKey||e.defaultPrevented)return;
  var t=e.target,tn=t&&t.tagName;
  if(tn==='INPUT'||tn==='TEXTAREA'||tn==='SELECT'||(t&&t.isContentEditable))return;
  if(t&&t.closest&&t.closest('[role=tablist]'))return;
  if(e.key==='ArrowRight'){e.preventDefault();go(cur+1);}
  else if(e.key==='ArrowLeft'){e.preventDefault();go(cur-1);}
});
var i0=fromHash();
if(i0)deck.scrollTop=slides[i0].offsetTop;
mark(i0);
if(!document.activeElement||document.activeElement===document.body)deck.focus({preventScroll:true});
})();
"""

JS_PHONE = r"""
(function(){
var sheet=document.getElementById('sheet'),btn=document.getElementById('tocBtn');
if(!sheet||!btn)return;
btn.addEventListener('click',function(){
  if(sheet.showModal){sheet.showModal();btn.setAttribute('aria-expanded','true');}
  else{location.hash='#toc';}
});
sheet.addEventListener('close',function(){btn.setAttribute('aria-expanded','false');});
sheet.addEventListener('click',function(e){
  if(e.target===sheet||e.target.closest('.sheet-close')||e.target.closest('a'))sheet.close();
});
})();
"""

DETECT_JS = r"""function swaiPhone(){
var p=null;try{p=localStorage.getItem('swai.view');}catch(e){}
if(p==='phone')return true;if(p==='pc')return false;
try{if(navigator.userAgentData&&navigator.userAgentData.mobile===true)return true;}catch(e){}
if(/Android|iPhone|iPod|Mobile|Windows Phone/i.test(navigator.userAgent||''))return true;
try{return window.matchMedia('(max-width: 767px)').matches;}catch(e){return false;}
}"""

HEAD_PC = DETECT_JS + "\ntry{if(swaiPhone())location.replace('phone.html'+location.hash);}catch(e){}"
HEAD_PHONE = DETECT_JS + "\ntry{if(!swaiPhone())location.replace('pc.html'+location.hash);}catch(e){}"

JS_VIEW = r"""
(function(){
Array.prototype.forEach.call(document.querySelectorAll('a[data-view]'),function(a){
  a.addEventListener('click',function(){try{localStorage.setItem('swai.view',a.getAttribute('data-view'));}catch(e){}});
});
Array.prototype.forEach.call(document.querySelectorAll('a[data-auto]'),function(a){
  a.addEventListener('click',function(){try{localStorage.removeItem('swai.view');}catch(e){}});
});
})();
"""

JS_INDEX = r"""
(function(){
var root=document.documentElement,sws=document.querySelectorAll('.mswitch');
function sync(){var on=!root.classList.contains('still');Array.prototype.forEach.call(sws,function(b){b.setAttribute('aria-checked',on?'true':'false');});}
Array.prototype.forEach.call(sws,function(b){b.addEventListener('click',function(){var st=root.classList.toggle('still');try{localStorage.setItem('swai.still',st?'1':'0');}catch(e){}sync();});});
sync();
var links=Array.prototype.slice.call(document.querySelectorAll('.snav ul a'));
function mark(id){links.forEach(function(a){if(a.getAttribute('href')==='#'+id)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current');});}
var hold=0;
links.forEach(function(a){a.addEventListener('click',function(){mark(a.getAttribute('href').slice(1));hold=Date.now()+1200;});});
function atEnd(){return innerHeight+scrollY>=document.documentElement.scrollHeight-4;}
if('IntersectionObserver' in window){
  var io=new IntersectionObserver(function(es){if(Date.now()<hold||atEnd())return;es.forEach(function(e){if(e.isIntersecting)mark(e.target.id);});},{rootMargin:'-35% 0px -60% 0px'});
  links.forEach(function(a){var s=document.getElementById(a.getAttribute('href').slice(1));if(s)io.observe(s);});
  addEventListener('scroll',function(){if(Date.now()>=hold&&atEnd()&&links.length)mark(links[links.length-1].getAttribute('href').slice(1));},{passive:true});
}
try{var ph=swaiPhone();Array.prototype.forEach.call(document.querySelectorAll('a[href$="/index.html"]'),function(a){var h=a.getAttribute('href');if(/^(days|weeks|github)\//.test(h))a.setAttribute('href',h.replace(/index\.html$/,ph?'phone.html':'pc.html'));});}catch(e){}
})();
"""


# ----------------------------------------------------------------------------
# 페이지 조립
# ----------------------------------------------------------------------------
SITE_URL = "https://swainews.pages.dev/"
OG_DESC = "밤새 터진 AI 소식, 고양이 사서가 매일 아침 7시에 입고함. 깃허브 떡상 AI까지 한 번에"


def og_meta(title, desc="", path=""):
    """카톡·인스타·스레드 링크 미리보기(썸네일 카드)."""
    desc = re.sub(r"[*`]", "", desc or OG_DESC)
    if len(desc) > 110:
        desc = desc[:108].rstrip() + "…"
    url = SITE_URL + path
    tags = [("property", "og:type", "website"), ("property", "og:site_name", "SwAI 도서관 · 스와이"),
            ("property", "og:title", re.sub(r"[*`]", "", title)), ("property", "og:description", desc),
            ("property", "og:url", url), ("property", "og:image", SITE_URL + "og.png"),
            ("property", "og:image:width", "1200"), ("property", "og:image:height", "630"),
            ("property", "og:image:alt", "고양이 사서가 있는 SwAI 마법숲 도서관"),
            ("property", "og:locale", "ko_KR"), ("name", "twitter:card", "summary_large_image"),
            ("name", "description", desc)]
    return "".join('<meta %s="%s" content="%s">\n' % (a, k, esc(v)) for a, k, v in tags)


HOME_BM = '<a class="homebm" href="%sindex.html" aria-label="홈으로 (도서관 첫 화면)" title="홈으로">🏠</a>'


def article_head(issue):
    """기사 화면 머리: 읽음 표시(첫 화면 책에 '대출 완료' 도장) + 책 펼치고 넘어왔는지 확인."""
    key = "%s/%s" % (issue["kind"], issue["date"])
    return ("try{var K=%s,r=JSON.parse(localStorage.getItem('swai.read')||'[]');if(r.indexOf(K)<0){r.push(K);"
            "localStorage.setItem('swai.read',JSON.stringify(r.slice(-80)));}}catch(e){}"
            "try{if(sessionStorage.getItem('swai.fromBook')){sessionStorage.removeItem('swai.fromBook');"
            "document.documentElement.classList.add('from-book');}}catch(e){}" % json.dumps(key))


def shell(title, body_class, css, body, js, head="", meta=""):
    head = STILL_JS + "\n" + DBG_JS + ("\n" + head if head else "")
    css = css + CSS_NEON + ("" if body_class == "router" else CSS_FX) + CSS_MICRO
    js = js + ("" if body_class == "router" else SPOT_JS) + "</script>\n<script>" + JS_MICRO  # 별도 태그: 오류가 나도 다른 스크립트에 영향 없게
    if body_class.split()[0] in ("pc", "phone"):
        js = js + "</script>\n<script>" + BUILD_JS  # 별도 태그: 앞 스크립트 오류가 커서 연출을 막지 않게
    return ("<!DOCTYPE html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
            "<meta name=\"color-scheme\" content=\"dark\">\n<meta name=\"theme-color\" content=\"#09090C\">\n"
            "<link rel=\"manifest\" href=\"/manifest.webmanifest\">\n"
            "<link rel=\"icon\" type=\"image/png\" sizes=\"48x48\" href=\"/icons/favicon-48.png\">\n"
            "<link rel=\"icon\" type=\"image/png\" sizes=\"32x32\" href=\"/icons/favicon-32.png\">\n"
            "<link rel=\"apple-touch-icon\" href=\"/icons/apple-touch-icon.png\">\n"
            "<meta name=\"apple-mobile-web-app-title\" content=\"스와이\">\n"
            "<meta name=\"application-name\" content=\"스와이\">\n"
            "<meta name=\"mobile-web-app-capable\" content=\"yes\">\n"
            "<meta name=\"apple-mobile-web-app-status-bar-style\" content=\"black-translucent\">\n"
            "<title>%s</title>\n%s"
            "<link rel=\"preconnect\" href=\"https://cdn.jsdelivr.net\" crossorigin>\n"
            "<link rel=\"stylesheet\" href=\"%s\">\n"
            "<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">\n"
            "<link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>\n"
            "<link rel=\"stylesheet\" href=\"%s\">\n"
            "<style>%s</style>\n%s</head>\n<body class=\"%s\">\n%s\n"
            "<div id=\"toast\" class=\"toast\" role=\"status\" aria-live=\"polite\"></div>\n"
            "<script>%s</script>\n</body>\n</html>\n"
            % (esc(title), meta, FONT_URL, DISP_FONT_URL, css, "<script>%s</script>\n" % head if head else "", body_class, body, js))


def week_range(wdate):
    s = dt.date.fromisoformat(wdate)
    return s, s + dt.timedelta(days=6)


class Site:
    def __init__(self, issues, gh=None):
        self.gh = gh
        self.days = sorted([i for i in issues if i["type"] == "daily"], key=lambda x: x["date"])
        self.weeks = sorted([i for i in issues if i["type"] == "weekly"], key=lambda x: x["date"])

    def neighbors(self, issue):
        ds = [d["date"] for d in self.days]
        k = ds.index(issue["date"])
        return (self.days[k - 1] if k > 0 else None, self.days[k + 1] if k + 1 < len(ds) else None)

    def week_of(self, date):
        # 일간은 전날 소식이므로 내용 날짜(올린 날 - 1일) 기준으로 주간을 찾는다.
        d = dt.date.fromisoformat(date) - dt.timedelta(days=1)
        for w in self.weeks:
            a, b = week_range(w["date"])
            if a <= d <= b:
                return w
        return None

    def days_in(self, week):
        a, b = week_range(week["date"])
        one = dt.timedelta(days=1)
        return [d for d in self.days if a <= dt.date.fromisoformat(d["date"]) - one <= b]


def end_nav(issue, site, mode, other_btn=""):
    """끝 부분: 전날/다음날, 주간 링크, 일간 목록 링크. mode = pc|phone"""
    f = "%s.html" % mode
    o = ['<div class="endnav">']
    if issue["type"] == "daily":
        p, n = site.neighbors(issue)
        if p:
            o.append('<a class="btn grow" href="../%s/%s">← 전날 · %s</a>' % (p["date"], f, esc(p["data"]["label"])))
        if n:
            o.append('<a class="btn grow" href="../%s/%s">다음날 · %s →</a>' % (n["date"], f, esc(n["data"]["label"])))
        w = site.week_of(issue["date"])
        if w:
            o.append('<a class="btn grow" href="../../weeks/%s/%s">이 주의 주간 정리 · %s</a>'
                     % (w["date"], f, esc(w["data"]["label"])))
    o.append(other_btn)
    o.append('<a class="btn grow" href="../../index.html">🏠 홈으로</a></div>')
    html_ = "".join(o)
    if issue["type"] == "weekly":
        ds = site.days_in(issue)
        if ds:
            html_ += '<div class="endlist">이 주의 일간<ul>%s</ul></div>' % "".join(
                '<li><a href="../../days/%s/%s">%s</a></li>' % (d["date"], f, esc(d["data"]["label"])) for d in ds)
    return html_


def end_text(issue):
    return voice(issue, "outro", "내일 아침 7시에 또 근황 들고 옴, 씨유 👋" if issue["type"] == "daily"
                 else "다음 주 월요일에 한 주 결산 들고 옴 👋")


def sec_head(i, s, call=""):
    sub = '<p>%s</p>' % rich(s["subtitle"]) if s.get("subtitle") else ""
    cn = '<span class="callno">No.%s</span>' % esc(call) if call else ""
    return ('<div class="sec-head"><div class="row"><span class="secl">SECTION</span><span class="no">%02d</span>%s%s</div>'
            '<h2>%s</h2>%s</div>' % (i + 1, tag_html(s["tag"]), cn, rich(s["title"]), sub))


def call_no(issue, i):
    return "%s.%02d" % (issue["date"][5:].replace("-", ""), i + 1)


def vol_no(issue, site):
    lst = site.days if issue["type"] == "daily" else site.weeks
    for k, it in enumerate(lst):
        if it["date"] == issue["date"]:
            return k + 1
    return 1


def masthead(issue, site):
    day = dt.date.fromisoformat(issue["date"])
    return ('<div class="mast"><span class="mast-brand">SwAI</span><span class="mast-meta">VOL.%02d · %s %s · %s EDITION</span></div>'
            % (vol_no(issue, site), day.strftime("%Y.%m.%d"), ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")[day.weekday()],
               "DAILY" if issue["type"] == "daily" else "WEEKLY"))


def stamp(issue):
    return ('<div class="stamp" aria-hidden="true"><span>SwAI 도서관</span><b>%s</b><span>%s</span></div>'
            % ("입고" if issue["type"] == "daily" else "결산", issue["date"].replace("-", ".")))


def ticker(issue):
    d = issue["data"]
    items = "".join('<span class="tk-i"><b>%02d</b>%s</span>' % (i + 1, esc(re.sub(r"[*`]", "", s["title"])))
                    for i, s in enumerate(d["sections"]))
    seq = '<span class="tk-live">● %s</span>%s' % ("TODAY" if issue["type"] == "daily" else "THIS WEEK", items)
    return '<div class="ticker" aria-hidden="true"><div class="tk-track">%s%s</div></div>' % (seq, seq)


def kicker(issue):
    return "일간" if issue["type"] == "daily" else "주간"


def cover_meta(issue):
    d = issue["data"]
    pre = "다룬 날" if issue["type"] == "daily" else "다룬 기간"
    return "%s · %s" % (pre, esc(d["covers"]))


def build_pc(issue, site):
    d, cx = issue["data"], Ctx()
    secs = d["sections"]
    slides = []
    titles = ["표지", "목차"]
    slides.append(
        '<section class="slide" id="s1" aria-label="표지"><div class="slide-in cover">%s%s'
        '<h1>%s</h1><div class="meta">%s · %s</div>'
        '<p class="intro">%s</p><div class="actions"><button type="button" class="btn primary" data-go="2">목차 보기</button></div>'
        '</div></section>' % (masthead(issue, site), stamp(issue), rich(d["theme"]), esc(d["label"]), cover_meta(issue), rich(d["intro"])))
    toc = "".join(
        '<button type="button" class="toc-card" data-go="%d"><span class="no">%02d</span>%s<b>%s</b>%s</button>'
        % (i + 3, i + 1, tag_html(s["tag"]), rich(s["title"]),
           '<span class="sub">%s</span>' % rich(s["subtitle"]) if s.get("subtitle") else "")
        for i, s in enumerate(secs))
    slides.append('<section class="slide" id="s2" aria-label="목차"><div class="slide-in"><h2 class="slide-title">목차</h2>'
                  '<div class="toc-grid">%s</div></div></section>' % toc)
    for i, s in enumerate(secs):
        titles.append("%02d %s" % (i + 1, s["title"]))
        slides.append('<section class="slide" id="s%d" aria-label="%s"><div class="slide-in">%s<div class="blocks">%s</div></div></section>'
                      % (i + 3, esc(s["title"]), sec_head(i, s, call_no(issue, i)), render_blocks(s, cx)))
    titles.append("끝")
    n = len(secs) + 3
    toc_btn = '<button type="button" class="btn grow" data-go="2">목차로</button>'
    slides.append(
        '<section class="slide" id="s%d" aria-label="끝"><div class="slide-in endwrap"><h2>%s</h2>'
        '<p>%s · 끝까지 읽어 줘서 쌩큐베리감사</p>%s<div class="upd">%s</div></div></section>'
        % (n, end_text(issue), esc(d["label"]), end_nav(issue, site, "pc", toc_btn), fmt_updated(d.get("updated"))))
    for k in range(len(slides) - 1):
        nxt = esc(re.sub(r"[*`]", "", titles[k + 1]))
        cue = ('<span class="mouse" aria-hidden="true"></span><span class="nx">휠 내리면 다음 장</span><b>%s</b>' % nxt if k == 0
               else '<span class="nx">NEXT</span><b>%s</b><i aria-hidden="true">↓</i>' % nxt)
        slides[k] = slides[k][:-len("</section>")] + '<button type="button" class="next-cue" data-go="%d">%s</button></section>' % (k + 2, cue)
    dots = "".join('<button type="button" class="dot" aria-label="%d번째 장: %s"></button>' % (k + 1, esc(t))
                   for k, t in enumerate(titles))
    body = (
        HOME_BM % "../../" + '<header class="top"><span class="homebm-sp"></span><span class="brand">스와이 · %s</span>'
        '<a href="phone.html" data-view="phone">폰으로 보기</a>'
        '<a href="index.html" data-auto>자동으로 보기</a></header>\n%s\n'
        '<main class="deck" id="deck" tabindex="-1">%s</main>\n'
        '<footer class="foot"><nav class="dots" aria-label="장 이동">%s</nav><span id="counter" aria-live="polite"></span></footer>'
        % (esc(d["label"]), ticker(issue), "\n".join(slides), dots))
    return shell("스와이 · %s (컴퓨터판)" % d["label"], "pc", CSS_BASE + CSS_PC, body, JS_COMMON + JS_PC + JS_VIEW,
                 HEAD_PC + "\n" + article_head(issue), issue_og(issue, "pc.html"))


def build_phone(issue, site):
    d, cx = issue["data"], Ctx()
    secs = d["sections"]
    toc_items = "".join(
        '<li><a href="#%s"><span class="no">%02d</span><span class="t">%s</span>%s</a></li>'
        % (esc(s["id"]), i + 1, rich(s["title"]), dot_html(s["tag"])) for i, s in enumerate(secs))
    sheet_items = "".join(
        '<li><a href="#%s"><span class="no">%02d</span><span>%s</span></a></li>'
        % (esc(s["id"]), i + 1, rich(s["title"])) for i, s in enumerate(secs))
    secs_html = "\n".join(
        '<section class="sec" id="%s" aria-labelledby="%s-h"><div class="sec-tab" aria-hidden="true"><span class="secl">SECTION</span>'
        '<b>%02d</b><span class="tt">%s</span><span class="callno">No.%s</span></div>%s<div class="blocks">%s</div></section>'
        % (esc(s["id"]), esc(s["id"]), i + 1, esc(re.sub(r"[*`]", "", s["title"])), esc(call_no(issue, i)),
           sec_head(i, s, call_no(issue, i)).replace("<h2>", '<h2 id="%s-h">' % esc(s["id"])),
           render_blocks(s, cx)) for i, s in enumerate(secs))
    body = (
        HOME_BM % "../../" + '<div class="bar"><div class="bar-in"><span class="homebm-sp"></span>'
        '<span class="bar-title">스와이 · %s</span>'
        '<button type="button" class="bar-toc" id="tocBtn" aria-haspopup="dialog" aria-expanded="false" aria-controls="sheet">목차</button></div>%s</div>\n'
        '<dialog id="sheet" aria-label="목차"><div class="sheet-in"><div class="sheet-head"><h2>목차</h2>'
        '<button type="button" class="sheet-close" aria-label="닫기">×</button></div><ol>%s</ol></div></dialog>\n'
        '<main class="wrap">\n'
        '<header class="cover"><div class="links">'
        '<a class="btn" href="pc.html" data-view="pc">컴퓨터로 보기</a>'
        '<a class="btn" href="index.html" data-auto>자동으로 보기</a></div>'
        '%s%s<h1>%s</h1><div class="meta">%s · %s</div><p class="intro">%s</p></header>\n'
        '<nav class="toc" id="toc" aria-label="목차"><h2>목차</h2><ol>%s</ol></nav>\n%s\n'
        '<footer class="end"><h2>%s</h2><p>%s · 끝까지 읽어 줘서 쌩큐베리감사</p>%s<div class="upd">%s</div></footer>\n</main>'
        % (esc(d["label"]), ticker(issue), sheet_items, masthead(issue, site), stamp(issue), rich(d["theme"]), esc(d["label"]), cover_meta(issue),
           rich(d["intro"]), toc_items, secs_html, end_text(issue), esc(d["label"]),
           end_nav(issue, site, "phone", '<a class="btn grow" href="pc.html" data-view="pc">컴퓨터로 보기</a>'),
           fmt_updated(d.get("updated"))))
    return shell("스와이 · %s (폰판)" % d["label"], "phone", CSS_BASE + CSS_PHONE, body, JS_COMMON + JS_PHONE + JS_VIEW,
                 HEAD_PHONE + "\n" + article_head(issue), issue_og(issue, "phone.html"))


def card_link(issue, text, cls="stretch"):
    return '<a class="%s" href="%s/%s/index.html">%s</a>' % (cls, issue["kind"], issue["date"], text)


def issue_og(issue, page):
    d = issue["data"]
    kind = "일간" if issue["type"] == "daily" else "주간"
    return og_meta("%s · %s %s" % (voice(issue, "sign", "SwAI 도서관"), d["label"], kind), d["theme"],
                   "%s/%s/%s" % (issue["kind"], issue["date"], page))


def build_router(issue):
    d = issue["data"]
    body = (
        '<main style="max-width:480px;margin:20vh auto 0;padding:0 20px;text-align:center">'
        '<h1 style="font-size:1.25rem">스와이 · %s</h1>'
        '<p style="color:var(--muted)">알맞은 화면으로 가는 중…</p>'
        '<p>안 넘어가면 직접 골라 줘: <a href="phone.html">폰으로 보기</a> · <a href="pc.html">컴퓨터로 보기</a></p>'
        '<noscript><p><a href="phone.html">폰으로 보기</a> · <a href="pc.html">컴퓨터로 보기</a></p></noscript>'
        '</main>' % esc(d["label"]))
    head = DETECT_JS + "\ntry{location.replace((swaiPhone()?'phone.html':'pc.html')+location.hash);}catch(e){}"
    return shell("스와이 · %s" % d["label"], "router", CSS_BASE, body, "", head, issue_og(issue, ""))


WD_KO = "월화수목금토일"


def strip_marks(s):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", s)


def past_issues(site):
    """첫 화면 '지난 근황' 책장에 꽂을 호: 최신 일간(01 칸 몫)을 뺀 일간 + 주간, 최신순."""
    ds = list(site.days)[:-1] if site.days else []
    return sorted(ds + list(site.weeks), key=lambda i: i["date"], reverse=True)


def shelf_html(site):
    past = past_issues(site)
    if not past:
        return '<p class="empty">아직 지난 호 없음 · 내일부터 여기 책이 꽂힘</p>'
    books, rows = [], []
    for k, i in enumerate(past):
        d = i["data"]; day = dt.date.fromisoformat(i["date"]); wk = i["type"] == "weekly"
        tags = []
        for s in d["sections"]:
            if s["tag"] not in tags:
                tags.append(s["tag"])
        href = "%s/%s/index.html" % (i["kind"], i["date"])
        c = TAG_COLORS.get(tags[0], DEFAULT_TAG_COLOR) if tags else DEFAULT_TAG_COLOR
        bands = "".join('<i style="--tc:%s"></i>' % TAG_COLORS.get(x, DEFAULT_TAG_COLOR) for x in tags[:4])
        books.append(
            '<a class="sv-book%s" href="%s" aria-label="%s" style="--c:%s;--h:%dpx" data-label="%s" data-theme="%s" data-tags="%s" data-kind="%s">'
            '<span class="sv-bands">%s</span><b>%s</b><span class="sv-sp">%s</span><span class="sv-no">No.%s</span></a>'
            % (" wk" if wk else "", href, esc(("주간 " if wk else "") + d["label"] + " — " + strip_marks(d["theme"])), c,
               236 if wk else 196 + (k * 23) % 34, esc(d["label"]), esc(strip_marks(d["theme"])), esc(",".join(tags)),
               "주간" if wk else "일간", bands, "WEEKLY" if wk else "%02d.%02d" % (day.month, day.day),
               esc(d["label"] if wk else WD_KO[day.weekday()]), i["date"][5:].replace("-", "")))
        rows.append(
            '<li><a href="%s"><span class="sv-dt"><b>%s</b><small>%s</small></span><span class="sv-tx"><em class="%s">%s</em>%s'
            '<span class="sv-dots">%s</span></span><i class="sv-arr" aria-hidden="true">→</i></a></li>'
            % (href, esc(d["label"]) if wk else "%d/%d" % (day.month, day.day), "주간호" if wk else WD_KO[day.weekday()] + "요일",
               "w" if wk else "", "주간" if wk else "일간", rich(d["theme"]), "".join(dot_html(x) for x in tags)))
    ghosts = "".join('<span class="sv-book ghost" style="--h:%dpx" aria-hidden="true"><b>곧 입고</b></span>' % (190 + 17 * n % 30) for n in range(3))
    toc = ('<button type="button" class="sv-book sv-toc" aria-haspopup="dialog" aria-label="목차: 지난 호 전체 목록 열기">'
           '<span class="sv-drw" aria-hidden="true"></span><b>목차</b><small>전체 %d권</small></button>' % len(past))
    return (
        '<div class="sv"><div class="sv-hd"><p class="sv-how">옆으로 밀거나 책 위에서 휠 굴려서 고르기. 가운데 책 한 번 더 누르면 입장</p>'
        '<button class="sv-tocb" id="sv-tocb" type="button" aria-haspopup="dialog">☰ 목차</button></div>'
        '<div class="sv-wrap"><button class="sv-nav l" type="button" aria-label="이전 책">‹</button>'
        '<div class="sv-shelf" id="sv-shelf" tabindex="0" role="region" aria-label="지난 호 책장">%s%s%s</div>'
        '<button class="sv-nav r" type="button" aria-label="다음 책">›</button><div class="sv-plank" aria-hidden="true"></div></div>'
        '<p class="sv-hint"><span class="sv-mouse" aria-hidden="true"></span>책 위에서 휠 굴리면 옆으로 넘어감 · 끝까지 가면 페이지가 내려감</p>'
        '<div class="sv-pick" id="sv-pick"><span class="sv-k"></span><b class="sv-t"></b><p></p><a class="sv-go" href="#">펼쳐 보기 →</a></div>'
        '<p class="sr-only" id="sv-st" role="status" aria-live="polite"></p></div>'
        '<dialog class="sv-drawer" id="sv-drawer" aria-label="지난 호 목차"><div class="sv-dh"><h3>목차 · 지난 근황<small>최신순 · %d권</small></h3>'
        '<button class="sv-x" type="button" aria-label="닫기">×</button></div><ul>%s</ul></dialog>'
        % (toc, "".join(books), ghosts, len(past), "".join(rows)))


CSS_SHELF = r"""
.sv{border:1px solid var(--line);border-radius:20px;padding:16px 18px 18px;background:rgba(255,255,255,.025);position:relative;overflow:hidden}
.sv-hd{display:flex;align-items:center;justify-content:space-between;gap:12px}
.sv-how{color:var(--muted);font-size:.875rem;margin:0}
.sv-tocb{flex:none;display:inline-flex;align-items:center;gap:8px;border:1px solid var(--accent);color:var(--accent);background:rgba(198,255,61,.07);border-radius:999px;padding:9px 16px;font:inherit;font-weight:800;font-size:.875rem;cursor:pointer;touch-action:manipulation}
.sv-tocb:hover{background:rgba(198,255,61,.14)}
.sv-tocb:focus-visible,.sv-nav:focus-visible,.sv-book:focus-visible,.sv-go:focus-visible,.sv-drawer a:focus-visible,.sv-x:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.sv-wrap{position:relative}
.sv-shelf{display:flex;align-items:flex-end;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;padding:34px calc(50% - 32px) 0;scrollbar-width:none;overscroll-behavior-x:contain;touch-action:manipulation}
.sv-shelf::-webkit-scrollbar{display:none}
.sv-shelf:focus-visible{outline:2px solid var(--accent);outline-offset:4px;border-radius:8px}
.sv-plank{height:12px;margin:0 -18px;border-radius:3px;background:linear-gradient(180deg,#26203F,#15121F);box-shadow:0 0 0 1px rgba(139,124,255,.35),0 10px 30px -8px rgba(139,124,255,.55)}
.sv-book{flex:none;scroll-snap-align:center;width:64px;height:var(--h);border-radius:6px 6px 3px 3px;position:relative;text-decoration:none;color:var(--text);
 background:linear-gradient(90deg,rgba(255,255,255,.10),rgba(255,255,255,.02) 22%,rgba(0,0,0,.25) 90%),color-mix(in srgb,var(--c) 22%,#121218);
 border:1px solid color-mix(in srgb,var(--c) 55%,transparent);display:flex;flex-direction:column;align-items:center;padding:12px 0 10px;gap:8px;
 transition:translate .35s cubic-bezier(.2,1.3,.4,1),box-shadow .3s,border-color .3s}
.sv-book.wk{width:86px;border-radius:4px;background:linear-gradient(90deg,rgba(255,255,255,.14),rgba(255,255,255,.03) 18%,rgba(0,0,0,.3) 92%),#1C1A2C;border-color:var(--violet)}
.sv-bands{display:flex;flex-direction:column;gap:3px;width:100%;padding:0 8px}
.sv-bands i{display:block;height:3px;border-radius:2px;background:var(--tc);box-shadow:0 0 8px var(--tc)}
.sv-book b{font-family:var(--mono);font-size:.8rem;letter-spacing:.04em;writing-mode:vertical-rl;text-orientation:mixed}
.sv-sp{font-size:.75rem;color:#C9C9D6;writing-mode:vertical-rl;flex:1;overflow:hidden}
.sv-no{font-family:var(--mono);font-size:.55rem;color:var(--muted);writing-mode:vertical-rl}
.sv-book.on{translate:0 -22px;border-color:var(--c);box-shadow:0 0 0 1px var(--c),0 18px 40px -10px color-mix(in srgb,var(--c) 70%,transparent)}
.sv-book.wk.on{border-color:var(--violet);box-shadow:0 0 0 1px var(--violet),0 18px 40px -10px rgba(139,124,255,.7)}
.sv-book.ghost{background:repeating-linear-gradient(135deg,transparent 0 6px,rgba(255,255,255,.04) 6px 7px);border:1px dashed var(--line);color:var(--muted);scroll-snap-align:none}
.sv-book.ghost b{font-family:var(--font);font-size:.7rem}
.sv-book.sv-toc{--c:var(--accent);width:96px;height:132px;border-radius:8px;cursor:pointer;font:inherit;padding:12px 8px;gap:6px;justify-content:center;
 background:linear-gradient(180deg,#22252B,#15171C);border:1px solid var(--accent);color:var(--accent)}
.sv-drw{display:block;width:100%;height:30px;border:1px solid rgba(198,255,61,.55);border-radius:4px;position:relative}
.sv-drw::after{content:"";position:absolute;left:50%;top:50%;width:18px;height:5px;translate:-50% -50%;border-radius:3px;background:var(--accent);box-shadow:0 0 8px var(--accent)}
.sv-toc b{writing-mode:horizontal-tb;font-family:var(--font);font-size:.95rem;font-weight:900}
.sv-toc small{font-size:.65rem;color:var(--muted);letter-spacing:.02em}
.sv-nav{position:absolute;top:44%;width:40px;height:40px;border-radius:50%;border:1px solid var(--line);background:rgba(9,9,12,.7);backdrop-filter:blur(8px);color:var(--text);font-size:1.2rem;z-index:2;cursor:pointer;touch-action:manipulation}
.sv-nav:hover{border-color:var(--accent);color:var(--accent)}.sv-nav.l{left:0}.sv-nav.r{right:0}
.sv-pick{margin-top:16px;border:1px solid var(--line);border-radius:16px;padding:16px;background:rgba(9,9,12,.6);display:grid;gap:6px;min-height:132px}
.sv-k{font-family:var(--mono);font-size:.75rem;color:var(--accent);letter-spacing:.1em}
.sv-t{font-size:1.0625rem;line-height:1.45}.sv-pick p{margin:0;color:#C9C9D6;font-size:.9375rem;line-height:1.55}
.sv-go{justify-self:start;margin-top:6px;text-decoration:none;background:var(--accent);color:#0A0B05;font-weight:800;border-radius:999px;padding:8px 16px;font-size:.875rem;cursor:pointer}
.sv-hint{display:none;align-items:center;gap:8px;color:var(--muted);font-size:.8125rem;margin:10px 0 0}
.sv-mouse{width:14px;height:21px;border:1.5px solid currentColor;border-radius:8px;position:relative;flex:none}
.sv-mouse::after{content:"";position:absolute;left:50%;top:4px;width:2px;height:5px;translate:-50% 0;border-radius:2px;background:var(--accent)}
@media (hover:hover) and (pointer:fine){.sv-hint{display:flex}}
@media (max-width:560px){.sv-hd{flex-direction:column;align-items:flex-start}}
dialog.sv-drawer{position:fixed;inset:0 0 0 auto;margin:0;height:100dvh;max-height:none;width:min(420px,88vw);border:0;border-left:1px solid var(--line);padding:0;
 background:rgba(12,12,17,.985);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);color:var(--text)}
dialog.sv-drawer::backdrop{background:rgba(0,0,0,.55)}
@media (prefers-reduced-motion:no-preference){dialog.sv-drawer[open]{animation:sv-drw .42s cubic-bezier(.2,1,.3,1)}dialog.sv-drawer[open]::backdrop{animation:sv-fd .3s}}
@keyframes sv-drw{from{translate:100% 0}}@keyframes sv-fd{from{opacity:0}}
.sv-dh{display:flex;align-items:center;justify-content:space-between;padding:18px 18px 12px;border-bottom:1px solid var(--line);position:sticky;top:0;background:inherit;z-index:1}
.sv-dh h3{margin:0;font-size:1.125rem}.sv-dh small{display:block;color:var(--muted);font-weight:500;font-size:.8rem;margin-top:2px}
.sv-x{width:36px;height:36px;border-radius:50%;border:1px solid var(--line);background:none;color:var(--text);font-size:1.2rem;cursor:pointer}
.sv-drawer ul{list-style:none;margin:0;padding:8px 10px 30px}
.sv-drawer li a{display:grid;grid-template-columns:64px 1fr auto;gap:12px;align-items:center;padding:14px 10px;border-radius:14px;text-decoration:none;color:var(--text);border:1px solid transparent}
.sv-drawer li a:hover{border-color:var(--line);background:rgba(255,255,255,.04)}
.sv-drawer li a[aria-current]{border-color:rgba(198,255,61,.5);background:rgba(255,255,255,.04)}
.sv-dt b{display:block;font-family:var(--disp);font-size:1.15rem;line-height:1.1}.sv-dt small{color:var(--muted);font-size:.75rem}
.sv-tx{font-size:.9rem;line-height:1.45;display:grid;gap:5px}
.sv-tx em{font-style:normal;justify-self:start;font-family:var(--mono);font-size:.65rem;border:1px solid var(--accent);color:var(--accent);border-radius:6px;padding:0 6px}
.sv-tx em.w{border-color:var(--violet);color:var(--violet)}
.sv-dots{display:flex;gap:5px}.sv-arr{color:var(--muted);font-style:normal}
@media (prefers-reduced-motion:reduce){.sv-book{transition:none}}
"""

JS_SHELF = r"""
(function(){
var sh=document.getElementById('sv-shelf');if(!sh)return;
var items=[].slice.call(sh.querySelectorAll('.sv-book:not(.ghost)'));
var pk=document.getElementById('sv-pick'),st=document.getElementById('sv-st'),dw=document.getElementById('sv-drawer');
var rows=[].slice.call(dw.querySelectorAll('li a')),gob=pk.querySelector('.sv-go');
var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches,cur=-1,pending=null,settled=-1;
function isToc(b){return b.classList.contains('sv-toc');}
function nearest(){var r=sh.getBoundingClientRect(),cx=r.left+r.width/2,best=0,bd=1e9;
  items.forEach(function(b,k){var q=b.getBoundingClientRect(),d=Math.abs(q.left+q.width/2-cx);if(d<bd){bd=d;best=k;}});return best;}
function set(k){if(k===cur)return;cur=k;items.forEach(function(b,j){b.classList.toggle('on',j===k);});var b=items[k];
  if(isToc(b)){pk.querySelector('.sv-k').textContent='목차 · 전체 '+rows.length+'권';pk.querySelector('.sv-t').textContent='지난 근황 전체 목록';
    pk.querySelector('p').textContent='날짜순으로 쭉 보고 고르고 싶으면 여기. 누르면 옆에서 서랍이 나옴';gob.textContent='목차 열기 →';gob.dataset.toc='1';gob.setAttribute('href','#');}
  else{pk.querySelector('.sv-k').textContent=b.dataset.kind+' · '+b.dataset.label;pk.querySelector('.sv-t').textContent=b.dataset.theme;
    pk.querySelector('p').textContent='분야: '+b.dataset.tags.split(',').join(' · ');gob.textContent='펼쳐 보기 →';delete gob.dataset.toc;gob.href=b.getAttribute('href');}}
function go(k){k=Math.max(0,Math.min(items.length-1,k));pending=k;set(k);
  var r=sh.getBoundingClientRect(),q=items[k].getBoundingClientRect();
  sh.scrollBy({left:(q.left+q.width/2)-(r.left+r.width/2),behavior:reduce?'auto':'smooth'});}
function settle(){pending=null;var k=nearest();set(k);
  if(settled!==-1&&k!==settled){var b=items[k];st.textContent=isToc(b)?'목차':(b.dataset.kind+' '+b.dataset.label);}settled=k;}
var raf=0;sh.addEventListener('scroll',function(){if(pending!==null||raf)return;raf=requestAnimationFrame(function(){raf=0;set(nearest());});},{passive:true});
if('onscrollend' in window){sh.addEventListener('scrollend',settle);}else{var tm;sh.addEventListener('scroll',function(){clearTimeout(tm);tm=setTimeout(settle,90);},{passive:true});}
var acc=0,last=0;
sh.addEventListener('wheel',function(e){
  if(e.ctrlKey||Math.abs(e.deltaX)>Math.abs(e.deltaY))return;
  var dir=e.deltaY>0?1:-1,base=pending!==null?pending:cur,nx=base+dir;
  if(nx<0||nx>items.length-1){acc=0;return;}
  e.preventDefault();
  if(e.deltaMode===0){if(acc&&(acc>0)!==(dir>0))acc=0;acc+=e.deltaY;if(Math.abs(acc)<40)return;}
  acc=0;var now=performance.now();if(now-last<140)return;last=now;go(nx);
},{passive:false});
function openToc(){var b=items[cur],h=b&&!isToc(b)?b.getAttribute('href'):null;
  rows.forEach(function(a){if(a.getAttribute('href')===h)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current');});
  dw.showModal();var c=dw.querySelector('a[aria-current]');if(c)c.scrollIntoView({block:'nearest'});}
items.forEach(function(b,k){b.addEventListener('click',function(e){if(isToc(b)){e.preventDefault();openToc();return;}if(k!==cur){e.preventDefault();go(k);}});});
document.querySelector('.sv-nav.l').addEventListener('click',function(){go((pending!==null?pending:cur)-1);});
document.querySelector('.sv-nav.r').addEventListener('click',function(){go((pending!==null?pending:cur)+1);});
sh.addEventListener('keydown',function(e){if(e.target!==sh)return;if(e.key==='ArrowRight'){e.preventDefault();go(cur+1);}else if(e.key==='ArrowLeft'){e.preventDefault();go(cur-1);}});
document.getElementById('sv-tocb').addEventListener('click',openToc);
gob.addEventListener('click',function(e){if(this.dataset.toc){e.preventDefault();openToc();}});
dw.querySelector('.sv-x').addEventListener('click',function(){dw.close();});
dw.addEventListener('click',function(e){if(e.target===dw)dw.close();});
var i0=items.length>1?1:0,r0=sh.getBoundingClientRect(),q0=items[i0].getBoundingClientRect();
sh.scrollLeft+=(q0.left+q0.width/2)-(r0.left+r0.width/2);set(i0);settled=i0;
})();
"""


# 첫 화면 오른쪽 위 설정: 배경 움직임 스위치 + '클래식' 체크(체크하면 기억해서 다음에도 클래식으로 열림)
VCTL_CSS = r"""
.vctl{position:fixed;z-index:40;top:max(10px,env(safe-area-inset-top));right:max(10px,env(safe-area-inset-right));display:flex;align-items:center;gap:2px;padding:3px 4px 3px 12px;
  border:1px solid rgba(255,255,255,.12);border-radius:999px;background:rgba(12,12,17,.9);box-shadow:0 10px 30px -12px rgba(0,0,0,.8);font-size:.75rem;line-height:1}
.vctl .mswitch{display:flex;align-items:center;gap:8px;width:auto;min-height:38px;padding:0 8px 0 0;background:none;border:0;color:var(--text);font:inherit;font-weight:700;cursor:pointer}
.vctl .sw-t{position:relative;flex:none;width:36px;height:22px;border-radius:999px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.14);transition:background .25s,box-shadow .25s}
.vctl .sw-t i{position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#E8E8EE;transition:translate .3s cubic-bezier(.3,1.5,.5,1),background .25s}
.vctl .mswitch[aria-checked=true] .sw-t{background:var(--accent);border-color:var(--accent);box-shadow:0 0 14px -4px rgba(198,255,61,.8)}
.vctl .mswitch[aria-checked=true] .sw-t i{translate:14px 0;background:#0A0B05}
.vctl label{display:flex;align-items:center;gap:7px;min-height:38px;padding:0 10px;border-left:1px solid rgba(255,255,255,.12);color:var(--text);font-weight:700;cursor:pointer;-webkit-user-select:none;user-select:none}
.vctl input{width:16px;height:16px;margin:0;accent-color:#C6FF3D;cursor:pointer}
.vctl .mswitch:focus-visible,.vctl input:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:8px}
@media (prefers-reduced-motion:reduce){.vctl .mswitch{display:none}.vctl label{border-left:0}}
@media (max-width:440px){.vctl{padding-left:10px}.vctl label{padding:0 7px;gap:5px}.vctl .vlg{display:none}}
/* 클래식: 폰 위쪽 메뉴 띠와 안 겹치게 첫 화면 맨 위에만 (스크롤하면 같이 올라감) */
.vctl.abs{position:absolute}
"""


def vctl_html(classic):
    """classic=True 면 클래식 화면용(체크된 상태, 풀면 3D 도서관으로)."""
    return ('<div class="vctl%s" role="group" aria-label="화면 설정">' % (" abs" if classic else "") +
            '<button type="button" class="mswitch" role="switch" aria-checked="true" title="배경 움직임 켜기/끄기">'
            '<span class="sw-l">움직임</span><span class="sw-t" aria-hidden="true"><i></i></span></button>'
            '<label title="체크하면 다음에도 클래식 화면으로 열림"><input type="checkbox" id="vclassic"%s> 클래식</label>'
            '<label title="체크하면 다음에도 엑셀 장표 모양(글만)으로 열림"><input type="checkbox" id="vwork"> 회사<span class="vlg"> 모드</span></label></div>'
            % (" checked" if classic else ""))


VCTL_JS = r"""
(function(){
var c=document.getElementById('vclassic');if(!c)return;var d=c.defaultChecked;
c.addEventListener('change',function(){
  try{if(c.checked)localStorage.setItem('swai.classic','1');else localStorage.removeItem('swai.classic');}catch(e){}
  location.href=c.checked?'classic.html':'./?3d';
});
addEventListener('pageshow',function(){c.checked=d;w&&(w.checked=false);});
var w=document.getElementById('vwork');
w&&w.addEventListener('change',function(){if(!w.checked)return;
  try{localStorage.setItem('swai.work','1');}catch(e){}
  location.href='work/';
});
})();
"""
# 3D 첫 화면 맨 앞: 클래식을 골라 뒀으면 바로 클래식으로 ('?3d' 로 들어오면 그대로 3D)
CLASSIC_REDIRECT = ("<script>try{if(!/[?&]3d\\b/.test(location.search)){if(localStorage.getItem('swai.work')==='1')location.replace('work/');"
                    "else if(localStorage.getItem('swai.classic')==='1')location.replace('classic.html'+location.hash);}}catch(e){}</script>")


def hero_sign(site):
    """첫 화면 큰 제목: 오늘 일간의 voice.sign. 없으면 기본 문구. 끝 낱말은 라임 강조."""
    s = voice(site.days[-1], "sign", "") if site.days else ""
    if not s:
        return 'AI판 소식,<br><em class="shine">다 여기 꽂혀 있음</em>'
    w = s.rsplit(" ", 1)
    return esc(w[0]) + ' <em class="shine">%s</em>' % esc(w[1]) if len(w) == 2 else '<em class="shine">%s</em>' % esc(s)


def build_index(site):
    SW = ('<button type="button" class="mswitch" role="switch" aria-checked="true">'
          '<span class="sw-l">배경 움직임</span><span class="sw-t" aria-hidden="true"><i></i></span></button>')
    secs = []
    # 01 오늘
    if site.days:
        t = site.days[-1]
        d = t["data"]
        lis = "".join("<li>%s<span>%s</span></li>" % (dot_html(s["tag"]), rich(s["title"])) for s in d["sections"])
        today = ('<div class="cardx today"><div class="lab">%s · %s 소식</div>%s<ul class="mini">%s</ul></div>'
                 % (esc(d["label"]), esc(d["covers"]), card_link(t, rich(d["theme"])), lis))
    else:
        today = '<p class="empty">아직 올라온 일간 없음</p>'
    secs.append('<section class="blk" id="today" aria-labelledby="h-today"><h2 class="sh" id="h-today"><span class="n">01</span>오늘 뭐 터짐</h2>%s</section>' % today)
    # 02 지난 근황: 가로 책장(휠로 넘김) + 맨 앞 목차 → 옆 서랍 목록
    secs.append('<section class="blk" id="daily" aria-labelledby="h-daily"><h2 class="sh" id="h-daily"><span class="n">02</span>지난 근황</h2>%s</section>' % shelf_html(site))
    # 03 GitHub
    gh = gh_index_card(site.gh) if site.gh else '<p class="empty">%s</p>' % esc(GH_EMPTY)
    secs.append('<section class="blk" id="github" aria-labelledby="h-github"><h2 class="sh" id="h-github"><span class="n">03</span>깃허브 떡상 AI</h2>%s</section>' % gh)
    # 04 주간
    wk = []
    for k, w in enumerate(reversed(site.weeks)):
        d = w["data"]
        lis = "".join("<li>%s<span>%s</span></li>" % (dot_html(s["tag"]), rich(s["title"])) for s in d["sections"])
        badge = '<span class="badge">NEW</span>' if k == 0 else ""
        wk.append('<div class="cardx wk"><div class="top"><span class="tag" style="--tc:#8B7CFF"><i></i>%s</span>%s</div>'
                  '%s<div class="cov">%s</div><ul class="mini">%s</ul></div>'
                  % (esc(d["label"]), badge, card_link(w, rich(d["theme"])), esc(d["covers"]), lis))
    weekly = ('<div class="wkgrid">%s</div>' % "".join(wk)) if wk else '<p class="empty">아직 올라온 한 주 결산 없음</p>'
    secs.append('<section class="blk" id="weekly" aria-labelledby="h-weekly"><h2 class="sh" id="h-weekly"><span class="n">04</span>한 주 결산</h2>%s</section>' % weekly)

    def nav_item(sid, n, long_, short, count=None):
        c = '<span class="c">%d</span>' % count if count else ""
        return ('<li><a href="#%s"><span class="n">%s</span><span class="t-long">%s</span><span class="t-short">%s</span>%s</a></li>'
                % (sid, n, long_, short, c))
    nav = ('<nav class="snav" aria-label="바로가기">'
           '<a class="snav-logo" href="#today"><span class="lg-dot" aria-hidden="true"></span><span>Sw<b>AI</b></span></a><ul>'
           + nav_item("today", "01", "오늘 뭐 터짐", "오늘")
           + nav_item("daily", "02", "지난 근황", "지난 근황", len(past_issues(site)))
           + nav_item("github", "03", "깃허브 떡상 AI", "깃허브")
           + nav_item("weekly", "04", "한 주 결산", "주간", len(site.weeks))
           + '</ul><div class="snav-set"><p class="snav-upd">매일 아침 7시, 따끈하게 올라옴</p></div></nav>')
    body = (vctl_html(True) + '<section class="zoom" aria-labelledby="zt"><div class="zstage"><div class="zring" aria-hidden="true"></div><div class="zcopy">'
            '<div class="logo"><span class="lg-dot" aria-hidden="true"></span><span>Sw<b>AI</b></span></div>'
            '<h1 id="zt">%%s</h1>'
            '<p>밤새 터진 거 대신 다 봐 둠. 아침 7시에 요약.txt로 던져 줌</p>'
            '<a class="btn primary zgo" href="#today">오늘 근황 레츠고 ↓</a></div>'
            '<div class="zhint" aria-hidden="true"><span></span>내리면 시작함</div></div></section>'
            '<div class="shell" id="main">%s<main class="smain">%s'
            '<p class="foot-note">홈 화면에 박제해 두면 아침마다 알아서 와 있음 ☕</p></main></div>'
            % (nav, "\n".join(secs)))
    body = body.replace('<h1 id="zt">%s</h1>', '<h1 id="zt">%s</h1>' % hero_sign(site), 1)
    return shell("스와이 · AI판 근황 요약.txt", "index", CSS_BASE + CSS_INDEX + CSS_SHELF + VCTL_CSS, body,
                 DETECT_JS + JS_INDEX + JS_SHELF + VCTL_JS, "", og_meta("SwAI 도서관 · 클래식", "", "classic.html"))


# ----------------------------------------------------------------------------
# GitHub 인기 AI 저장소 (github/rank.json + github/repos.json)
# ----------------------------------------------------------------------------
GH_TABS = (("daily", "오늘"), ("weekly", "이번 주"), ("monthly", "최근 30일"), ("months", "월별 기록"))
GH_BASIS = {"daily": "GitHub Trending 일간", "weekly": "GitHub Trending 주간",
            "monthly": "GitHub Trending 월간 (최근 30일)"}
GH_NOTE = "별 수는 GitHub Trending 표기 그대로임. 설치 전에 저장소 라이선스랑 보안 안내는 꼭 확인하기."
GH_EMPTY = "이번엔 AI 관련 저장소 없음"
GH_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
GH_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
GH_MAX_ITEMS = 10


def _read_json(path, errors):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as ex:
        errors.append("%s :: (json 문법) : %d행 %d열 - %s" % (path, ex.lineno, ex.colno, ex.msg))
    except UnicodeDecodeError as ex:
        errors.append("%s :: (인코딩) : UTF-8 이 아닙니다 (%s)" % (path, ex))
    return None


def _is_date(v):
    if not isinstance(v, str):
        return False
    try:
        dt.date.fromisoformat(v)
        return bool(re.match(r"^\d{4}-\d{2}-\d{2}$", v))
    except ValueError:
        return False


def _gh_items(e, items, field, repos):
    if not isinstance(items, list):
        e.add(field, "목록이어야 합니다")
        return
    if len(items) > GH_MAX_ITEMS:
        e.add(field, "항목은 최대 %d개입니다 (현재 %d개)" % (GH_MAX_ITEMS, len(items)))
    for i, it in enumerate(items):
        f = "%s[%d]" % (field, i)
        if not isinstance(it, dict):
            e.add(f, "객체여야 합니다")
            continue
        if not is_str(it.get("value")):
            e.add(f + ".value", "비어 있지 않은 문자열이어야 합니다 (예: \"1,234★\")")
        name = it.get("name")
        if not isinstance(name, str) or not GH_NAME_RE.match(name):
            e.add(f + ".name", "owner/repo 형식이어야 합니다: %r" % (name,))
            continue
        if repos is None:
            continue
        r = repos.get(name)
        if not isinstance(r, dict):
            e.add(f + ".name", "repos.json 에 설명이 없습니다: %s" % name)
            continue
        for k in ("body", "prompt"):
            if not is_str(r.get(k)):
                e.add(f + ".name", "repos.json[%s].%s 가 비어 있거나 문자열이 아닙니다" % (name, k))


def _gh_list(e, data, key, repos):
    sec = data.get(key)
    if not isinstance(sec, dict):
        e.add(key, "필수 객체가 없습니다 ({as_of, items})")
        return
    if not _is_date(sec.get("as_of")):
        e.add(key + ".as_of", "YYYY-MM-DD 형식이어야 합니다: %r" % (sec.get("as_of"),))
    _gh_items(e, sec.get("items"), key + ".items", repos)


def validate_github(rank_path, rank, repos_path, repos):
    e = Errs(rank_path)
    if repos is not None and not isinstance(repos, dict):
        e.path = repos_path
        e.add("(최상위)", "객체여야 합니다")
        e.path = rank_path
        repos = None
    if not isinstance(rank, dict):
        e.add("(최상위)", "객체여야 합니다")
        return e
    if not _is_date(rank.get("updated")):
        e.add("updated", "YYYY-MM-DD 형식이어야 합니다: %r" % (rank.get("updated"),))
    for key in ("daily", "weekly", "monthly"):
        _gh_list(e, rank, key, repos)
    months = rank.get("months")
    if not isinstance(months, list):
        e.add("months", "목록이어야 합니다 (비어 있어도 됩니다)")
        return e
    seen = set()
    for i, m in enumerate(months):
        f = "months[%d]" % i
        if not isinstance(m, dict):
            e.add(f, "객체여야 합니다")
            continue
        mo = m.get("month")
        if not isinstance(mo, str) or not GH_MONTH_RE.match(mo):
            e.add(f + ".month", "YYYY-MM 형식이어야 합니다: %r" % (mo,))
        elif mo in seen:
            e.add(f + ".month", "중복된 달: %r" % mo)
        else:
            seen.add(mo)
        if not is_str(m.get("basis")):
            e.add(f + ".basis", "비어 있지 않은 문자열이어야 합니다")
        src = m.get("source")
        if src is not None and (not isinstance(src, str) or not re.match(r"^https?://", src.strip())):
            e.add(f + ".source", "http:// 또는 https:// 로 시작해야 합니다: %r" % (src,))
        _gh_items(e, m.get("items"), f + ".items", repos)
    return e


def load_github(root):
    """(data or None, errors). github/rank.json 이 없으면 (None, []) — 조용히 건너뜀."""
    gdir = root / "github"
    rp, pp = gdir / "rank.json", gdir / "repos.json"
    if not rp.is_file():
        return None, []
    errors = []
    rank = _read_json(rp, errors)
    repos = {}
    if pp.is_file():
        repos = _read_json(pp, errors)
    else:
        errors.append("%s :: (파일) : repos.json 이 없습니다" % pp)
        repos = None
    if rank is None or (repos is None and pp.is_file()):
        return None, errors
    e = validate_github(rp, rank, pp, repos)
    errors.extend(e.items)
    if errors:
        return None, errors
    return {"rank": rank, "repos": repos, "dir": gdir}, []


def gh_items(items, repos):
    return [{"name": it["name"], "value": it["value"], "body": repos[it["name"]]["body"],
             "prompt": repos[it["name"]]["prompt"], "url": "https://github.com/" + it["name"]} for it in items]


def gh_rank_html(items, repos, cx):
    if not items:
        return '<p class="empty">%s</p>' % esc(GH_EMPTY)
    return render_block({"type": "rank", "items": gh_items(items, repos)}, cx)


def first_sentence(s):
    s = " ".join(str(s).split())
    return re.split(r"(?<=[.!?])\s+", s, maxsplit=1)[0]


def gh_months(gh):
    return sorted(gh["rank"]["months"], key=lambda m: m["month"], reverse=True)[:3]


def gh_basis_line(key, sec):
    return '<p class="gh-basis">기준: %s, %s</p>' % (esc(GH_BASIS[key]), esc(sec["as_of"]))


def gh_side(items, repos):
    top = items[:3]
    if not top:
        return ""
    lis = "".join('<li><b>%s</b><span>%s</span></li>'
                  % (esc(it["name"]).replace("/", "/<wbr>"), rich(first_sentence(repos[it["name"]]["body"])))
                  for it in top)
    return '<aside class="gh-side"><h3>처음이면 이거부터</h3><p class="gh-sub">맨 위 세 개만 찍먹해 봐도 충분함</p><ol>%s</ol></aside>' % lis


def gh_month_block(m, repos, cx):
    mo = int(m["month"][5:])
    src = ""
    if m.get("source"):
        src = ' <a href="%s" target="_blank" rel="noopener noreferrer">저장본 보기 ↗</a>' % esc(m["source"].strip())
    return ('<section class="gh-month" aria-label="%d월 TOP 10"><h3>%d월 TOP 10</h3>'
            '<p class="gh-basis">기준: %s%s</p>%s</section>'
            % (mo, mo, esc(m["basis"]), src, gh_rank_html(m["items"], repos, cx)))


def gh_panels(gh, mode):
    rank, repos, cx = gh["rank"], gh["repos"], Ctx()
    out = []
    for n, (key, label) in enumerate(GH_TABS):
        head = ('<div role="tabpanel" class="gh-panel" id="panel-%s" aria-labelledby="tab-%s"%s>'
                % (key, key, "" if n == 0 else " hidden"))
        if key == "months":
            ms = gh_months(gh)
            if ms:
                inner = '<div class="gh-months compact">%s</div>' % "".join(gh_month_block(m, repos, cx) for m in ms)
            else:
                inner = '<p class="empty">아직 월별 기록 없음</p>'
        else:
            sec = rank[key]
            lst = gh_basis_line(key, sec) + '<div class="compact">%s</div>' % gh_rank_html(sec["items"], repos, cx) \
                if mode == "phone" else gh_basis_line(key, sec) + gh_rank_html(sec["items"], repos, cx)
            if mode == "pc":
                inner = '<div class="gh-split"><div class="gh-list">%s</div>%s</div>' % (lst, gh_side(sec["items"], repos))
            else:
                inner = lst
        out.append(head + inner + '<p class="gh-note" role="note">%s</p></div>' % esc(GH_NOTE))
    return "\n".join(out)


def gh_tabs_html():
    return "".join(
        '<button type="button" class="gtab" role="tab" id="tab-%s" data-key="%s" aria-controls="panel-%s" '
        'aria-selected="%s" tabindex="%d">%s</button>'
        % (k, k, k, "true" if i == 0 else "false", 0 if i == 0 else -1, esc(lbl)) for i, (k, lbl) in enumerate(GH_TABS))


CSS_GH = r"""
.gtab{font-weight:700;color:var(--muted);background:none;border:0}
.gtab[aria-selected=true]{color:var(--accent)}
.gh-panel[hidden]{display:none}
.gh-basis{color:var(--muted);font-size:.9375rem;margin-bottom:12px}
.gh-note{color:var(--muted);font-size:.875rem;margin-top:18px;padding-top:12px;border-top:1px solid var(--line)}
.empty{color:var(--muted);padding:18px;border:1px dashed var(--line);border-radius:var(--r)}
.compact details.rk summary{grid-template-columns:1.6rem 1fr auto;grid-template-areas:"no nm val" "bar bar bar";padding-right:40px}
.compact .rk .no{grid-area:no}.compact .rk .nm{grid-area:nm;min-width:0}.compact .rk .val{grid-area:val}.compact .rk .bw{grid-area:bar}
.gh-month h3{font-size:1.25rem;margin-bottom:2px}
.gh-month .gh-basis a{white-space:nowrap}
"""

CSS_GH_PC = r"""
.gtop{display:flex;align-items:center;gap:12px;flex-wrap:wrap;max-width:1200px;margin:0 auto;padding:20px 24px 0}
.gtop .gback{text-decoration:none;font-weight:600;padding:6px 14px;border:1px solid var(--line);border-radius:999px;background:var(--surface)}
.gtop .gback:hover{border-color:var(--accent)}
.gtop .sw{margin-left:auto;display:flex;gap:8px}
.gtop .sw a{text-decoration:none;font-weight:600;font-size:.9375rem;padding:6px 12px;border-radius:999px;border:1px solid var(--line);background:var(--surface)}
.gtop .sw a:hover{border-color:var(--accent)}
.gpage{max-width:1200px;margin:0 auto;padding:0 24px 56px}
.ghead{padding:20px 0 16px}
.ghead h1{font-size:2.25rem;letter-spacing:-.02em;line-height:1.25}
.ghead p{color:var(--muted);margin-top:4px}
.gtabs{display:flex;gap:4px;border-bottom:1px solid var(--line);margin-bottom:22px}
.gtab{min-height:48px;padding:0 22px;font-size:1.0625rem;border-bottom:3px solid transparent;margin-bottom:-1px}
.gtab:hover{color:var(--text)}
.gtab[aria-selected=true]{border-bottom-color:var(--accent)}
.gh-split{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:28px;align-items:start}
.gh-side{position:sticky;top:20px;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:18px 20px}
.gh-side h3{font-size:1.125rem}
.gh-sub{color:var(--muted);font-size:.875rem;margin:2px 0 10px}
.gh-side ol{list-style:none;display:flex;flex-direction:column;gap:12px}
.gh-side li{display:flex;flex-direction:column;gap:2px}
.gh-side li b{color:var(--accent);overflow-wrap:anywhere}
.gh-side li span{color:var(--muted);font-size:.9375rem}
.gh-months{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;align-items:start}
@media (max-width:900px){.gh-split,.gh-months{grid-template-columns:1fr}.gh-side{position:static}}
"""

CSS_GH_PHONE = r"""
.gwrap{max-width:680px;margin:0 auto;padding:0 16px 56px}
.gbar{display:flex;align-items:center;gap:4px;min-height:52px;padding:0 4px}
.gbar a.gback{width:44px;height:44px;display:grid;place-items:center;text-decoration:none;font-size:1.5rem;color:var(--text);border-radius:50%}
.gbar .ttl{flex:1;font-weight:800}
.ghead{padding:6px 0 14px}
.ghead h1{font-size:1.625rem;line-height:1.3;letter-spacing:-.02em}
.ghead p{color:var(--muted);font-size:.9375rem}
.gsw{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.gtabs{position:sticky;top:0;z-index:20;display:grid;grid-template-columns:repeat(4,1fr);gap:4px;padding:6px;margin:0 -8px 16px;background:var(--surface);border:1px solid var(--line);border-radius:14px}
.gtab{min-height:44px;padding:0 2px;border-radius:10px;font-size:.9375rem;white-space:nowrap}
.gtab[aria-selected=true]{background:var(--accent);color:var(--on-accent)}
.gh-months{display:flex;flex-direction:column;gap:28px}
.copy{min-height:44px;min-width:76px}
.ph{padding:6px 6px 6px 16px}
summary{min-height:48px}
"""

JS_GH = r"""
(function(){
function qa(s){return Array.prototype.slice.call(document.querySelectorAll(s));}
var tabs=qa('.gtab'),panels=qa('.gh-panel'),keys=tabs.map(function(t){return t.getAttribute('data-key');});
function sel(i,focus,keep){
  tabs.forEach(function(t,k){var on=k===i;t.setAttribute('aria-selected',on?'true':'false');t.tabIndex=on?0:-1;panels[k].hidden=!on;});
  if(focus)tabs[i].focus();
  if(!keep){try{history.replaceState(null,'','#'+keys[i]);}catch(e){location.hash='#'+keys[i];}}
}
function fromHash(){var i=keys.indexOf((location.hash||'').slice(1));return i<0?0:i;}
tabs.forEach(function(t,k){
  t.addEventListener('click',function(){sel(k,false,false);});
  t.addEventListener('keydown',function(e){
    var n=k,L=tabs.length;
    if(e.key==='ArrowRight')n=(k+1)%L;else if(e.key==='ArrowLeft')n=(k-1+L)%L;
    else if(e.key==='Home')n=0;else if(e.key==='End')n=L-1;else return;
    e.preventDefault();sel(n,true,false);
  });
});
window.addEventListener('hashchange',function(){sel(fromHash(),false,true);});
sel(fromHash(),false,true);
})();
"""


def build_gh_pc(gh):
    body = (
        HOME_BM % "../" + '<div class="gtop"><span class="homebm-sp"></span>'
        '<span class="sw"><a href="phone.html" data-view="phone">폰 화면으로 보기</a>'
        '<a href="index.html" data-auto>자동으로 보기</a></span></div>\n'
        '<main class="gpage"><header class="ghead"><h1>요즘 깃허브에서 떡상한 AI</h1><p>%s 업데이트</p></header>\n'
        '<div class="gtabs" role="tablist" aria-label="순위 기간">%s</div>\n%s</main>'
        % (esc(gh["rank"]["updated"]), gh_tabs_html(), gh_panels(gh, "pc")))
    return shell("스와이 · 깃허브 떡상 AI (컴퓨터판)", "pc ghpc", CSS_BASE + CSS_GH + CSS_GH_PC, body,
                 JS_COMMON + JS_GH + JS_VIEW, HEAD_PC, og_meta("요즘 깃허브에서 떡상한 AI · SwAI 도서관", "오늘·이번 주·30일 동안 별 많이 받은 AI 저장소 순위. 뭐 하는 건지랑 설치 프롬프트까지", "github/"))


def build_gh_phone(gh):
    body = (
        HOME_BM % "../" + '<div class="gwrap"><div class="gbar"><span class="homebm-sp"></span>'
        '<span class="ttl">스와이 · 깃허브</span></div>\n'
        '<header class="ghead"><h1>요즘 깃허브에서 떡상한 AI</h1><p>%s 업데이트</p></header>\n'
        '<div class="gsw">'
        '<a class="btn" href="pc.html" data-view="pc">PC 화면으로 보기</a>'
        '<a class="btn" href="index.html" data-auto>자동으로 보기</a></div>\n'
        '<div class="gtabs" role="tablist" aria-label="순위 기간">%s</div>\n<main>%s</main></div>'
        % (esc(gh["rank"]["updated"]), gh_tabs_html(), gh_panels(gh, "phone")))
    return shell("스와이 · 깃허브 떡상 AI (폰판)", "phone ghphone", CSS_BASE + CSS_GH + CSS_GH_PHONE, body,
                 JS_COMMON + JS_GH + JS_VIEW, HEAD_PHONE, og_meta("요즘 깃허브에서 떡상한 AI · SwAI 도서관", "오늘·이번 주·30일 동안 별 많이 받은 AI 저장소 순위. 뭐 하는 건지랑 설치 프롬프트까지", "github/"))


def build_gh_router():
    body = (
        '<main style="max-width:480px;margin:20vh auto 0;padding:0 20px;text-align:center">'
        '<h1 style="font-size:1.25rem">스와이 · 깃허브 떡상 AI</h1>'
        '<p style="color:var(--muted)">알맞은 화면으로 가는 중…</p>'
        '<p>안 넘어가면 직접 골라 줘: <a href="phone.html">폰으로 보기</a> · <a href="pc.html">컴퓨터로 보기</a></p>'
        '<noscript><p><a href="phone.html">폰으로 보기</a> · <a href="pc.html">컴퓨터로 보기</a></p></noscript>'
        '</main>')
    head = DETECT_JS + "\ntry{location.replace((swaiPhone()?'phone.html':'pc.html')+location.hash);}catch(e){}"
    return shell("스와이 · 깃허브 떡상 AI", "router", CSS_BASE, body, "", head, og_meta("요즘 깃허브에서 떡상한 AI · SwAI 도서관", "오늘·이번 주·30일 동안 별 많이 받은 AI 저장소 순위. 뭐 하는 건지랑 설치 프롬프트까지", "github/"))


def gh_index_card(gh):
    items = gh["rank"]["daily"]["items"][:3]
    if items:
        lis = "".join("<li><b>%s</b><span>%s</span></li>" % (esc(it["name"]), esc(it["value"])) for it in items)
        mini = '<ul class="mini ghmini">%s</ul>' % lis
    else:
        mini = '<p class="empty">%s</p>' % esc(GH_EMPTY)
    return ('<div class="cardx gh"><div class="lab">깃허브에서 지금 떡상 중 · 오늘 TOP 3</div>%s'
            '<a class="stretch ghgo" href="github/index.html">순위 전체 구경 ㄱㄱ →</a></div>' % mini)


def build_404():
    """없는 주소용. 이 파일이 있으면 Cloudflare Pages가 엉뚱한 주소에 첫 화면을 대신 보여 주지 않는다.
    어느 주소에서든 열리므로 링크는 사이트 루트 기준(/)으로, GitHub Pages 예비 주소면 /swainews 를 붙인다."""
    body = ('<main style="max-width:520px;margin:18vh auto 0;padding:0 20px;text-align:center">'
            '<p style="font-family:var(--disp);letter-spacing:.1em;color:var(--accent);margin:0 0 10px">404 · 없는 페이지</p>'
            '<h1 style="font-size:clamp(1.5rem,5vw,2.25rem);margin:0 0 12px">여긴 아무것도 안 꽂혀 있음 📭</h1>'
            '<p style="color:var(--muted);margin:0 0 24px">주소가 한 글자 틀렸을 수도 있음. 아래에서 골라 가기</p>'
            '<p style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap">'
            '<a class="btn primary" data-root href="/">첫 화면으로</a>'
            '<a class="btn" data-root href="/classic.html">🗂 클래식 첫 화면</a></p></main>')
    js = ("(function(){var pre=/github\\.io$/.test(location.hostname)?'/swainews':'';"
          "Array.prototype.forEach.call(document.querySelectorAll('a[data-root]'),function(a){a.setAttribute('href',pre+a.getAttribute('href'));});})();")
    return shell("스와이 · 없는 페이지", "router", CSS_BASE, body, js)


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="AI 현황 사이트 생성")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent), help="사이트 루트 (기본: build.py 위치)")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if not root.is_dir():
        print("오류: 루트 폴더가 없습니다: %s" % root, file=sys.stderr)
        return 1
    issues, errors = load_issues(root)
    gh, gerrs = load_github(root)
    errors.extend(gerrs)
    for w in WARNINGS:
        print("경고: " + w, file=sys.stderr)
    if errors:
        print("오류 %d건:" % len(errors), file=sys.stderr)
        for m in errors:
            print("  - " + m, file=sys.stderr)
        return 1
    site = Site(issues, gh)
    for it in issues:
        write(it["dir"] / "pc.html", build_pc(it, site))
        write(it["dir"] / "phone.html", build_phone(it, site))
        write(it["dir"] / "index.html", build_router(it))
    if gh:
        gd = gh["dir"]
        write(gd / "pc.html", build_gh_pc(gh))
        write(gd / "phone.html", build_gh_phone(gh))
        write(gd / "index.html", build_gh_router())
    # 첫 화면 = 3D 도서관(library3d.py + lab/library3d.js). 예전 네온 첫 화면은 classic.html 로 유지.
    # 3D 첫 화면 생성이 실패하면 네온 첫 화면을 index.html 로 써서 사이트가 비지 않게 함
    classic = build_index(site)
    write(root / "classic.html", classic)
    try:
        import library3d
        write(root / "index.html", library3d.build_library(sys.modules[__name__], site, home=True))
    except Exception as ex:  # noqa: BLE001
        print("경고: 3D 첫 화면 생성 실패 → 클래식 첫 화면 사용: %s" % ex, file=sys.stderr)
        write(root / "index.html", classic)
    (root / "lab").mkdir(exist_ok=True)
    write(root / "lab" / "library.html",  # 예전 시험 주소는 첫 화면으로 보냄
          '<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><title>스와이</title>'
          '<meta http-equiv="refresh" content="0; url=../"><link rel="canonical" href="../">'
          '<p><a href="../">스와이 첫 화면으로 →</a></p></html>\n')
    write(root / "404.html", build_404())
    try:  # 회사 모드(엑셀 장표 모양, 글만) → work/
        import work
        work.build_work(sys.modules[__name__], site, root)
    except Exception as ex:  # noqa: BLE001
        print("경고: 회사 모드 생성 실패: %s" % ex, file=sys.stderr)
    print("완료: 일간 %d개, 주간 %d개%s -> %s" % (len(site.days), len(site.weeks),
                                          ", GitHub 순위 페이지" if gh else "", root))
    return 0


if __name__ == "__main__":
    sys.exit(main())
