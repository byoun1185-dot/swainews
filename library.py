"""도서관 첫 화면 시안 → lab/library.html

build.py 가 만든 Site 와 build 모듈(B)을 받아 HTML 한 장을 돌려준다.
장면: 정문(스크롤로 문 열고 입장) → 1F 사서 데스크(로봇 사서, 일간/주간 고르기)
      → 2F 인기 대출 게시판(깃허브 떡상) → 3F 서가(지난 호 책장 + 목차 서랍).
실패해도 매일 빌드를 막지 않도록 build.py 쪽에서 try 로 감싸 부른다.
"""
import re

P = "../"  # lab/ 아래에 놓이므로 사이트 루트로 한 칸 올라감


def _up(html_text):
    return re.sub(r'href="(days|weeks|github)/', r'href="%s\1/' % P, html_text)


def _first_sentence(s):
    return re.split(r"(?<=[.!?。])\s+|(?<=임\.)\s*|(?<=음\.)\s*", s.strip(), maxsplit=1)[0]


FACADE_SVG = """<svg class="lb-fsvg" viewBox="0 0 400 480" aria-hidden="true" focusable="false">
<g class="v"><path d="M0 452H400"/><path d="M40 428H360"/><path d="M112 452H288M122 440H278M132 428H268" class="a"/>
<path d="M30 150L200 70L370 150Z"/><rect x="40" y="150" width="320" height="12" rx="2"/>
<rect x="56" y="162" width="22" height="8" rx="2"/><rect x="60" y="170" width="14" height="258" rx="2"/>
<rect x="96" y="162" width="22" height="8" rx="2"/><rect x="100" y="170" width="14" height="258" rx="2"/>
<rect x="282" y="162" width="22" height="8" rx="2"/><rect x="286" y="170" width="14" height="258" rx="2"/>
<rect x="322" y="162" width="22" height="8" rx="2"/><rect x="326" y="170" width="14" height="258" rx="2"/></g>
<g class="a"><rect x="146" y="110" width="108" height="26" rx="5"/>
<text x="200" y="128" text-anchor="middle" class="sg">SwAI LIBRARY</text>
<path d="M150 238A50 50 0 0 1 250 238"/><path d="M200 238L200 188M200 238L165 203M200 238L235 203M200 238L152 222M200 238L248 222" class="fan"/>
<rect x="150" y="238" width="100" height="190" rx="2"/></g>
<g class="lamp"><path d="M132 170V188M268 170V188" class="v"/><circle cx="132" cy="195" r="6"/><circle cx="268" cy="195" r="6"/>
<path d="M18 452V362M382 452V362" class="v"/><circle cx="18" cy="354" r="7"/><circle cx="382" cy="354" r="7"/></g>
</svg>"""

DESK_SVG = """<svg class="lb-dsvg" viewBox="0 0 360 260" aria-hidden="true" focusable="false">
<g class="v sh"><path d="M14 40H346M14 86H346"/>
<path d="M30 40V16M38 40V20M46 40V12M62 40V22M70 40V14M92 40V18M100 40V24M270 40V14M278 40V20M294 40V12M302 40V22M318 40V18M326 40V24"/>
<path d="M24 86V62M32 86V66M48 86V58M56 86V68M78 86V60M286 86V58M294 86V66M310 86V62M318 86V68M334 86V60"/></g>
<g class="lb-bot">
<path d="M180 40V58" class="w"/><circle cx="180" cy="35" r="5" class="lb-ant"/>
<rect x="140" y="58" width="80" height="56" rx="18" class="w"/>
<rect x="150" y="68" width="60" height="34" rx="10" class="scr"/>
<ellipse cx="167" cy="84" rx="5" ry="6" class="lb-eye"/><ellipse cx="193" cy="84" rx="5" ry="6" class="lb-eye"/>
<circle cx="167" cy="84" r="10" class="gl"/><circle cx="193" cy="84" r="10" class="gl"/><path d="M177 84H183" class="gl"/>
<path d="M172 95Q180 100 188 95" class="a"/>
<rect x="152" y="116" width="56" height="50" rx="12" class="w"/>
<rect x="166" y="126" width="28" height="13" rx="3" class="a"/><text x="180" y="136" text-anchor="middle" class="bd">사서</text>
<g class="lb-arm"><path d="M208 128Q226 118 230 100" class="w"/><circle cx="230" cy="95" r="6" class="a"/></g>
<path d="M152 128Q138 136 140 146" class="w"/><rect x="126" y="138" width="22" height="15" rx="2" class="bk"/></g>
<g class="ctr"><path d="M20 150H340L352 164H8Z"/><path d="M8 164H352V246H8Z" class="fill"/>
<rect x="24" y="178" width="312" height="54" rx="6" class="dash"/>
<rect x="126" y="196" width="108" height="20" rx="4" class="a"/><text x="180" y="210" text-anchor="middle" class="sg">INFORMATION</text></g>
<g class="lampg"><path d="M86 114L68 150H124Z" class="cone"/><ellipse cx="52" cy="150" rx="14" ry="3" class="w"/>
<path d="M52 150L60 116L82 104" class="w"/><path d="M74 98L98 108L90 118Z" class="a"/></g>
<g class="stack"><rect x="268" y="138" width="54" height="10" rx="2" style="--c:#5FD4FF"/><rect x="274" y="128" width="44" height="10" rx="2" style="--c:#FF8A3D"/>
<rect x="266" y="118" width="50" height="10" rx="2" style="--c:#C6FF3D"/></g>
</svg>"""

CSS_LIB = r"""
body.lib{overflow-x:clip}
.lb-hall{position:fixed;inset:0;z-index:0;pointer-events:none;perspective:320px;perspective-origin:50% 42%;overflow:hidden}
.lb-floor,.lb-ceil{position:absolute;left:-100%;width:300%;height:220vh;
 background-image:linear-gradient(rgba(139,124,255,.42) 1px,transparent 1px),linear-gradient(90deg,rgba(139,124,255,.28) 1px,transparent 1px);background-size:90px 90px}
.lb-floor{top:58%;transform-origin:50% 0;transform:rotateX(84deg);-webkit-mask-image:linear-gradient(#000,transparent 70%);mask-image:linear-gradient(#000,transparent 70%);opacity:.55}
.lb-ceil{bottom:58%;transform-origin:50% 100%;transform:rotateX(-84deg);-webkit-mask-image:linear-gradient(transparent 30%,#000);mask-image:linear-gradient(transparent 30%,#000);opacity:.22}
.lb-wrap{position:relative;z-index:1;overflow-x:clip}
/* 정문 */
.lb-door{position:relative}
.lb-dstage{min-height:100svh;display:grid;grid-template-rows:auto 1fr;justify-items:center;overflow:hidden;padding:clamp(28px,7svh,72px) 18px 0}
.lb-copy{text-align:center;max-width:640px}
.lb-kick{display:inline-flex;align-items:center;gap:8px;font-family:var(--disp);letter-spacing:.08em;font-size:.875rem;margin:0 0 12px;color:var(--text)}
.lb-kick b{color:var(--accent)}
.lb-copy h1{font-family:var(--disp);font-size:clamp(2rem,6.4vw,4rem);line-height:1.08;letter-spacing:-.035em;margin:0 0 12px}
.lb-copy h1 em{font-style:normal;color:var(--accent);text-shadow:0 0 24px rgba(198,255,61,.45)}
.lb-copy p{color:#C9C9D6;margin:0 0 18px}
.lb-enter{display:inline-flex;align-items:center;gap:8px;text-decoration:none;border:1px solid var(--accent);color:var(--accent);background:rgba(198,255,61,.07);border-radius:999px;padding:10px 18px;font-weight:800;font-size:.9375rem}
.lb-enter:hover{background:rgba(198,255,61,.14)}
.lb-facade{position:relative;align-self:end;width:min(92vw,56svh);aspect-ratio:400/480;transform-origin:50% 69%}
.lb-fsvg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.lb-fsvg *,.lb-dsvg *{fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.lb-fsvg .v,.lb-dsvg .v{stroke:rgba(139,124,255,.9)}
.lb-fsvg .a,.lb-dsvg .a{stroke:var(--accent)}
.lb-fsvg{filter:drop-shadow(0 0 6px rgba(139,124,255,.55))}
.lb-fsvg .fan{stroke:rgba(198,255,61,.55);stroke-width:1.4}
.lb-fsvg text.sg,.lb-dsvg text.sg{fill:var(--accent);stroke:none;font:700 11px var(--mono);letter-spacing:.12em}
.lb-fsvg .lamp circle{fill:#FFE9A8;stroke:#FFD36B;filter:drop-shadow(0 0 8px #FFD36B)}
.lb-doorway{position:absolute;left:37.5%;top:49.58%;width:25%;height:39.58%;perspective:520px}
.lb-glow{position:absolute;inset:0;background:radial-gradient(120% 90% at 50% 100%,rgba(255,247,214,.95),rgba(198,255,61,.5) 45%,rgba(139,124,255,.25) 75%,transparent),
 repeating-linear-gradient(90deg,transparent 0 9px,rgba(9,9,12,.28) 9px 11px);opacity:.35}
.lb-leaf{position:absolute;top:0;bottom:0;width:50%;background:linear-gradient(180deg,#191626,#0E0D16);border:1.5px solid rgba(198,255,61,.85);
 box-shadow:inset 0 0 0 6px #0E0D16,inset 0 0 0 7.5px rgba(139,124,255,.6),0 0 14px rgba(198,255,61,.25);backface-visibility:hidden}
.lb-leaf.l{left:0;transform-origin:0 50%}.lb-leaf.r{right:0;transform-origin:100% 50%}
.lb-leaf::after{content:"";position:absolute;top:52%;width:5px;height:5px;border-radius:50%;background:var(--accent);box-shadow:0 0 8px var(--accent)}
.lb-leaf.l::after{right:7px}.lb-leaf.r::after{left:7px}
/* 관내 안내도 */
.lb-guide{position:fixed;z-index:20;transition:opacity .35s,translate .35s}
.lb-guide.hide{opacity:0;pointer-events:none;translate:0 -10px}
.lb-guide ol{list-style:none;margin:0;padding:0}
.lb-guide a{text-decoration:none;color:var(--muted);font-weight:700}
.lb-guide a .f{font-family:var(--disp);color:var(--violet)}
.lb-guide a[aria-current]{color:var(--text)}
.lb-guide a[aria-current] .f{color:#0A0B05;background:var(--accent);box-shadow:0 0 14px -2px rgba(198,255,61,.8)}
.lb-gt{display:flex;align-items:center;gap:8px;font-family:var(--disp);letter-spacing:.06em;margin:0}
.lb-gt b{color:var(--accent)}.lb-gt small{display:block;font-family:var(--font);letter-spacing:0;color:var(--muted);font-size:.75rem;font-weight:600}
@media (min-width:1024px){
 .lb-guide{left:24px;top:24px;width:224px;padding:18px;border:1px solid var(--line);border-radius:20px;background:rgba(12,12,17,.72);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
 .lb-gt{padding:0 0 14px;margin:0 0 10px;border-bottom:1px dashed var(--line)}
 .lb-guide ol{display:grid;gap:4px;position:relative}
 .lb-guide ol::before{content:"";position:absolute;left:19px;top:16px;bottom:16px;width:1px;background:repeating-linear-gradient(transparent 0 4px,rgba(139,124,255,.6) 4px 8px)}
 .lb-guide a{display:flex;align-items:center;gap:12px;padding:8px 6px;border-radius:12px;position:relative}
 .lb-guide a:hover{background:rgba(255,255,255,.05);color:var(--text)}
 .lb-guide a .f{flex:none;display:grid;place-items:center;width:28px;height:28px;border-radius:8px;border:1px solid rgba(139,124,255,.6);background:#12111C;font-size:.8125rem}
 .lb-guide a .ts{display:none}
 .lb-guide a .tl{white-space:nowrap}
 .lb-guide a .here{display:none;margin-left:auto;font-size:.875rem}
 .lb-guide a[aria-current] .here{display:inline}
 .lb-gset{margin-top:12px;padding-top:10px;border-top:1px dashed var(--line)}
 .lb-main{margin-left:272px}
}
@media (max-width:1023.98px){
 .lb-guide{left:10px;right:10px;top:max(10px,env(safe-area-inset-top));display:flex;justify-content:center}
 .lb-gt,.lb-gset,.lb-guide a .tl,.lb-guide a .here{display:none}
 .lb-guide ol{display:flex;gap:4px;padding:5px;border:1px solid var(--line);border-radius:999px;background:rgba(12,12,17,.78);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
 .lb-guide a{display:flex;align-items:center;gap:6px;padding:7px 11px 7px 7px;border-radius:999px;font-size:.8125rem;white-space:nowrap}
 .lb-guide a .f{display:grid;place-items:center;width:20px;height:20px;border-radius:50%;font-size:.6875rem;border:1px solid rgba(139,124,255,.5)}
 .lb-guide a[aria-current]{background:rgba(198,255,61,.1)}
}
/* 층(구역) 공통 */
.lb-main{position:relative}
.lb-zone{min-height:100svh;max-width:1040px;margin:0 auto;padding:clamp(70px,12svh,120px) 18px 40px;scroll-margin-top:0;display:grid;grid-template-columns:minmax(0,1fr);align-content:center;gap:18px}
.lb-zone>*,.lb-deskgrid>*{min-width:0}
.lb-zh{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:0;font-size:clamp(1.25rem,3.2vw,1.75rem);letter-spacing:-.02em}
.lb-zh .f{font-family:var(--disp);font-size:.75rem;letter-spacing:.1em;color:#0A0B05;background:var(--violet);border-radius:6px;padding:3px 8px}
.lb-zh small{font-size:.8125rem;color:var(--muted);font-weight:600;letter-spacing:0}
/* 1F 사서 데스크 */
.lb-deskgrid{display:grid;gap:18px;align-items:center}
@media (min-width:860px){.lb-deskgrid{grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr)}}
.lb-art{position:relative}
.lb-dsvg{display:block;width:100%;max-width:460px;margin:0 auto;overflow:visible;filter:drop-shadow(0 0 6px rgba(198,255,61,.3))}
.lb-dsvg .w{stroke:#E9E9F2}
.lb-dsvg .scr{fill:#0B0C10;stroke:rgba(139,124,255,.9)}
.lb-dsvg .lb-eye{fill:var(--accent);stroke:none;transform-box:fill-box;transform-origin:center}
.lb-dsvg .gl{stroke:var(--violet);stroke-width:1.6}
.lb-dsvg .lb-ant{fill:var(--accent);stroke:none;filter:drop-shadow(0 0 6px var(--accent))}
.lb-dsvg text.bd{fill:var(--accent);stroke:none;font:800 7px var(--font)}
.lb-dsvg .bk{stroke:#FF8A3D}
.lb-dsvg .ctr path,.lb-dsvg .ctr rect{stroke:var(--accent)}
.lb-dsvg .ctr .fill{fill:#0D0D13}
.lb-dsvg .ctr .dash{stroke:rgba(139,124,255,.55);stroke-dasharray:4 6}
.lb-dsvg .ctr .a{stroke:var(--accent)}
.lb-dsvg .cone{fill:rgba(255,233,168,.16);stroke:none}
.lb-dsvg .stack rect{stroke:var(--c)}
.lb-arm{transform-box:view-box;transform-origin:208px 128px}
.lb-bubble{position:relative;border:1px solid rgba(198,255,61,.5);border-radius:20px 20px 20px 6px;padding:14px 16px;background:rgba(12,12,17,.8);box-shadow:0 0 30px -12px rgba(198,255,61,.5)}
.lb-bubble .who{display:block;font-family:var(--disp);font-size:.75rem;letter-spacing:.1em;color:var(--accent);margin-bottom:4px}
.lb-bubble p{margin:0;font-size:1.0625rem;line-height:1.55;min-height:3.1em}
.lb-bubble p.typing::after{content:"";display:inline-block;width:2px;height:1.05em;margin-left:2px;vertical-align:-.15em;background:var(--accent);animation:lb-caret .8s steps(1) infinite}
@keyframes lb-caret{50%{opacity:0}}
.lb-card{border:1px solid var(--line);border-radius:20px;background:rgba(12,12,17,.78);overflow:hidden}
.lb-tabs{display:flex;border-bottom:1px solid var(--line)}
.lb-tabs button{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;min-height:50px;border:0;background:none;color:var(--muted);font:inherit;font-weight:800;cursor:pointer;position:relative;touch-action:manipulation}
.lb-tabs button small{font-family:var(--mono);font-size:.6875rem;font-weight:600}
.lb-tabs button[aria-selected=true]{color:var(--text)}
.lb-tabs button[aria-selected=true]::after{content:"";position:absolute;left:18%;right:18%;bottom:-1px;height:2px;background:var(--accent);box-shadow:0 0 10px var(--accent)}
.lb-tabs button:disabled{opacity:.4;cursor:not-allowed}
.lb-tabs button:focus-visible,.lb-open:focus-visible,.lb-way:focus-visible,.lb-note:focus-visible,.lb-enter:focus-visible,.lb-guide a:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.lb-panel{padding:16px 18px 18px;display:grid;gap:10px}
.lb-panel[hidden]{display:none}
.lb-ck{font-family:var(--mono);font-size:.75rem;color:var(--accent);letter-spacing:.08em;margin:0}
.lb-panel h3{margin:0;font-size:clamp(1.125rem,2.4vw,1.375rem);line-height:1.4}
.lb-li{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.lb-li li{display:flex;gap:10px;align-items:baseline;color:#C9C9D6;font-size:.9375rem;line-height:1.45}
.lb-open{justify-self:start;display:inline-flex;align-items:center;gap:8px;text-decoration:none;background:var(--accent);color:#0A0B05;font-weight:800;border-radius:999px;padding:10px 18px;font-size:.9375rem;margin-top:4px}
.lb-ways{display:flex;flex-wrap:wrap;gap:10px}
.lb-way{display:inline-flex;align-items:center;gap:8px;text-decoration:none;color:var(--text);border:1px solid var(--line);background:rgba(255,255,255,.04);border-radius:999px;padding:10px 16px;font-weight:700;font-size:.9375rem}
.lb-way:hover{border-color:var(--accent);color:var(--accent)}
/* 2F 인기 대출 게시판 */
.lb-cork{position:relative;border:2px solid rgba(139,124,255,.75);border-radius:16px;padding:44px 16px 18px;
 background:radial-gradient(circle at 1px 1px,rgba(255,255,255,.06) 1px,transparent 1.5px) 0 0/14px 14px,rgba(20,17,32,.85);
 box-shadow:inset 0 0 0 6px rgba(9,9,12,.6),inset 0 0 0 7px rgba(139,124,255,.35),0 0 40px -14px rgba(139,124,255,.7)}
.lb-cork::before{content:"HOT 대출 TOP 5 · 오늘";position:absolute;top:-14px;left:50%;translate:-50% 0;white-space:nowrap;font-family:var(--disp);font-size:.8125rem;letter-spacing:.08em;
 color:#0A0B05;background:var(--accent);border-radius:6px;padding:4px 12px;box-shadow:0 0 18px -2px rgba(198,255,61,.7)}
.lb-notes{list-style:none;margin:0;padding:0;display:grid;gap:14px}
@media (min-width:700px){.lb-notes{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (min-width:1100px){.lb-notes{grid-template-columns:repeat(3,minmax(0,1fr))}}
.lb-notes li:nth-child(odd) .lb-note{rotate:-1.2deg}.lb-notes li:nth-child(even) .lb-note{rotate:.9deg}
.lb-note{position:relative;display:grid;gap:6px;text-decoration:none;color:var(--text);padding:18px 14px 14px;border-radius:6px;background:#17151F;border:1px solid rgba(255,255,255,.1);
 box-shadow:0 10px 24px -12px #000;transition:rotate .25s,translate .25s,border-color .25s}
.lb-note::before{content:"";position:absolute;top:-6px;left:50%;width:12px;height:12px;translate:-50% 0;border-radius:50%;background:var(--pin,#FF5D8F);box-shadow:0 0 10px var(--pin,#FF5D8F)}
.lb-note:hover{rotate:0deg;translate:0 -3px;border-color:var(--accent)}
.lb-note .rk{font-family:var(--disp);font-size:1.5rem;line-height:1;color:var(--accent)}
.lb-note b{font-size:.9375rem;overflow-wrap:anywhere}
.lb-note .stv{font-family:var(--mono);font-size:.75rem;color:#FFD36B}
.lb-note p{margin:0;color:#C9C9D6;font-size:.875rem;line-height:1.5}
/* 3F 서가 */
.lb-case{position:relative;padding:0 14px}
.lb-case::before,.lb-case::after{content:"";position:absolute;top:-20px;bottom:-14px;width:10px;border:1.5px solid rgba(139,124,255,.75);border-radius:3px;
 background:repeating-linear-gradient(transparent 0 34px,rgba(139,124,255,.6) 34px 36px);box-shadow:0 0 16px -4px rgba(139,124,255,.7)}
.lb-case::before{left:0}.lb-case::after{right:0}
.lb-foot{max-width:1040px;margin:0 auto;padding:20px 18px 60px;display:grid;gap:12px}
.lb-foot .mswitch{max-width:320px}
.lb-lab{color:var(--muted);font-size:.8125rem}.lb-lab a{color:var(--accent)}
/* 책 펼치며 입장 */
.lb-ov{position:fixed;inset:0;z-index:100;background:rgba(5,5,8,.82);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);perspective:1400px}
.lb-bk{position:fixed;transform-style:preserve-3d;transform-origin:50% 50%}
.lb-bk .pg{position:absolute;inset:0;border-radius:4px 10px 10px 4px;background-color:#FFFDF2;
 background-image:repeating-linear-gradient(transparent 0 22px,rgba(0,0,0,.08) 22px 23px),linear-gradient(90deg,#DCD8C4,#FFFDF2 18%);
 box-shadow:0 0 60px 10px rgba(198,255,61,.35);display:grid;place-items:center;color:#18181C;font-weight:800}
.lb-bk .cv{position:absolute;inset:0;border-radius:4px 10px 10px 4px;transform-origin:0 50%;backface-visibility:hidden;-webkit-backface-visibility:hidden;
 background:linear-gradient(90deg,rgba(255,255,255,.14),rgba(255,255,255,.02) 14%,rgba(0,0,0,.25)),color-mix(in srgb,var(--c) 30%,#121218);
 border:2px solid var(--c);box-shadow:0 0 30px -6px var(--c);display:grid;place-items:center;text-align:center;padding:20px}
.lb-bk .cv b{font-family:var(--disp);font-size:1.5rem;color:#fff;line-height:1.25}
.lb-bk .cv small{display:block;font-family:var(--mono);font-size:.75rem;color:var(--c);margin-top:8px;letter-spacing:.1em}
/* 움직임: 스크롤 연동(걷기) */
@supports (animation-timeline:view()){@media (prefers-reduced-motion:no-preference){
 html:not(.lb-jsfx) .lb-door{height:270svh;view-timeline:--door block}
 html:not(.lb-jsfx) .lb-dstage{position:sticky;top:0;height:100svh}
 html:not(.lb-jsfx) .lb-leaf.l{animation:lb-open-l linear both;animation-timeline:--door;animation-range:contain 6% contain 40%}
 html:not(.lb-jsfx) .lb-leaf.r{animation:lb-open-r linear both;animation-timeline:--door;animation-range:contain 6% contain 40%}
 html:not(.lb-jsfx) .lb-glow{animation:lb-glow linear both;animation-timeline:--door;animation-range:contain 6% contain 45%}
 html:not(.lb-jsfx) .lb-facade{animation:lb-push linear both;animation-timeline:--door;animation-range:contain 32% contain 100%}
 html:not(.lb-jsfx) .lb-copy{animation:lb-fade linear both;animation-timeline:--door;animation-range:contain 0% contain 16%}
 html:not(.lb-jsfx) .lb-floor{animation:lb-step linear both;animation-timeline:scroll(root)}
 html:not(.lb-jsfx) .lb-ceil{animation:lb-step linear both;animation-timeline:scroll(root)}
 html:not(.lb-jsfx) .lb-art,html:not(.lb-jsfx) .lb-cork,html:not(.lb-jsfx) .lb-case{animation:lb-walk linear both;animation-timeline:view();animation-range:entry 0% exit 100%}
 html:not(.lb-jsfx) .lb-zh,html:not(.lb-jsfx) .lb-bubble,html:not(.lb-jsfx) .lb-card,html:not(.lb-jsfx) .lb-ways,html:not(.lb-jsfx) .lb-boardgo{animation:lb-in linear both;animation-timeline:view();animation-range:entry 0% entry 85%}
}}
@keyframes lb-open-l{to{transform:rotateY(-108deg)}}
@keyframes lb-open-r{to{transform:rotateY(108deg)}}
@keyframes lb-glow{to{opacity:1}}
@keyframes lb-push{0%{scale:1;opacity:1;filter:none}75%{opacity:1}100%{scale:6;opacity:0;filter:blur(4px)}}
@keyframes lb-fade{to{opacity:0;translate:0 -36px}}
@keyframes lb-step{to{background-position:0 3600px}}
@keyframes lb-walk{entry 0%{opacity:0;scale:.55;filter:blur(8px)}entry 100%{opacity:1;scale:1;filter:none}exit 0%{opacity:1;scale:1;filter:none}exit 100%{opacity:0;scale:1.6;filter:blur(6px)}}
@keyframes lb-in{from{opacity:0;translate:0 40px;scale:.95}to{opacity:1;translate:0 0;scale:1}}
/* 스크롤 연동 CSS를 못 쓰는 브라우저(iOS 26 이전 사파리 등): 스크립트가 같은 움직임을 대신 그림 */
html.lb-jsfx .lb-door{height:270svh}
html.lb-jsfx .lb-dstage{position:sticky;top:0;height:100svh}
html.lb-jsfx .lb-leaf,html.lb-jsfx .lb-facade,html.lb-jsfx .lb-copy,html.lb-jsfx .lb-art,html.lb-jsfx .lb-cork,html.lb-jsfx .lb-case{will-change:transform,opacity}
/* 움직임: 계속 도는 것(배경 움직임 끄기·동작 줄이기면 멈춤) */
@media (prefers-reduced-motion:no-preference){
 html:not(.still) .lb-eye{animation:lb-blink 4.2s infinite}
 html:not(.still) .lb-arm{animation:lb-wave 3.2s ease-in-out infinite}
 html:not(.still) .lb-ant{animation:lb-pulse 2s ease-in-out infinite}
 html:not(.still) .lb-fsvg .lamp circle{animation:lb-pulse 2.6s ease-in-out infinite}
 html{scroll-behavior:smooth}
}
@keyframes lb-blink{0%,92%,100%{scale:1 1}95%{scale:1 .1}}
@keyframes lb-wave{0%,55%,100%{rotate:0deg}10%{rotate:-22deg}20%{rotate:8deg}30%{rotate:-22deg}40%{rotate:6deg}}
@keyframes lb-pulse{50%{opacity:.45}}
"""

JS_LIB = r"""
(function(){
var root=document.documentElement,reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
/* 배경 움직임 스위치 */
var sws=document.querySelectorAll('.mswitch');
function sync(){var on=!root.classList.contains('still');Array.prototype.forEach.call(sws,function(b){b.setAttribute('aria-checked',on?'true':'false');});}
Array.prototype.forEach.call(sws,function(b){b.addEventListener('click',function(){var st=root.classList.toggle('still');try{localStorage.setItem('swai.still',st?'1':'0');}catch(e){}sync();});});
sync();
/* 기기에 맞는 화면으로 바로 연결 */
try{var ph=swaiPhone();Array.prototype.forEach.call(document.querySelectorAll('a[href$="/index.html"]'),function(a){var h=a.getAttribute('href');if(/^\.\.\/(days|weeks|github)\//.test(h))a.setAttribute('href',h.replace(/index\.html$/,ph?'phone.html':'pc.html'));});}catch(e){}
/* 관내 안내도: 지금 위치 표시, 정문에서는 숨김 */
var guide=document.getElementById('lb-guide'),door=document.getElementById('door');
var links=[].slice.call(guide.querySelectorAll('ol a'));
function mark(id){links.forEach(function(a){if(a.getAttribute('href')==='#'+id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');});}
var hold=0;links.forEach(function(a){a.addEventListener('click',function(){mark(a.getAttribute('href').slice(1));hold=Date.now()+1400;});});
var zones=['door','desk','board','stacks'].map(function(id){return document.getElementById(id);});
var raf=0;function onScroll(){if(raf)return;raf=requestAnimationFrame(function(){raf=0;
  var r=door.getBoundingClientRect();guide.classList.toggle('hide',r.bottom>innerHeight*1.05);
  if(Date.now()<hold)return;var mid=innerHeight*.4,cur='door';
  zones.forEach(function(z){if(z&&z.getBoundingClientRect().top<=mid)cur=z.id;});
  if(innerHeight+scrollY>=root.scrollHeight-4)cur='stacks';mark(cur);});}
addEventListener('scroll',onScroll,{passive:true});addEventListener('resize',onScroll);onScroll();
/* 사서봇 말풍선 타이핑 (처음 볼 때 한 번) */
var say=document.getElementById('lb-say');
if(say&&!reduce&&'IntersectionObserver' in window){var full=say.textContent;say.textContent='';say.classList.add('typing');
  var io=new IntersectionObserver(function(es){if(!es[0].isIntersecting)return;io.disconnect();var i=0;
    (function tick(){i++;say.textContent=full.slice(0,i);if(i<full.length)setTimeout(tick,root.classList.contains('still')?8:38);else setTimeout(function(){say.classList.remove('typing');},900);})();},{threshold:.6});
  io.observe(say);}
/* 일간/주간 탭 */
var tabs=[].slice.call(document.querySelectorAll('.lb-tabs [role=tab]'));
function pick(t){tabs.forEach(function(x){var on=x===t;x.setAttribute('aria-selected',on?'true':'false');x.tabIndex=on?0:-1;document.getElementById(x.getAttribute('aria-controls')).hidden=!on;});}
tabs.forEach(function(t,k){t.addEventListener('click',function(){if(!t.disabled)pick(t);});
  t.addEventListener('keydown',function(e){var d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(!d)return;e.preventDefault();
    var n=tabs[(k+d+tabs.length)%tabs.length];if(n.disabled)return;pick(n);n.focus();});});
/* 스크롤 연동 CSS 대체: 지원 안 하는 브라우저에서 같은 움직임을 스크립트로 */
(function(){
var SDA=!!(window.CSS&&CSS.supports&&CSS.supports('animation-timeline: view()'));
if(/[?&]nosda/.test(location.search))SDA=false;
if(SDA||reduce)return;
root.classList.add('lb-jsfx');
var door=document.getElementById('door'),L=door.querySelector('.lb-leaf.l'),R=door.querySelector('.lb-leaf.r'),G=door.querySelector('.lb-glow'),
  F=door.querySelector('.lb-facade'),C=door.querySelector('.lb-copy'),fl=document.querySelector('.lb-floor'),ce=document.querySelector('.lb-ceil');
var walk=[].slice.call(document.querySelectorAll('.lb-art,.lb-cork,.lb-case')),ins=[].slice.call(document.querySelectorAll('.lb-zh,.lb-bubble,.lb-card,.lb-ways,.lb-boardgo'));
function cl(v){return v<0?0:v>1?1:v;}function seg(p,a,b){return cl((p-a)/(b-a));}
var raf=0;
function draw(){raf=0;var H=innerHeight,r=door.getBoundingClientRect(),tot=Math.max(1,door.offsetHeight-H),p=cl(-r.top/tot);
  var o=seg(p,.06,.40);L.style.transform='rotateY('+(-108*o)+'deg)';R.style.transform='rotateY('+(108*o)+'deg)';
  G.style.opacity=.35+.65*seg(p,.06,.45);
  var q=seg(p,.32,1);F.style.transform='scale('+(1+5*q)+')';F.style.opacity=q<.75?1:1-(q-.75)/.25;
  var c=seg(p,0,.16);C.style.opacity=1-c;C.style.transform='translateY('+(-36*c)+'px)';
  var sh=Math.max(1,root.scrollHeight-H),bp='0 '+(scrollY/sh*3600)+'px';fl.style.backgroundPosition=bp;ce.style.backgroundPosition=bp;
  walk.forEach(function(el){var b=el.getBoundingClientRect(),h=Math.min(b.height,H),e=cl((H-b.top)/h),x=cl(-b.top/h);
    if(x>0){el.style.opacity=1-x;el.style.transform='scale('+(1+.6*x)+')';}else{el.style.opacity=e;el.style.transform='scale('+(.55+.45*e)+')';}});
  ins.forEach(function(el){if(el._done)return;var b=el.getBoundingClientRect(),e=cl((H-b.top)/Math.min(b.height,H)/.85);
    el.style.opacity=e;el.style.transform='translateY('+(40*(1-e))+'px) scale('+(.95+.05*e)+')';if(e>=1){el._done=1;el.style.transform='';}});}
function req(){if(!raf)raf=requestAnimationFrame(draw);}
addEventListener('scroll',req,{passive:true});addEventListener('resize',req);draw();
})();
/* 책 펼치며 입장 */
function openBook(a,src){
  var href=a.href;if(reduce){location.href=href;return;}
  var dw=document.getElementById('sv-drawer');if(dw&&dw.open)dw.close();
  var c=(getComputedStyle(src).getPropertyValue('--c')||'').trim()||'#C6FF3D';
  var lab=src.getAttribute('data-label')||a.getAttribute('data-label')||'펼치는 중',kind=src.getAttribute('data-kind')||a.getAttribute('data-kind')||'';
  var r=src.getBoundingClientRect(),ov=document.createElement('div');ov.className='lb-ov';ov.setAttribute('aria-hidden','true');
  ov.innerHTML='<div class="lb-bk"><div class="pg">펼치는 중…</div><div class="cv"><div><b></b><small></small></div></div></div>';
  var bk=ov.firstChild;bk.style.setProperty('--c',c);bk.querySelector('b').textContent=lab;bk.querySelector('small').textContent=kind?('SwAI · '+kind):'SwAI';
  var W=Math.min(innerWidth*.72,320),H=W*1.36;bk.style.width=W+'px';bk.style.height=H+'px';bk.style.left=(innerWidth-W)/2+'px';bk.style.top=(innerHeight-H)/2+'px';
  document.body.appendChild(ov);
  var sx=Math.max(r.width/W,.05),sy=Math.max(r.height/H,.05),dx=r.left+r.width/2-innerWidth/2,dy=r.top+r.height/2-innerHeight/2;
  ov.animate([{opacity:0},{opacity:1}],{duration:280,fill:'both'});
  bk.animate([{transform:'translate('+dx+'px,'+dy+'px) scale('+sx+','+sy+')'},{transform:'none'}],{duration:460,easing:'cubic-bezier(.2,.9,.3,1)',fill:'both'});
  bk.querySelector('.cv').animate([{transform:'rotateY(0deg)'},{transform:'rotateY(-165deg)'}],{duration:560,delay:470,easing:'cubic-bezier(.55,0,.25,1)',fill:'both'});
  setTimeout(function(){location.href=href;},1080);
}
document.addEventListener('click',function(e){
  if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
  var a=e.target.closest&&e.target.closest('a.sv-book,a.sv-go,.sv-drawer li a,a.lb-open');if(!a)return;
  var src=a;if(a.classList.contains('sv-go')){var on=document.querySelector('#sv-shelf .sv-book.on');if(on&&!on.classList.contains('sv-toc'))src=on;}
  e.preventDefault();openBook(a,src);
});
addEventListener('pageshow',function(e){if(e.persisted)Array.prototype.forEach.call(document.querySelectorAll('.lb-ov'),function(o){o.remove();});});
})();
"""

PINS = ("#FF5D8F", "#5FD4FF", "#FFD36B", "#C6FF3D", "#8B7CFF")


def _issue_panel(B, it, pid, tid, hidden):
    d = it["data"]
    lis = "".join("<li>%s<span>%s</span></li>" % (B.dot_html(s["tag"]), B.rich(s["title"])) for s in d["sections"])
    wk = it["type"] == "weekly"
    ck = ("주간 · %s · %s" % (d["label"], d["covers"])) if wk else ("일간 · %s · %s 소식" % (d["label"], d["covers"]))
    c = B.TAG_COLORS.get(d["sections"][0]["tag"], B.DEFAULT_TAG_COLOR) if (d["sections"] and not wk) else ("#8B7CFF" if wk else "#C6FF3D")
    return ('<div class="lb-panel" role="tabpanel" id="%s" aria-labelledby="%s"%s><p class="lb-ck">%s</p><h3>%s</h3><ul class="lb-li">%s</ul>'
            '<a class="lb-open" href="%s%s/%s/index.html" style="--c:%s" data-label="%s" data-kind="%s">펼쳐 보기 →</a></div>'
            % (pid, tid, " hidden" if hidden else "", B.esc(ck), B.rich(d["theme"]), lis, P, it["kind"], it["date"], c,
               B.esc(d["label"]), "주간" if wk else "일간"))


def build_library(B, site):
    days, weeks = list(site.days), list(site.weeks)
    today = days[-1] if days else None
    week = weeks[-1] if weeks else None

    # 1F 사서 데스크: 일간/주간 고르는 카드 한 장
    if today or week:
        first = today or week
        t_d = ('<button type="button" role="tab" id="lb-t-d" aria-controls="lb-p-d" aria-selected="%s"%s%s>📰 일간 <small>%s</small></button>'
               % ("true" if today else "false", "" if today else " disabled", "" if today else ' tabindex="-1"',
                  B.esc(today["data"]["label"]) if today else "없음"))
        t_w = ('<button type="button" role="tab" id="lb-t-w" aria-controls="lb-p-w" aria-selected="%s" tabindex="%s"%s>🗓 주간 <small>%s</small></button>'
               % ("true" if first is week else "false", "0" if first is week else "-1", "" if week else " disabled",
                  B.esc(week["data"]["label"]) if week else "아직 없음"))
        panels = (_issue_panel(B, today, "lb-p-d", "lb-t-d", False) if today else '<div class="lb-panel" role="tabpanel" id="lb-p-d" aria-labelledby="lb-t-d" hidden></div>')
        panels += (_issue_panel(B, week, "lb-p-w", "lb-t-w", first is not week) if week else '<div class="lb-panel" role="tabpanel" id="lb-p-w" aria-labelledby="lb-t-w" hidden></div>')
        card = '<div class="lb-card"><div class="lb-tabs" role="tablist" aria-label="뭐 읽을지 고르기">%s%s</div>%s</div>' % (t_d, t_w, panels)
        say = "어서 와! 오늘 뭐 읽을래? 📰 일간은 어제 소식, 🗓 주간은 한 주 몰아보기임"
    else:
        card = '<p class="empty">아직 입고된 호 없음</p>'
        say = "아직 입고된 책이 없음… 내일 아침 7시에 다시 와 줘!"

    # 2F 인기 대출 게시판: 깃허브 오늘 TOP 5
    notes = ""
    if site.gh:
        repos = site.gh["repos"]
        for k, it in enumerate(site.gh["rank"]["daily"]["items"][:5]):
            body = repos.get(it["name"], {}).get("body", "")
            notes += ('<li><a class="lb-note" href="%sgithub/index.html" style="--pin:%s"><span class="rk">%d</span><b>%s</b>'
                      '<span class="stv">%s</span><p>%s</p></a></li>'
                      % (P, PINS[k % len(PINS)], k + 1, B.esc(it["name"]), B.esc(it["value"]), B.esc(_first_sentence(body))))
    board = ('<div class="lb-cork"><ol class="lb-notes">%s</ol></div>' % notes) if notes else '<p class="empty">%s</p>' % B.esc(B.GH_EMPTY)

    shelf = _up(B.shelf_html(site))
    npast = len(B.past_issues(site))
    SW = ('<button type="button" class="mswitch" role="switch" aria-checked="true">'
          '<span class="sw-l">배경 움직임</span><span class="sw-t" aria-hidden="true"><i></i></span></button>')

    def gi(i, f, tl, ts, extra=""):
        return ('<li><a href="#%s"><span class="f">%s</span><span class="tl">%s</span><span class="ts">%s</span>%s<span class="here" aria-hidden="true">📍</span></a></li>'
                % (i, f, tl, ts, extra))
    guide = ('<nav class="lb-guide hide" id="lb-guide" aria-label="관내 안내도">'
             '<p class="lb-gt"><span class="lg-dot" aria-hidden="true"></span><span>Sw<b>AI</b> 도서관<small>관내 안내도</small></span></p><ol>'
             + gi("door", "G", "정문", "정문") + gi("desk", "1", "사서 데스크", "사서")
             + gi("board", "2", "인기 대출 게시판", "게시판") + gi("stacks", "3", "서가 · 지난 호", "서가")
             + '</ol><div class="lb-gset">%s</div></nav>' % SW)

    body = (
        '<div class="lb-hall" aria-hidden="true"><div class="lb-ceil"></div><div class="lb-floor"></div></div>'
        '<div class="lb-wrap">%s'
        '<section class="lb-door" id="door" aria-labelledby="lb-t"><div class="lb-dstage">'
        '<div class="lb-copy"><p class="lb-kick"><span class="lg-dot" aria-hidden="true"></span><span>Sw<b>AI</b> 도서관 · 24시 운영</span></p>'
        '<h1 id="lb-t">AI판 소식,<br>다 여기 <em>꽂혀 있음</em></h1>'
        '<p>밤새 터진 건 사서봇이 아침 7시에 입고해 둠. 내리면 문 열림</p>'
        '<a class="lb-enter" href="#desk">문 열고 입장 ↓</a></div>'
        '<div class="lb-facade">%s<div class="lb-doorway" aria-hidden="true"><div class="lb-glow"></div>'
        '<div class="lb-leaf l"></div><div class="lb-leaf r"></div></div></div></div></section>'
        '<main class="lb-main">'
        '<section class="lb-zone lb-desk" id="desk" aria-labelledby="h-desk"><h2 class="lb-zh" id="h-desk"><span class="f">1F</span>사서 데스크</h2>'
        '<div class="lb-deskgrid"><div class="lb-art">%s</div><div style="display:grid;gap:14px">'
        '<div class="lb-bubble"><b class="who">사서봇</b><p id="lb-say">%s</p></div>%s'
        '<div class="lb-ways"><a class="lb-way" href="#board">🔥 깃허브 떡상 보러 가기</a><a class="lb-way" href="#stacks">📚 지난 호 서가로 (%d권)</a></div>'
        '</div></div></section>'
        '<section class="lb-zone lb-board" id="board" aria-labelledby="h-board"><h2 class="lb-zh" id="h-board"><span class="f">2F</span>인기 대출 게시판<small>깃허브에서 지금 떡상 중인 AI</small></h2>'
        '%s<div class="lb-boardgo"><a class="lb-way" href="%sgithub/index.html">순위 전체 구경 ㄱㄱ →</a></div></section>'
        '<section class="lb-zone lb-stacks" id="stacks" aria-labelledby="h-stacks"><h2 class="lb-zh" id="h-stacks"><span class="f">3F</span>서가 · 지난 호<small>%d권 입고</small></h2>'
        '<div class="lb-case">%s</div></section>'
        '<footer class="lb-foot">%s<p class="foot-note">홈 화면에 박제해 두면 아침마다 사서봇이 새 책 꽂아 둠 ☕</p>'
        '<p class="lb-lab">🧪 시험용 화면이에요 · <a href="%s">지금 첫 화면 보기</a></p></footer>'
        '</main></div>'
        % (guide, FACADE_SVG, DESK_SVG, B.esc(say), card, npast, board, P, npast, shelf, SW, P))
    return B.shell("스와이 · 도서관 (시험용)", "lib", B.CSS_BASE + B.CSS_SHELF + CSS_LIB, body, B.DETECT_JS + JS_LIB + B.JS_SHELF)
