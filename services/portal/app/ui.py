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
.top .in{max-width:1240px;margin:0 auto;padding:.7rem 1.2rem;display:flex;align-items:center;gap:1.4rem;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:.65rem;text-decoration:none;color:var(--ink)}
.logo{width:38px;height:38px;border-radius:9px;background:var(--brand);color:#fff;display:grid;place-items:center;font-weight:800;font-size:1.15rem}
.bname{font-weight:800;letter-spacing:.02em;line-height:1.1}
.bsub{font-size:.66rem;letter-spacing:.12em;color:var(--ink2);text-transform:uppercase}
.nav{display:flex;gap:.95rem;flex-wrap:wrap;flex:1}
.nav a{color:var(--ink);text-decoration:none;font-size:.88rem;white-space:nowrap;padding:.2rem 0;border-bottom:2px solid transparent}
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
select,input.sm{padding:.35rem .5rem;border:1px solid #cfd6e3;border-radius:8px;font-family:inherit;font-size:.86rem;background:#fbfcfe;max-width:100%}
input.sm{width:15rem}
.btn.sm{padding:.25rem .65rem;font-size:.8rem}
.btn.link{border:0;background:none;color:var(--bad);padding:0 .2rem;font-size:.8rem;text-decoration:underline}
.share{display:flex;gap:.4rem;align-items:center;flex-wrap:wrap;margin:.35rem 0 0}
.muted{color:var(--ink2);font-size:.84rem}
.chips{display:flex;gap:.35rem;flex-wrap:wrap;align-items:center}
.chip{display:inline-flex;align-items:center;gap:.2rem;background:#eef3fb;border:1px solid #d3e0f3;border-radius:20px;padding:.1rem .5rem;font-size:.8rem}
.pill.grey{background:#eceff4;color:#4a5672}.pill.bad{background:var(--badbg);color:var(--bad)}
.steps{padding-left:1.2rem;color:var(--ink2)}
footer{border-top:1px solid var(--line);background:#fff;color:var(--ink2);font-size:.8rem}
footer .in{max-width:1120px;margin:0 auto;padding:1rem 1.2rem;display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap}
.secbar{background:#0f1f3d;color:#cfd8ea;font-size:.76rem}
.secbar .in{max-width:1180px;margin:0 auto;padding:.35rem 1.2rem;display:flex;gap:1.1rem;flex-wrap:wrap;align-items:center}
.secbar b{color:#fff;letter-spacing:.06em}.sbi{display:inline-flex;align-items:center;gap:.35rem}
.sd{width:8px;height:8px;border-radius:50%;background:#9aa4b5;display:inline-block}.sd.ok{background:#0aac23}.sd.warn{background:#fbb315}.sd.bad{background:#dc3c3d}
.console{display:grid;grid-template-columns:230px minmax(0,1fr);gap:1.2rem;align-items:start}
.cside{background:#fff;border:1px solid var(--line);border-radius:14px;padding:1rem;position:sticky;top:1rem}
.cside .av{width:44px;height:44px;border-radius:10px;background:var(--brand);color:#fff;display:grid;place-items:center;font-weight:800;font-size:1.2rem}
.cside .nm{font-weight:700;margin:.5rem 0 .2rem}.cside .enc{font-size:.72rem;color:var(--good);margin:.5rem 0 .7rem}
.cside nav{display:flex;flex-direction:column;gap:.15rem;border-top:1px solid var(--line);padding-top:.6rem}
.cside nav a{color:var(--ink);text-decoration:none;padding:.5rem .6rem;border-radius:8px;font-size:.9rem}
.cside nav a:hover{background:#eef3fb}.cside nav a.on{background:var(--brand);color:#fff;font-weight:600}
.report{display:grid;grid-template-columns:250px minmax(0,1fr);gap:1.2rem;align-items:start}
.rside{background:#fff;border:1px solid var(--line);border-radius:14px;padding:.9rem;position:sticky;top:1rem;max-height:92vh;overflow:auto;font-size:.84rem}
.rs{margin:.55rem 0}.rsn{font-weight:700;color:var(--ink)}.rsn span{color:var(--accent);font-variant-numeric:tabular-nums;margin-right:.2rem}
.rs a{display:block;color:var(--ink2);text-decoration:none;padding:.18rem 0 .18rem .9rem;border-left:2px solid var(--line)}
.rs a:hover{color:var(--accent)}.rs a.on{color:var(--accent);border-left-color:var(--accent);font-weight:600}
article.doc{padding:1.4rem 1.6rem;overflow-x:auto}article.doc h1{font-size:1.45rem;margin-top:0}article.doc h2{font-size:1.15rem;margin-top:1.6rem;border-bottom:1px solid var(--line);padding-bottom:.3rem}
article.doc h3{font-size:1rem}article.doc table{border-collapse:collapse;font-size:.84rem;margin:.6rem 0 1rem;display:block;overflow-x:auto}
article.doc th,article.doc td{border:1px solid var(--line);padding:.35rem .55rem;text-align:left;vertical-align:top}article.doc th{background:#f6f8fb}
article.doc pre{background:#0f1f3d;color:#e2e8f0;padding:.8rem;border-radius:8px;overflow:auto;font-size:.78rem}
article.doc code{background:#f1f4f9;padding:.05rem .25rem;border-radius:4px}article.doc pre code{background:none;padding:0}
article.doc blockquote{border-left:3px solid var(--accent);margin:.8rem 0;padding:.2rem .9rem;color:var(--ink2);background:#f6f8fb}
a.nolink{color:inherit;text-decoration:none;pointer-events:none}
.grid3.tight{margin:.4rem 0}.grid3.tight h3{font-size:.95rem;margin:.2rem 0}.grid3.tight p{font-size:.88rem;color:var(--ink2)}
svg.diagram{width:100%;height:auto;display:block}
@media (max-width:980px){.console,.report{grid-template-columns:minmax(0,1fr)}.cside,.rside{position:static;max-height:none}}
@media (max-width:820px){.hero,.dash,.grid3,.grid2{grid-template-columns:minmax(0,1fr)}.hero h1{font-size:1.8rem}.row2{grid-template-columns:1fr;gap:0}.auth{padding:1.4rem 1.1rem}
.top .in{gap:.7rem}.nav{order:3;flex-basis:100%;gap:.9rem}.side{margin-left:auto}}
"""

NAV = [("/", "Home", "home"), ("/about", "About", "about"), ("/verify", "Verify Report", "verify"),
       ("/branches", "Branches", "branches"), ("/trust", "Certificates", "trust"), ("/project", "Project Report", "project"),
       ("/evidence", "Evidence", "evidence")]

MENUS = {  # signed-in console menus (role -> [(path, label)])
    "patient": [("/patient", "My reports"), ("/verify", "Check a PDF report"), ("/trust", "Certificates & trust")],
    "doctor": [("/doctor", "Shared reports"), ("/verify", "Check a PDF report")],
    "lab_staff": [("/staff", "Release desk"), ("/verify", "Check a PDF report")],
    "branch_staff": [("/branch", "Branch portal")],
    "security_admin": [("/admin", "Security overview"), ("/admin/pki", "PKI & CA"), ("/admin/comms", "Secure communication"),
                       ("/admin/signatures", "Digital signatures"), ("/admin/monitoring", "Security monitoring"),
                       ("/admin/portal", "Accounts & audit log"), ("/evidence", "Tests & evidence")],
}


def console(user, path: str, body: str) -> str:
    rname = ROLES[user["role"]][0]
    links = "".join(f'<a href="{h}"{" class=on" if h == path else ""}>{esc(t)}</a>' for h, t in MENUS[user["role"]])
    return (f'<div class="console"><aside class="cside"><div class="av">{esc(user["full_name"][:1].upper())}</div>'
            f'<div class="nm">{esc(user["full_name"])}</div><span class="tag">{esc(rname)}</span>'
            f'<div class="enc">● Session encrypted (TLS 1.3)</div><nav>{links}</nav></aside><div>{body}</div></div>')


def logout_form(csrf: str) -> str:
    return (f'<form class="inline" method="post" action="/logout"><input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<button class="btn" type="submit">Sign out</button></form>')


def page(title: str, body: str, *, user=None, csrf: str = "", active: str = "", branch_pc: bool = False,
         status: list | None = None, soc_css: bool = False) -> str:
    links = "".join(f'<a href="{h}"{" class=on" if k == active else ""}>{t}</a>' for h, t, k in NAV)
    if branch_pc:  # upload.dhrubotara.test: only the branch sign-in and branch page are routed here (mTLS vhost)
        links = '<a href="/branch" class=on>Branch portal</a>'
        side = (f'<span class="who">{esc(user["full_name"])}</span><span class="tag">Branch staff</span>{logout_form(csrf)}'
                if user is not None else '<span class="tag">Branch PC</span>')
    elif user is not None:
        rname, rhome = ROLES[user["role"]]
        side = (f'<a class="btn primary" href="{rhome}">My dashboard</a><span class="who">{esc(user["full_name"])}</span>'
                f'<span class="tag">{esc(rname)}</span>' + logout_form(csrf))
    else:
        side = '<a class="btn" href="/login">Sign in</a><a class="btn primary" href="/register">Create account</a>'
    bar = ""
    if status:
        bar = ('<div class="secbar"><div class="in"><b>SECURITY STATUS</b><span class="sbi">Isolated lab (.test)</span>'
               + "".join(f'<span class="sbi"><span class="sd {esc(s)}" aria-hidden="true"></span>{esc(k)}: {esc(v)}</span>'
                         for k, v, s in status) + "</div></div>")
    soc_link = '<link rel="stylesheet" href="/static/soc.css">' if soc_css else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{esc(title)} · Dhrubotara Diagnostics</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/static/portal.css">{soc_link}</head><body>
{bar}<header class="top"><div class="in">
<a class="brand" href="{"/branch" if branch_pc else "/"}"><span class="logo">D</span><span><span class="bname">DHRUBOTARA DIAGNOSTICS</span><br>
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
