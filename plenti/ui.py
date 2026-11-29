"""Design system for the Plenti Streamlit app: CSS, reusable HTML components, chart theme."""
from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "assets"

FOREST, FOREST2, DEEP = "#0F3B2C", "#14503A", "#0A261D"
GREEN, MINT, LIME, APRICOT = "#1C6B48", "#9ED9B5", "#D4F27A", "#FF8552"
PAPER, SAND, STONE, INK, MUTE = "#F7F5EF", "#ECE7DB", "#D9D3C4", "#0E1A14", "#5E6A64"

MARK = """<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" style="width:{s}px;height:{s}px">
<rect x="17" y="13" width="19.5" height="74" rx="9.75" fill="{c}"/>
<path fill="{c}" d="M63.9 38.4 L63.9 13.047 A27 27 0 0 0 38.547 38.4 Z"/>
<path fill="{c}" d="M67.1 38.4 L67.1 13.047 A27 27 0 0 1 92.453 38.4 Z"/>
<path fill="{c}" d="M63.9 41.6 L63.9 66.953 A27 27 0 0 1 38.547 41.6 Z"/>
<path fill="{a}" d="M67.1 41.6 L67.1 66.953 A27 27 0 0 0 92.453 41.6 Z"/></svg>"""


def mark(size=28, color=FOREST, accent=APRICOT) -> str:
    return MARK.format(s=size, c=color, a=accent)


def b64(name: str) -> str:
    return base64.b64encode((ASSETS / name).read_bytes()).decode()


def esc(s) -> str:
    return html.escape(str(s))


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Inter+Tight:wght@500;600;700&display=swap');
:root {{ --forest:{FOREST}; --green:{GREEN}; --mint:{MINT}; --lime:{LIME}; --apricot:{APRICOT};
        --paper:{PAPER}; --sand:{SAND}; --stone:{STONE}; --ink:{INK}; --mute:{MUTE}; }}
html, body, [class*="css"], .stApp, button, input, textarea, select {{ font-family:'Inter',sans-serif !important; }}
.stApp {{ background:{PAPER}; }}
#MainMenu, footer, [data-testid="stDecoration"] {{ visibility:hidden; height:0; }}
header[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ padding-top:2.2rem; padding-bottom:4rem; max-width:1240px; }}
h1,h2,h3,h4 {{ font-family:'Inter Tight','Inter',sans-serif !important; letter-spacing:-.03em; color:{INK}; }}

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {{ background:linear-gradient(180deg,{FOREST} 0%,{DEEP} 100%); }}
section[data-testid="stSidebar"] * {{ color:#F7F5EF; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{ border-radius:12px; margin:2px 0; transition:background .2s; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{ background:rgba(212,242,122,.10); }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{ background:rgba(212,242,122,.16); }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span {{ color:{LIME} !important; font-weight:600; }}
section[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {{ color:rgba(247,245,239,.5) !important; letter-spacing:.14em; font-size:.7rem; }}
section[data-testid="stSidebar"] .stButton button {{ background:{LIME}; color:{FOREST} !important; border:none; }}
section[data-testid="stSidebar"] .stButton button p {{ color:{FOREST} !important; }}
section[data-testid="stSidebar"] .stButton button[kind="secondary"] {{ background:rgba(247,245,239,.08); border:1px solid rgba(247,245,239,.18); }}
section[data-testid="stSidebar"] .stButton button[kind="secondary"] p {{ color:#F7F5EF !important; }}

/* ---------- buttons & inputs ---------- */
.stButton button, .stFormSubmitButton button, .stDownloadButton button {{
  border-radius:999px; font-weight:600; padding:.5rem 1.15rem; border:1px solid {STONE};
  transition:transform .15s ease, box-shadow .2s ease, background .2s; }}
.stButton button:hover, .stFormSubmitButton button:hover {{ transform:translateY(-1px); box-shadow:0 6px 16px rgba(15,59,44,.16); }}
.stButton button:active {{ transform:translateY(0) scale(.98); }}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {{ background:{FOREST}; border-color:{FOREST}; color:#fff; }}
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primary"]:hover {{ background:{GREEN}; border-color:{GREEN}; }}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {{ border-radius:12px !important; }}
[data-testid="stTabs"] [role="tablist"] {{ gap:6px; background:{SAND}; padding:5px; border-radius:999px; width:fit-content; border:none; }}
[data-testid="stTabs"] [role="tab"] {{ border-radius:999px; padding:7px 18px !important; height:auto; border:none !important; transition:background .2s, box-shadow .2s; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{ background:#fff; box-shadow:0 1px 4px rgba(0,0,0,.08); }}
[data-testid="stTabs"] [role="tab"] p {{ font-weight:600; }}
[data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] [data-baseweb="tab-border"] {{ display:none !important; }}
[data-testid="stTabs"] [role="tablist"] > div:last-child[style] {{ display:none; }}
div[data-testid="stVerticalBlockBorderWrapper"] > div[style*="border"] {{ border-radius:18px; }}
[data-testid="stExpander"] {{ border-radius:16px; background:#fff; border:1px solid {SAND}; }}
[data-testid="stSlider"] [role="slider"] {{ background:{FOREST}; box-shadow:0 0 0 4px rgba(212,242,122,.6); }}

[data-testid="stColumn"]:has(.pl-basket) {{ position:sticky; top:3.2rem; align-self:flex-start; }}
/* ---------- animation ---------- */
@keyframes fadeUp {{ from {{ opacity:0; transform:translateY(14px); }} to {{ opacity:1; transform:none; }} }}
@keyframes grow {{ from {{ width:0; }} }}
@keyframes pulse {{ 0% {{ box-shadow:0 0 0 0 rgba(28,107,72,.45); }} 70% {{ box-shadow:0 0 0 8px rgba(28,107,72,0); }} 100% {{ box-shadow:0 0 0 0 rgba(28,107,72,0); }} }}
@keyframes float {{ 0%,100% {{ transform:translateY(0) rotate(0); }} 50% {{ transform:translateY(-8px) rotate(2deg); }} }}
@keyframes shimmer {{ from {{ background-position:-200% 0; }} to {{ background-position:200% 0; }} }}
@keyframes pop {{ 0% {{ transform:scale(.6); opacity:0; }} 70% {{ transform:scale(1.08); }} 100% {{ transform:scale(1); opacity:1; }} }}
@keyframes spinIn {{ from {{ transform:rotate(-90deg) scale(.8); opacity:0; }} to {{ transform:none; opacity:1; }} }}
.fu {{ animation:fadeUp .55s cubic-bezier(.2,.7,.2,1) both; }}
.d1 {{ animation-delay:.06s; }} .d2 {{ animation-delay:.12s; }} .d3 {{ animation-delay:.18s; }} .d4 {{ animation-delay:.24s; }} .d5 {{ animation-delay:.3s; }}

/* ---------- components ---------- */
.pl-kicker {{ font-size:.72rem; font-weight:600; letter-spacing:.16em; text-transform:uppercase; color:{GREEN}; }}
.pl-title {{ font-family:'Inter Tight','Inter',sans-serif; font-weight:600; font-size:2.3rem; letter-spacing:-.04em; line-height:1.05; color:{INK}; margin:.25rem 0 .4rem; }}
.pl-sub {{ color:{MUTE}; font-size:1.02rem; max-width:720px; line-height:1.5; }}
.pl-card {{ background:#fff; border-radius:20px; padding:20px 22px; box-shadow:0 1px 2px rgba(14,26,20,.04), 0 8px 24px rgba(14,26,20,.05);
  transition:transform .25s ease, box-shadow .25s ease; animation:fadeUp .55s cubic-bezier(.2,.7,.2,1) both; height:100%; }}
.pl-card:hover {{ transform:translateY(-3px); box-shadow:0 2px 4px rgba(14,26,20,.05), 0 16px 36px rgba(14,26,20,.09); }}
.pl-card.sand {{ background:{SAND}; box-shadow:none; }}
.pl-card.forest {{ background:linear-gradient(150deg,{FOREST2},{FOREST}); color:{PAPER}; }}
.pl-card.forest .pl-kicker {{ color:{LIME}; }}
.pl-stat .v {{ font-family:'Inter Tight','Inter',sans-serif; font-weight:600; font-size:2rem; letter-spacing:-.04em; line-height:1.05; }}
.pl-stat .k {{ font-size:.82rem; color:{MUTE}; margin-top:4px; }}
.pl-card.forest .pl-stat .k, .pl-card.forest .k {{ color:rgba(247,245,239,.7); }}
.pl-bar {{ height:8px; background:{SAND}; border-radius:99px; overflow:hidden; }}
.pl-bar i {{ display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,{GREEN},#2B8A5E); animation:grow 1.1s cubic-bezier(.2,.7,.2,1) both; }}
.pl-bar.lime {{ background:rgba(255,255,255,.14); }} .pl-bar.lime i {{ background:linear-gradient(90deg,{LIME},#E9FBB8); }}
.pl-bar.full i {{ background:linear-gradient(90deg,{GREEN} 0%,#3FA874 50%,{GREEN} 100%); background-size:200% 100%; animation:grow 1.1s both, shimmer 2.4s linear infinite; }}
.pl-badge {{ display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:99px; font-size:.74rem; font-weight:600; letter-spacing:.02em; }}
.pl-badge .dot {{ width:7px; height:7px; border-radius:50%; background:currentColor; }}
.pl-badge.live .dot {{ animation:pulse 1.8s infinite; }}
.st-Open {{ background:#E7F1EA; color:{GREEN}; }} .st-Funded {{ background:{LIME}; color:{FOREST}; }}
.st-Delivered {{ background:#DDEFF7; color:#1F5D7A; }} .st-Challenged {{ background:#FFE3D4; color:#B14A1E; }}
.st-Settled {{ background:{FOREST}; color:{LIME}; }} .st-Expired, .st-Defeated {{ background:{SAND}; color:{MUTE}; }}
.st-Defaulted {{ background:#FBD9D2; color:#8E2A18; }} .st-Active {{ background:#E7F1EA; color:{GREEN}; }}
.st-Queued {{ background:#FFF1C7; color:#7A5B00; }} .st-Executed {{ background:{FOREST}; color:{LIME}; }}
.pl-prod {{ background:#fff; border-radius:22px; padding:18px; animation:fadeUp .6s cubic-bezier(.2,.7,.2,1) both;
  box-shadow:0 1px 2px rgba(14,26,20,.04), 0 8px 24px rgba(14,26,20,.05); transition:transform .25s, box-shadow .25s; }}
.pl-prod:hover {{ transform:translateY(-4px); box-shadow:0 18px 40px rgba(14,26,20,.11); }}
.pl-prod .blob {{ height:118px; border-radius:16px; display:flex; align-items:center; justify-content:center; font-size:58px; position:relative; overflow:hidden; }}
.pl-prod .blob span {{ animation:float 4s ease-in-out infinite; display:inline-block; filter:drop-shadow(0 8px 10px rgba(0,0,0,.12)); }}
.pl-prod .name {{ font-family:'Inter Tight','Inter',sans-serif; font-weight:600; font-size:1.15rem; letter-spacing:-.02em; margin-top:12px; }}
.pl-prod .meta {{ color:{MUTE}; font-size:.8rem; }}
.pl-prod .price {{ font-family:'Inter Tight','Inter',sans-serif; font-weight:600; font-size:1.35rem; letter-spacing:-.03em; }}
.pl-prod .ref {{ color:{MUTE}; text-decoration:line-through; font-size:.82rem; margin-left:6px; }}
.pl-save {{ background:{LIME}; color:{FOREST}; font-weight:700; font-size:.72rem; padding:3px 8px; border-radius:99px; position:absolute; top:10px; right:10px; animation:pop .5s .3s both; }}
.pl-row {{ display:flex; justify-content:space-between; align-items:center; gap:10px; }}
.pl-muted {{ color:{MUTE}; }} .pl-small {{ font-size:.84rem; }} .pl-tiny {{ font-size:.74rem; }}
.pl-hash {{ font-family:ui-monospace,'SFMono-Regular',Menlo,monospace; font-size:.76rem; background:{SAND}; padding:2px 7px; border-radius:6px; color:{INK}; }}
.pl-steps {{ display:flex; align-items:center; gap:0; margin:6px 0 4px; }}
.pl-steps .s {{ display:flex; flex-direction:column; align-items:center; gap:6px; min-width:74px; animation:fadeUp .5s both; }}
.pl-steps .c {{ width:30px; height:30px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:.8rem; font-weight:700;
  background:{SAND}; color:{MUTE}; transition:all .3s; }}
.pl-steps .s.done .c {{ background:{GREEN}; color:#fff; }}
.pl-steps .s.now .c {{ background:{FOREST}; color:{LIME}; animation:pulse 1.8s infinite, spinIn .5s both; }}
.pl-steps .s.bad .c {{ background:#FFE3D4; color:#B14A1E; }}
.pl-steps .l {{ font-size:.72rem; color:{MUTE}; font-weight:600; }}
.pl-steps .s.now .l {{ color:{INK}; }}
.pl-steps .ln {{ flex:1; height:3px; background:{SAND}; border-radius:3px; margin-bottom:22px; position:relative; overflow:hidden; }}
.pl-steps .ln.done::after {{ content:""; position:absolute; inset:0; background:{GREEN}; animation:grow .8s both; }}
.pl-feed {{ display:flex; gap:10px; padding:8px 0; border-bottom:1px solid rgba(247,245,239,.10); animation:fadeUp .4s both; }}
.pl-feed .ic {{ width:26px; height:26px; flex:none; border-radius:8px; background:rgba(212,242,122,.14); display:flex; align-items:center; justify-content:center; font-size:.8rem; }}
.pl-feed .t {{ font-size:.78rem; line-height:1.35; color:rgba(247,245,239,.86); }}
.pl-feed .d {{ font-size:.66rem; color:rgba(247,245,239,.45); }}
.pl-check {{ display:flex; gap:10px; align-items:flex-start; padding:10px 0; border-bottom:1px solid {SAND}; animation:fadeUp .45s both; }}
.pl-check .ok {{ width:24px; height:24px; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center; font-size:.8rem; font-weight:700; animation:pop .45s both; }}
.pl-check .ok.y {{ background:{GREEN}; color:#fff; }} .pl-check .ok.n {{ background:#E5533D; color:#fff; }}
.pl-split {{ display:flex; height:16px; border-radius:99px; overflow:hidden; }}
.pl-split i {{ display:block; height:100%; animation:grow 1s cubic-bezier(.2,.7,.2,1) both; }}
.pl-legend {{ display:flex; flex-wrap:wrap; gap:6px 16px; margin-top:10px; font-size:.78rem; color:{MUTE}; }}
.pl-legend b {{ color:{INK}; font-weight:600; }}
.pl-legend span::before {{ content:""; display:inline-block; width:9px; height:9px; border-radius:3px; margin-right:6px; background:var(--c); vertical-align:-1px; }}
.pl-empty {{ text-align:center; padding:38px 20px; color:{MUTE}; background:#fff; border-radius:20px; border:1.5px dashed {STONE}; }}
.pl-empty .e {{ font-size:2.2rem; animation:float 3s ease-in-out infinite; display:inline-block; }}
.pl-vote {{ position:relative; height:12px; border-radius:99px; background:{SAND}; overflow:visible; }}
.pl-vote i {{ position:absolute; left:0; top:0; bottom:0; border-radius:99px; background:{GREEN}; animation:grow 1s both; }}
.pl-vote b {{ position:absolute; top:-5px; bottom:-5px; width:2px; background:{INK}; }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def header(kicker: str, title: str, sub: str = ""):
    st.markdown(f"""<div class="fu"><div class="pl-kicker">{kicker}</div>
    <div class="pl-title">{title}</div>{f'<div class="pl-sub">{sub}</div>' if sub else ''}</div>""",
                unsafe_allow_html=True)
    st.write("")


def badge(state: str, live: bool | None = None) -> str:
    live = state in ("Open", "Funded", "Delivered", "Challenged", "Active", "Queued") if live is None else live
    return f'<span class="pl-badge st-{state} {"live" if live else ""}"><span class="dot"></span>{state}</span>'


def bar(frac: float, style: str = "") -> str:
    pct = max(0.0, min(1.0, frac)) * 100
    cls = "full" if pct >= 99.99 else ""
    return f'<div class="pl-bar {style} {cls}"><i style="width:{pct:.1f}%"></i></div>'


def stat(value: str, label: str, color: str = "inherit") -> str:
    return f'<div class="pl-stat"><div class="v" style="color:{color}">{value}</div><div class="k">{label}</div></div>'


def card(inner: str, cls: str = "", delay: int = 0, style: str = "") -> None:
    st.markdown(f'<div class="pl-card {cls} d{delay}" style="{style}">{inner}</div>', unsafe_allow_html=True)


def steps(agreement) -> str:
    order = ["Open", "Funded", "Delivered", "Settled"]
    s = agreement.state
    labels = {"Open": "Open", "Funded": "Funded", "Delivered": "Delivered", "Settled": "Settled"}
    bad = s in ("Expired", "Defaulted")
    if s == "Challenged":
        cur = 2
    elif bad:
        cur = 0 if s == "Expired" else 1
    else:
        cur = order.index(s)
    out = ['<div class="pl-steps">']
    for i, k in enumerate(order):
        if i:
            out.append(f'<div class="ln {"done" if i <= cur and not (bad and i > cur) else ""}"></div>')
        if bad and i == cur + 1:
            cls, sym, lab = "bad", "!", s
        elif i < cur or (i == cur and s == "Settled"):
            cls, sym, lab = "done", "✓", labels[k]
        elif i == cur:
            cls, sym, lab = ("bad", "!", "Challenged") if s == "Challenged" else ("now", str(i + 1), labels[k])
        else:
            cls, sym, lab = "", str(i + 1), labels[k]
        out.append(f'<div class="s {cls}" style="animation-delay:{i*0.07:.2f}s"><div class="c">{sym}</div><div class="l">{lab}</div></div>')
    out.append("</div>")
    return "".join(out)


def split_bar(parts: list[tuple[str, float, str]]) -> str:
    total = sum(v for _, v, _ in parts) or 1
    segs = "".join(f'<i style="width:{v/total*100:.2f}%;background:{c};animation-delay:{i*0.08:.2f}s"></i>'
                   for i, (_, v, c) in enumerate(parts))
    leg = "".join(f'<span style="--c:{c}">{esc(n)} <b>{v/total*100:.0f}%</b></span>' for n, v, c in parts)
    return f'<div class="pl-split">{segs}</div><div class="pl-legend">{leg}</div>'


def empty(emoji: str, text: str):
    st.markdown(f'<div class="pl-empty fu"><div class="e">{emoji}</div><div style="margin-top:8px">{text}</div></div>',
                unsafe_allow_html=True)


PLOTLY_LAYOUT = dict(
    font=dict(family="Inter, sans-serif", color=INK, size=12),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=30, b=10),
    hoverlabel=dict(bgcolor="#fff", bordercolor=SAND, font=dict(family="Inter", color=INK)),
    colorway=[GREEN, APRICOT, MINT, "#C9A56B", LIME, FOREST],
    transition=dict(duration=600, easing="cubic-in-out"),
)


def style_fig(fig, height=320, **kw):
    fig.update_layout(**PLOTLY_LAYOUT, height=height, **kw)
    fig.update_xaxes(gridcolor="rgba(14,26,20,.06)", zeroline=False, linecolor=STONE)
    fig.update_yaxes(gridcolor="rgba(14,26,20,.06)", zeroline=False, linecolor=STONE)
    return fig


PROD_COLORS = {"Vegetables": ("#FDE6DF", "#FBD3C6"), "Fruit": ("#F1F8D8", "#E2F2B5"), "Staples": ("#F4ECDC", "#E9DCC0"),
               "Dairy": ("#E5F4EC", "#CDEBDB")}
