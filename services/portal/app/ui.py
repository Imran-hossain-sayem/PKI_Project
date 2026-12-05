"""Shared layout for the Dhrubotara portal (Phase 9a). Server-rendered HTML, no JavaScript.

nginx sends Content-Security-Policy "default-src 'self'": no inline style or script is allowed, so every style is
in /static/portal.css and every element is styled by class. All text from users or files goes through esc().
"""
import html

from app.store import ROLES

esc = html.escape

CSS = """
:root{--ink:#16213a;--ink2:#4a5672;--line:#e3e7ef;--bg:#f5f7fb;--card:#fff;--brand:#16213a;--accent:#1e5aa8;
--accent2:#174a8b;--good:#1e7b3a;--goodbg:#e7f6ec;--bad:#b3261e;--badbg:#fdeaea;--warn:#9a6700;--warnbg:#fff4dc}
*{box-sizing:border-box}
html{font-size:16px}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg);line-height:1.5}
a{color:var(--accent)}
code{word-break:break-all;font-size:.85rem}
.top{background:#fff;border-bottom:1px solid var(--line)}
.top .in{max-width:1120px;margin:0 auto;padding:.7rem 1.2rem;display:flex;align-items:center;gap:1.4rem;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:.65rem;text-decoration:none;color:var(--ink)}
.logo{width:38px;height:38px;border-radius:9px;background:var(--brand);color:#fff;display:grid;place-items:center;font-weight:800;font-size:1.15rem}
.bname{font-weight:800;letter-spacing:.02em;line-height:1.1}
.bsub{font-size:.66rem;letter-spacing:.12em;color:var(--ink2);text-transform:uppercase}
.nav{display:flex;gap:1.1rem;flex-wrap:wrap;flex:1}
.nav a{color:var(--ink);text-decoration:none;font-size:.92rem;padding:.2rem 0;border-bottom:2px solid transparent}
.nav a:hover,.nav a.on{border-bottom-color:var(--accent)}
.side{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap}
.who{font-size:.85rem;color:var(--ink2)}
.tag{background:var(--brand);color:#fff;font-size:.66rem;font-weight:700;letter-spacing:.06em;padding:.2rem .45rem;border-radius:5px;text-transform:uppercase}
.btn{display:inline-block;border:1px solid var(--ink);background:#fff;color:var(--ink);padding:.42rem .9rem;border-radius:8px;
font-size:.88rem;font-weight:600;text-decoration:none;cursor:pointer;font-family:inherit}
.btn.primary{background:var(--brand);border-color:var(--brand);color:#fff}
.btn.blue{background:var(--accent);border-color:var(--accent);color:#fff}
.btn.full{width:100%;padding:.75rem;font-size:1rem}
.btn:hover{filter:brightness(1.08)}
form.inline{display:inline;margin:0}
main{max-width:1120px;margin:0 auto;padding:1.6rem 1.2rem 3rem}
.labnote{background:#eef3fb;border:1px solid #d3e0f3;color:#23406e;font-size:.84rem;padding:.45rem .8rem;border-radius:8px;margin-bottom:1.2rem}
.hero{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:2rem;align-items:center;padding:1.2rem 0 1.6rem}
.hero h1{font-size:2.3rem;line-height:1.15;margin:.2rem 0 .8rem}
.hero p{color:var(--ink2);font-size:1.05rem;margin:0 0 1.2rem}
.hero .actions{display:flex;gap:.7rem;flex-wrap:wrap}
.trustcard{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.2rem 1.3rem;box-shadow:0 6px 24px rgba(22,33,58,.06)}
.trustcard h3{margin:.1rem 0 .6rem;font-size:1rem}
.trustcard ul{margin:0;padding-left:1.1rem;color:var(--ink2);font-size:.92rem}
.grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem;margin:1rem 0 1.6rem}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.2rem 1.3rem}
.card h2,.card h3{margin:.1rem 0 .5rem}
.card h2{font-size:1.15rem}
.card h3{font-size:1rem}
.card p{color:var(--ink2);margin:.3rem 0 .8rem;font-size:.94rem}
.kicker{font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;color:var(--accent);font-weight:700}
.authwrap{display:flex;justify-content:center;padding:1rem 0 2rem}
.auth{width:100%;max-width:470px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:1.8rem 2rem 1.5rem;box-shadow:0 10px 36px rgba(22,33,58,.08)}
.auth .logo{margin:0 auto .8rem}
.auth h1{text-align:center;font-size:1.5rem;margin:.2rem 0 .3rem}
.auth .sub{text-align:center;color:var(--ink2);font-size:.9rem;margin:0 0 1.3rem}
.auth .foot{text-align:center;font-size:.88rem;color:var(--ink2);margin:1rem 0 0}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:.9rem}
.field{margin:0 0 .95rem}
.field label{display:block;font-weight:600;font-size:.86rem;margin:0 0 .3rem}
.req{color:var(--bad)}
.field input[type=text],.field input[type=email],.field input[type=password],.field input[type=tel],.field input[type=file]{
width:100%;padding:.62rem .75rem;border:1px solid #cfd6e3;border-radius:9px;font-size:.95rem;font-family:inherit;background:#fbfcfe}
.field input:focus{outline:2px solid #9cc0f0;border-color:var(--accent);background:#fff}
.hint{font-size:.78rem;color:var(--ink2);margin-top:.25rem}
.check{display:flex;gap:.5rem;align-items:flex-start;font-size:.85rem;color:var(--ink2);margin:.2rem 0 1rem}
.msg{border-radius:9px;padding:.6rem .85rem;font-size:.9rem;margin:0 0 1rem;border:1px solid}
.msg.err{background:var(--badbg);border-color:#efb9b5;color:#7c1b15}
.msg.ok{background:var(--goodbg);border-color:#a9dcb8;color:#14532a}
.msg.info{background:#eef3fb;border-color:#d3e0f3;color:#23406e}
.dash{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:1rem;align-items:start}
.dhead{display:flex;justify-content:space-between;align-items:flex-end;gap:1rem;flex-wrap:wrap;margin-bottom:1rem}
.dhead h1{margin:0;font-size:1.6rem}
.dhead p{margin:.2rem 0 0;color:var(--ink2)}
table.t{width:100%;border-collapse:collapse;font-size:.92rem}
table.t th{text-align:left;font-size:.75rem;letter-spacing:.06em;text-transform:uppercase;color:var(--ink2);border-bottom:1px solid var(--line);padding:.5rem .5rem}
table.t td{border-bottom:1px solid var(--line);padding:.6rem .5rem;vertical-align:middle}
table.t td.act{white-space:nowrap;text-align:right}
table.kv{border-collapse:collapse;font-size:.9rem;width:100%}
table.kv th{text-align:left;color:var(--ink2);font-weight:600;padding:.3rem .8rem .3rem 0;vertical-align:top;width:42%}
table.kv td{padding:.3rem 0;vertical-align:top}
.pill{display:inline-block;font-size:.75rem;font-weight:700;padding:.12rem .5rem;border-radius:20px}
.pill.good{background:var(--goodbg);color:var(--good)}
.pill.warn{background:var(--warnbg);color:var(--warn)}
.empty{color:var(--ink2);font-size:.94rem;padding:.8rem 0}
.box{border-radius:12px;padding:1rem 1.2rem;margin:1rem 0;border:2px solid}
.GREEN{background:var(--goodbg);border-color:var(--good)}.RED{background:var(--badbg);border-color:var(--bad)}
.AMBER{background:var(--warnbg);border-color:var(--warn)}.v{font-size:1.4rem;font-weight:800}
.narrow{max-width:700px}
.steps{padding-left:1.2rem;color:var(--ink2)}
footer{border-top:1px solid var(--line);background:#fff;color:var(--ink2);font-size:.8rem}
footer .in{max-width:1120px;margin:0 auto;padding:1rem 1.2rem;display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap}
@media (max-width:820px){.hero,.dash,.grid3,.grid2{grid-template-columns:minmax(0,1fr)}.hero h1{font-size:1.8rem}.row2{grid-template-columns:1fr;gap:0}.auth{padding:1.4rem 1.1rem}
.top .in{gap:.7rem}.nav{order:3;flex-basis:100%;gap:.9rem}.side{margin-left:auto}}
"""

NAV = [("/", "Home", "home"), ("/verify", "Verify a report", "verify"), ("/trust", "Certificates & trust", "trust")]


def logout_form(csrf: str) -> str:
    return (f'<form class="inline" method="post" action="/logout"><input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<button class="btn" type="submit">Sign out</button></form>')


def page(title: str, body: str, *, user=None, csrf: str = "", active: str = "") -> str:
    links = "".join(f'<a href="{h}"{" class=on" if k == active else ""}>{t}</a>' for h, t, k in NAV)
    if user is not None:
        rname, rhome = ROLES[user["role"]]
        links += f'<a href="{rhome}"{" class=on" if active == "account" else ""}>My dashboard</a>'
        side = (f'<span class="who">{esc(user["full_name"])}</span><span class="tag">{esc(rname)}</span>'
                + logout_form(csrf))
    else:
        side = '<a class="btn" href="/login">Sign in</a><a class="btn primary" href="/register">Create account</a>'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{esc(title)} · Dhrubotara Diagnostics</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/static/portal.css"></head><body>
<header class="top"><div class="in">
<a class="brand" href="/"><span class="logo">D</span><span><span class="bname">DHRUBOTARA DIAGNOSTICS</span><br>
<span class="bsub">PKI-secured laboratory · Dhaka</span></span></a>
<nav class="nav">{links}</nav><div class="side">{side}</div></div></header>
<main>{body}</main>
<footer><div class="in"><span>Dhrubotara Diagnostics Ltd. is a fictional laboratory (CSE487 lab exercise). Every name,
patient and report here is synthetic.</span><span>Connection protected by TLS 1.3 · certificates from the Dhrubotara CA</span></div></footer>
</body></html>"""


def field(name: str, label: str, kind: str = "text", *, value: str = "", required: bool = True, placeholder: str = "",
          hint: str = "", autocomplete: str = "", maxlength: int = 128) -> str:
    req = ' <span class="req">*</span>' if required else ""
    attrs = f' required' if required else ""
    if autocomplete:
        attrs += f' autocomplete="{autocomplete}"'
    val = f' value="{esc(value)}"' if value and kind != "password" else ""
    h = f'<div class="hint">{hint}</div>' if hint else ""
    return (f'<div class="field"><label for="{name}">{label}{req}</label>'
            f'<input id="{name}" name="{name}" type="{kind}" placeholder="{esc(placeholder)}" maxlength="{maxlength}"'
            f'{val}{attrs}>{h}</div>')


def messages(errors: list[str] | None = None, ok: str = "", info: str = "") -> str:
    out = "".join(f'<div class="msg err">{esc(e)}</div>' for e in (errors or []))
    if ok:
        out += f'<div class="msg ok">{esc(ok)}</div>'
    if info:
        out += f'<div class="msg info">{esc(info)}</div>'
    return out
