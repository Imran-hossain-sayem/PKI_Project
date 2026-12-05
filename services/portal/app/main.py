"""Dhrubotara portal (lab). Fictional organization, synthetic data only.

One application for the public site and the signed-in portals (Phase 9a, D-36):
  public       GET /  /trust  /verify  POST /verify (report check, Phase 6 / R8: no account needed, a doctor or
               employer only needs the PDF)
  accounts     GET/POST /register (patients only; no one can register as staff)   GET/POST /login   POST /logout
  patient      GET /patient (own reports)   GET /reports/<R-nnnn>.pdf (only reports granted to this account)
               GET /patient/reports/<R-nnnn>/verify (signature + revocation check of the server's copy)
  staff roles  GET /doctor  /staff  /branch  /admin (role-checked; their tools arrive in Phase 9b / 9c)
Every page checks the role on the server. Security events go to the hash-chained audit log (store.audit).
Accounts for doctors and staff are created by an administrator with the CLI (app/admin.py), never by sign-up.
Report verification logic: app/reportcheck.py. Verify events: /var/log/dhrubotara/verify-events.jsonl.
"""
import html
import json
import os
import re
import secrets
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from app import reportcheck, security as sec, store
from app.store import ROLES, audit
from app.ui import CSS, esc, field, messages, page

REPORTS = os.environ.get("REPORTS_DIR", "/reports")
LOG = "/var/log/dhrubotara/verify-events.jsonl"
ID_RE = re.compile(r"^R-[0-9]{4}$")
NEXT_RE = re.compile(r"^/[A-Za-z0-9/_.\-]*$")
NO_STORE = {"Cache-Control": "no-store"}

app = FastAPI(title="Dhrubotara portal (lab)", docs_url=None, redoc_url=None, openapi_url=None)
store.init()


def log_event(**fields) -> None:
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **fields}) + "\n")
    except OSError:
        pass


# ---- request context: who is signed in, CSRF binding -------------------------------------------------------

class Ctx:
    def __init__(self, request: Request):
        self.request = request
        self.ip = request.headers.get("x-forwarded-for", "") or (request.client.host if request.client else "")
        self.db = store.connect()
        self.key = store.meta(self.db, "csrf_key")
        self.user = None
        self.session_hash = ""
        self.new_anon = ""
        tok = request.cookies.get(sec.SESSION_COOKIE, "")
        if tok and len(tok) < 100:
            th = sec.token_hash(tok)
            row = self.db.execute("SELECT s.created_at, s.last_seen, u.* FROM sessions s JOIN users u ON u.id = s.user_id "
                                  "WHERE s.token_hash=?", (th,)).fetchone()
            t = store.now()
            if row and not row["disabled"] and t - row["last_seen"] <= sec.IDLE_SEC and t - row["created_at"] <= sec.ABSOLUTE_SEC:
                self.user, self.session_hash = row, th
                if t - row["last_seen"] > 30:
                    self.db.execute("UPDATE sessions SET last_seen=? WHERE token_hash=?", (t, th))
            elif row:
                self.db.execute("DELETE FROM sessions WHERE token_hash=?", (th,))
                audit("auth.session.expired", user_id=row["id"], ip=self.ip)
        self.anon = request.cookies.get(sec.ANON_COOKIE, "")
        if not self.user and not (self.anon and len(self.anon) < 100):
            self.anon = self.new_anon = secrets.token_urlsafe(24)

    @property
    def binding(self) -> str:
        return f"s:{self.session_hash}" if self.user else f"a:{self.anon}"

    @property
    def csrf(self) -> str:
        return sec.csrf_for(self.key, self.binding)

    def post_ok(self, form) -> bool:
        origin = self.request.headers.get("origin")
        host = self.request.headers.get("host", "")
        if origin is not None and origin != f"https://{host}":
            return False
        return sec.csrf_ok(self.key, self.binding, str(form.get("csrf", "")))

    def html(self, title: str, body: str, status: int = 200, active: str = "") -> HTMLResponse:
        r = HTMLResponse(page(title, body, user=self.user, csrf=self.csrf, active=active), status_code=status,
                         headers=NO_STORE)
        return self.finish(r)

    def finish(self, r: Response) -> Response:
        if self.new_anon:
            r.set_cookie(sec.ANON_COOKIE, self.new_anon, secure=True, httponly=True, samesite="strict", path="/")
        self.db.close()
        return r

    def redirect(self, to: str) -> Response:
        return self.finish(RedirectResponse(to, status_code=303, headers=NO_STORE))


def forbidden(cx: Ctx, what: str) -> Response:
    audit("access.denied", user_id=cx.user["id"], role=cx.user["role"], path=cx.request.url.path, ip=cx.ip)
    body = (f'<div class="card narrow"><div class="kicker">Access denied</div><h2>This page is not for your role</h2>'
            f'<p>{esc(what)}</p><p>Your account is <b>{esc(ROLES[cx.user["role"]][0])}</b>. '
            f'The attempt has been recorded in the security log.</p>'
            f'<a class="btn primary" href="{ROLES[cx.user["role"]][1]}">Go to my dashboard</a></div>')
    return cx.html("Access denied", body, status=403)


def guard(cx: Ctx, *roles: str) -> Response | None:
    """None if the signed-in user has one of the roles; otherwise the response to send."""
    if cx.user is None:
        return cx.redirect("/login?next=" + quote(cx.request.url.path))
    if cx.user["role"] not in roles:
        return forbidden(cx, "Each account only sees the features its role needs (least privilege).")
    return None


# ---- public pages ------------------------------------------------------------------------------------------

@app.get("/healthz")
def healthz() -> dict:
    return {"service": "portal-app", "status": "ok", "phase": "9a"}


@app.get("/static/portal.css")
@app.get("/static/verify.css")
def css():
    return Response(CSS, media_type="text/css", headers={"Cache-Control": "max-age=300"})


@app.get("/")
def index(request: Request):
    if "application/json" in request.headers.get("accept", ""):
        return {"service": "portal-app", "host": request.headers.get("host", ""),
                "message": "Fictional organization, synthetic data only. Doctors: check a report at /verify"}
    cx = Ctx(request)
    start = (f'<a class="btn primary" href="{ROLES[cx.user["role"]][1]}">Go to my dashboard</a>' if cx.user else
             '<a class="btn primary" href="/register">Create patient account</a><a class="btn" href="/login">Sign in</a>')
    body = f"""
<div class="labnote">Fictional laboratory, CSE487 lab exercise. Every report and name here is synthetic.</div>
<section class="hero"><div>
<div class="kicker">Diagnostic reports you can trust</div>
<h1>Your results, signed by your pathologist and checkable by anyone.</h1>
<p>Every Dhrubotara report is digitally signed by the pathologist who approved it and protected by our own certificate
authority. Patients download their reports after signing in; doctors and employers can check any report in one step.</p>
<div class="actions">{start}<a class="btn" href="/verify">Verify a report</a></div></div>
<div class="trustcard"><h3>Is this website really Dhrubotara's?</h3><ul>
<li>Look for the <b>padlock</b> next to the address: the connection is encrypted and the site showed a certificate
issued by Dhrubotara's own certificate authority.</li>
<li>If your browser ever shows a warning on this site, <b>do not click through it</b>: call the lab.</li>
<li>Root certificate fingerprint (SHA-256), to compare with the doctor's guide:<br><code>{esc(os.environ.get("LAB_ROOT_SHA256", "(not set)"))}</code></li>
</ul></div></section>
<section class="grid3">
<div class="card"><div class="kicker">Patients</div><h3>Your reports, only for you</h3>
<p>Create an account, sign in, and download the reports the lab has released to you. Nobody else can open them.</p>
<a href="/register">Create an account</a></div>
<div class="card"><div class="kicker">Doctors and employers</div><h3>Is this report genuine?</h3>
<p>Got a report by e-mail or a messaging app? Upload it and see GENUINE, DO NOT TRUST or CANNOT CONFIRM NOW.</p>
<a href="/verify">Check a report</a></div>
<div class="card"><div class="kicker">Branches</div><h3>Device certificates</h3>
<p><code>upload.dhrubotara.test</code> accepts sample data only from branch PCs that hold their own certificate (mutual TLS).</p>
<a href="/trust">How we protect your data</a></div>
</section>"""
    return cx.html("Home", body, active="home")


def crl_rows() -> str:
    """Public CRL facts. Never fails the page: any problem is shown, not hidden."""
    try:
        from cryptography import x509
        from cryptography.x509.oid import ExtensionOID
        with open(f"{reportcheck.PUB}/crl/issuing-ca.crl.pem", "rb") as f:
            crl = x509.load_pem_x509_crl(f.read())
        num = crl.extensions.get_extension_for_oid(ExtensionOID.CRL_NUMBER).value.crl_number
        nxt = crl.next_update_utc
        state = "fresh" if nxt > datetime.now(timezone.utc) else "STALE: uploads are refused until it is re-signed"
        rows = [("CRL number", f"0x{num:X}"),
                ("Last update", crl.last_update_utc.strftime("%Y-%m-%d %H:%M UTC")),
                ("Next update", nxt.strftime("%Y-%m-%d %H:%M UTC") + f" ({state})"),
                ("Certificates revoked or on hold", str(len(list(crl))))]
    except Exception as e:  # noqa: BLE001  (shown to the reader, not swallowed)
        rows = [("CRL status", f"could not be read ({type(e).__name__})")]
    return "".join(f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>" for k, v in rows)


@app.get("/trust")
def trust(request: Request):
    cx = Ctx(request)
    body = f"""<div class="dhead"><div><div class="kicker">Certificates & trust</div><h1>How Dhrubotara protects your data</h1>
<p>Everything on this page is public. None of it is secret, and you can check it yourself.</p></div></div>
<div class="grid2"><div class="card"><h2>What protects you</h2><ul class="steps">
<li><b>Encrypted connection (HTTPS, TLS 1.3)</b> with a certificate from Dhrubotara's own certificate authority.</li>
<li><b>Signed reports</b>: each PDF is signed by the approving pathologist and timestamped; any change breaks the signature.</li>
<li><b>Revocation</b>: a lost or stolen certificate is put on the revocation list (CRL) and stops being trusted.</li>
<li><b>Branch devices</b> prove who they are with their own certificate before they may upload anything (mutual TLS).</li>
<li><b>Accounts</b>: patients see only their own reports; every sign-in and download is recorded in a tamper-evident log.</li>
</ul></div>
<div class="card"><h2>Certificate information</h2><table class="kv">
<tr><th>Root certificate fingerprint (SHA-256)</th><td><code>{esc(os.environ.get("LAB_ROOT_SHA256", "(not set)"))}</code></td></tr>
<tr><th>Root CA certificate</th><td><a href="http://ca.dhrubotara.test/certs/root-ca.crt">root-ca.crt</a></td></tr>
<tr><th>Issuing CA certificate</th><td><a href="http://ca.dhrubotara.test/certs/issuing-ca.crt">issuing-ca.crt</a></td></tr>
<tr><th>Revocation list (CRL)</th><td><a href="http://ca.dhrubotara.test/crl/issuing-ca.crl">issuing-ca.crl</a></td></tr>
{crl_rows()}
<tr><th>Certificate status (OCSP)</th><td><code>http://ocsp.dhrubotara.test/</code> (stapled to every connection)</td></tr>
</table></div></div>"""
    return cx.html("Certificates & trust", body, active="trust")


# ---- report check (public, Phase 6) -----------------------------------------------------------------------

WORDS = {"GREEN": "GENUINE", "RED": "DO NOT TRUST", "AMBER": "CANNOT CONFIRM NOW"}


def verdict_box(res: dict) -> str:
    notes = "".join(f"<p>{esc(res[k])}</p>" for k in ("signer_note", "tsa_note") if res.get(k))
    who = (f"<p><small>Pathologist: {esc(res.get('signer', ''))} · Signed: {esc(res.get('signed_at', ''))}</small></p>"
           if res.get("signed_at") else "")
    return (f'<div class="box {res["verdict"]}"><div class="v">{WORDS[res["verdict"]]}</div>'
            f'<p>{esc(res["headline"])}</p>{notes}<p><b>{esc(res["advice"])}</b></p>{who}</div>')


def verify_body(res: dict | None) -> str:
    return f"""<div class="narrow"><div class="kicker">For doctors, employers and patients</div>
<h1>Check a Dhrubotara report</h1>
<div class="card"><p>Choose the PDF report you received, then press <b>Check report</b>. Nothing else is needed, and no
account: the check reads the pathologist's signature, the timestamp and the revocation list.</p>
<form method="post" action="/verify" enctype="multipart/form-data">
<div class="field"><input type="file" name="file" accept="application/pdf" required></div>
<button class="btn primary" type="submit">Check report</button></form>
{verdict_box(res) if res else ""}
<p class="hint">Lab phone for questions: see the contact on your referral letter. The file is not stored; only the
result and a fingerprint of the file are logged.</p></div></div>"""


@app.get("/verify", response_class=HTMLResponse)
def verify_form(request: Request):
    cx = Ctx(request)
    return cx.html("Check a report", verify_body(None), active="verify")


@app.post("/verify")
async def verify(request: Request, file: UploadFile = File(...)):
    data = await file.read(reportcheck.MAX_PDF + 1)
    # pyHanko's synchronous API runs its own asyncio loop: do it in a worker thread, not in this event loop.
    res = await run_in_threadpool(reportcheck.check, data)
    log_event(event="report.verify", verdict=res["verdict"], reason=res.get("reason"), signer=res.get("signer"),
              signer_serial=res.get("signer_serial"), pdf_sha256=res.get("pdf_sha256"),
              client=request.headers.get("x-forwarded-for", ""), request_id=request.headers.get("x-request-id", ""))
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse(res)
    cx = Ctx(request)
    return cx.html("Check a report", verify_body(res), active="verify")


# ---- registration (patients only) --------------------------------------------------------------------------

def register_body(cx: Ctx, errors: list[str] | None = None, v: dict | None = None) -> str:
    v = v or {}
    return f"""<div class="authwrap"><div class="auth"><div class="logo">D</div>
<h1>Create Patient Account</h1><p class="sub">Register to access your medical test results securely</p>
{messages(errors)}
<form method="post" action="/register" novalidate><input type="hidden" name="csrf" value="{esc(cx.csrf)}">
{field("full_name", "Full Name", value=v.get("full_name", ""), placeholder="e.g. Md. Tanvir Ahmed", autocomplete="name", maxlength=80)}
<div class="row2">{field("email", "Email Address", "email", value=v.get("email", ""), placeholder="you@example.test", autocomplete="email", maxlength=120)}
{field("phone", "Phone Number", "tel", value=v.get("phone", ""), required=False, placeholder="+880 17XX XXX XXX", autocomplete="tel", maxlength=20)}</div>
<div class="row2">{field("password", "Password", "password", placeholder="At least 10 characters", autocomplete="new-password")}
{field("confirm", "Confirm Password", "password", placeholder="Re-enter password", autocomplete="new-password")}</div>
<div class="hint">A long phrase is better than a short complicated word. Common passwords are refused.</div><br>
<label class="check"><input type="checkbox" name="synthetic" value="yes"> I understand this is a fictional lab: I will
not enter real personal or medical data.</label>
<button class="btn primary full" type="submit">Create My Account</button></form>
<p class="foot">Already have an account? <a href="/login">Sign In</a></p>
<p class="foot">Doctors and staff do not register here: your administrator creates your account.</p></div></div>"""


def name_problem(name: str) -> str | None:
    if not 2 <= len(name) <= 80 or not any(ch.isalpha() for ch in name):
        return "Enter your full name (2 to 80 characters)."
    if any(not (ch.isalpha() or ch in " .'-") for ch in name):
        return "Use letters, spaces, dots, apostrophes and hyphens only in your name."
    return None


@app.get("/register")
def register_form(request: Request):
    cx = Ctx(request)
    if cx.user:
        return cx.redirect(ROLES[cx.user["role"]][1])
    return cx.html("Create account", register_body(cx))


@app.post("/register")
async def register(request: Request):
    form = await request.form()
    cx = Ctx(request)
    if not cx.post_ok(form):
        audit("csrf.rejected", path="/register", ip=cx.ip)
        return cx.html("Create account", register_body(cx, ["Your form expired. Please try again."]), status=403)
    v = {k: str(form.get(k, "")).strip() for k in ("full_name", "email", "phone")}
    v["email"] = v["email"].lower()
    pw, confirm = str(form.get("password", "")), str(form.get("confirm", ""))
    errors = [e for e in (
        name_problem(v["full_name"]),
        None if sec.EMAIL_RE.match(v["email"]) and len(v["email"]) <= 120 else "Enter a valid e-mail address.",
        None if not v["phone"] or sec.PHONE_RE.match(v["phone"]) else "Enter the phone number with digits only, e.g. +880 1711 000000.",
        sec.password_problem(pw, v["email"]),
        None if pw == confirm else "The two passwords do not match.",
        None if form.get("synthetic") == "yes" else "Please confirm that you will not enter real data.",
    ) if e]
    if errors:
        return cx.html("Create account", register_body(cx, errors, v), status=400)
    pw_hash = await run_in_threadpool(sec.hash_password, pw)
    # role is fixed: whatever else the form sends, self-registration only ever creates a patient account
    uid = store.create_user(cx.db, v["email"], v["full_name"], v["phone"], "patient", pw_hash, "self-registration")
    if uid is None:
        audit("auth.register.duplicate", email_sha256=sec.token_hash(v["email"])[:16], ip=cx.ip)
    else:
        audit("auth.register", user_id=uid, role="patient", ip=cx.ip)
    # Same answer either way: the page must not reveal whether someone is already a patient of the lab.
    return cx.redirect("/login?registered=1")


# ---- sign in / sign out -------------------------------------------------------------------------------------

GENERIC_FAIL = "E-mail or password is wrong, or the account is temporarily locked. Try again, or wait 15 minutes."


def login_body(cx: Ctx, errors: list[str] | None = None, email: str = "", nxt: str = "", info: str = "") -> str:
    return f"""<div class="authwrap"><div class="auth"><div class="logo">D</div>
<h1>Sign In</h1><p class="sub">Patients, doctors and staff use the same sign-in page</p>
{messages(errors, info=info)}
<form method="post" action="/login"><input type="hidden" name="csrf" value="{esc(cx.csrf)}">
<input type="hidden" name="next" value="{esc(nxt)}">
{field("email", "Email Address", "email", value=email, placeholder="you@example.test", autocomplete="username", maxlength=120)}
{field("password", "Password", "password", placeholder="Your password", autocomplete="current-password")}
<button class="btn primary full" type="submit">Sign In</button></form>
<p class="foot">New patient? <a href="/register">Create an account</a></p>
<p class="foot">Forgot your password? Ask the lab front desk to reset it (lab: no e-mail is sent).</p></div></div>"""


@app.get("/login")
def login_form(request: Request, next: str = "", registered: str = ""):
    cx = Ctx(request)
    if cx.user:
        return cx.redirect(ROLES[cx.user["role"]][1])
    info = ("If this e-mail address was not registered before, your account is ready. Sign in below."
            if registered else "")
    return cx.html("Sign in", login_body(cx, nxt=next if NEXT_RE.match(next or "-") and not next.startswith("//") else "",
                                         info=info))


@app.post("/login")
async def login(request: Request):
    form = await request.form()
    cx = Ctx(request)
    email = str(form.get("email", "")).strip().lower()[:120]
    nxt = str(form.get("next", ""))
    if not cx.post_ok(form):
        audit("csrf.rejected", path="/login", ip=cx.ip)
        return cx.html("Sign in", login_body(cx, ["Your form expired. Please try again."], email), status=403)
    if sec.ip_throttle.blocked(cx.ip):
        audit("auth.login.throttled", ip=cx.ip)
        return cx.html("Sign in", login_body(cx, [GENERIC_FAIL], email), status=429)
    u = store.user_by_email(cx.db, email)
    t = store.now()
    good = await run_in_threadpool(sec.check_password, str(form.get("password", ""))[:256], u["pw_hash"] if u else None)
    if u and good and not u["disabled"] and u["locked_until"] <= t:
        tok = secrets.token_urlsafe(32)
        cx.db.execute("DELETE FROM sessions WHERE user_id=? AND (?-last_seen>? OR ?-created_at>?)",
                      (u["id"], t, sec.IDLE_SEC, t, sec.ABSOLUTE_SEC))
        cx.db.execute("INSERT INTO sessions VALUES(?,?,?,?,?)", (sec.token_hash(tok), u["id"], t, t, cx.ip))
        cx.db.execute("UPDATE users SET failed=0, locked_until=0, prev_login_at=last_login_at, prev_login_ip=last_login_ip,"
                      " last_login_at=?, last_login_ip=? WHERE id=?", (t, cx.ip, u["id"]))
        audit("auth.login.ok", user_id=u["id"], role=u["role"], ip=cx.ip)
        dest = nxt if NEXT_RE.match(nxt or "-") and not nxt.startswith("//") and nxt else ROLES[u["role"]][1]
        r = RedirectResponse(dest, status_code=303, headers=NO_STORE)
        r.set_cookie(sec.SESSION_COOKIE, tok, secure=True, httponly=True, samesite="strict", path="/")
        r.delete_cookie(sec.ANON_COOKIE, path="/", secure=True, httponly=True, samesite="strict")
        cx.db.close()
        return r
    sec.ip_throttle.fail(cx.ip)
    if u is None:
        audit("auth.login.fail", reason="unknown_account", email_sha256=sec.token_hash(email)[:16], ip=cx.ip)
    elif u["disabled"]:
        audit("auth.login.fail", reason="disabled", user_id=u["id"], ip=cx.ip)
    elif u["locked_until"] > t:
        audit("auth.login.fail", reason="locked", user_id=u["id"], ip=cx.ip)
    else:
        failed = u["failed"] + 1
        locked = t + sec.LOCK_SEC if failed >= sec.LOCK_AFTER else 0
        cx.db.execute("UPDATE users SET failed=?, locked_until=? WHERE id=?", (0 if locked else failed, locked, u["id"]))
        audit("auth.login.fail", reason="bad_password", user_id=u["id"], failures=failed, ip=cx.ip)
        if locked:
            audit("auth.lockout", user_id=u["id"], minutes=sec.LOCK_SEC // 60, ip=cx.ip)
    return cx.html("Sign in", login_body(cx, [GENERIC_FAIL], email, nxt), status=401)


@app.post("/logout")
async def logout(request: Request):
    form = await request.form()
    cx = Ctx(request)
    if cx.user is None:
        return cx.redirect("/login")
    if not cx.post_ok(form):
        audit("csrf.rejected", path="/logout", user_id=cx.user["id"], ip=cx.ip)
        return cx.html("Sign out", '<div class="card narrow"><h2>Sign-out request refused</h2>'
                                   '<p>The request did not come from this site\'s own sign-out button.</p></div>', status=403)
    cx.db.execute("DELETE FROM sessions WHERE token_hash=?", (cx.session_hash,))
    audit("auth.logout", user_id=cx.user["id"], ip=cx.ip)
    r = RedirectResponse("/login", status_code=303, headers=NO_STORE)
    r.delete_cookie(sec.SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="strict")
    cx.db.close()
    return r


# ---- patient dashboard ---------------------------------------------------------------------------------------

def signed_path(rid: str) -> str:
    return f"{REPORTS}/signed/{rid}.pdf"


def when(ts: int | None) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%d %b %Y, %H:%M UTC") if ts else "never"


@app.get("/patient")
def patient(request: Request):
    cx = Ctx(request)
    if (g := guard(cx, "patient")) is not None:
        return g
    u = cx.user
    rows = ""
    for rid in store.reports_of(cx.db, u["id"]):
        p = signed_path(rid)
        if not os.path.isfile(p):
            continue
        issued = datetime.fromtimestamp(os.path.getmtime(p), timezone.utc).strftime("%d %b %Y")
        rows += (f'<tr><td><b>{rid}</b></td><td>{issued}</td><td><span class="pill good">Signed by pathologist</span></td>'
                 f'<td class="act"><a class="btn" href="/patient/reports/{rid}/verify">Verify</a> '
                 f'<a class="btn primary" href="/reports/{rid}.pdf">Download PDF</a></td></tr>')
    table = (f'<table class="t"><tr><th>Report</th><th>Released</th><th>Status</th><th></th></tr>{rows}</table>' if rows else
             '<p class="empty">No reports have been released to your account yet. When your results are ready, the lab '
             'links them to your account and they appear here.</p>')
    prev = (f'{when(u["prev_login_at"])} from {esc(u["prev_login_ip"] or "?")}' if u["prev_login_at"] else
            "this is your first sign-in")
    body = f"""<div class="dhead"><div><div class="kicker">Patient dashboard</div><h1>Hello, {esc(u["full_name"])}</h1>
<p>Your reports are signed by the pathologist who approved them. Only you can open them here.</p></div></div>
<div class="dash"><div class="card"><h2>My reports</h2>{table}</div>
<div><div class="card"><h3>My account</h3><table class="kv">
<tr><th>E-mail</th><td>{esc(u["email"])}</td></tr><tr><th>Phone</th><td>{esc(u["phone"] or "not given")}</td></tr>
<tr><th>Previous sign-in</th><td>{prev}</td></tr></table>
<p class="hint">Not you? Sign out and tell the lab: every sign-in is recorded.</p></div><br>
<div class="card"><h3>Sharing a report with your doctor?</h3><p>Send the PDF as it is. Your doctor can check it at
<a href="/verify">Verify a report</a>; any change to the file makes the check fail.</p></div></div></div>"""
    return cx.html("My reports", body, active="account")


def owned_report(cx: Ctx, name: str) -> str | None:
    rid = name[:-4] if name.endswith(".pdf") else name
    if not ID_RE.match(rid) or not os.path.isfile(signed_path(rid)) or not store.has_access(cx.db, cx.user["id"], rid):
        audit("report.denied", user_id=cx.user["id"], role=cx.user["role"], report=rid if ID_RE.match(rid) else "?", ip=cx.ip)
        return None
    return rid


def not_found(cx: Ctx) -> Response:
    return cx.html("Not found", '<div class="card narrow"><h2>Report not found</h2><p>There is no report with this '
                                'number on your account.</p><a class="btn primary" href="/patient">Back to my reports</a></div>',
                   status=404)


@app.get("/reports/{name}")
def report(name: str, request: Request):
    cx = Ctx(request)
    if (g := guard(cx, "patient")) is not None:
        return g
    rid = owned_report(cx, name)
    if rid is None:  # same answer for "does not exist" and "not yours": report numbers cannot be probed
        return not_found(cx)
    audit("report.download", user_id=cx.user["id"], report=rid, ip=cx.ip)
    cx.db.close()
    return FileResponse(signed_path(rid), media_type="application/pdf", filename=f"{rid}.pdf", headers=NO_STORE)


@app.get("/patient/reports/{rid}/verify")
async def patient_verify(rid: str, request: Request):
    cx = Ctx(request)
    if (g := guard(cx, "patient")) is not None:
        return g
    if owned_report(cx, rid) is None:
        return not_found(cx)
    with open(signed_path(rid), "rb") as f:
        data = f.read(reportcheck.MAX_PDF + 1)
    res = await run_in_threadpool(reportcheck.check, data)
    audit("report.verify", user_id=cx.user["id"], report=rid, verdict=res["verdict"], reason=res.get("reason"), ip=cx.ip)
    body = (f'<div class="narrow"><div class="kicker">Report {rid}</div><h1>Signature check</h1><div class="card">'
            f'<p>The lab checked the copy stored for you: the pathologist\'s signature, the timestamp, and whether the '
            f'signing certificate is on the revocation list.</p>{verdict_box(res)}'
            f'<a class="btn primary" href="/reports/{rid}.pdf">Download PDF</a> <a class="btn" href="/patient">Back</a></div></div>')
    return cx.html(f"Check {rid}", body, active="account")


# ---- staff roles (tools arrive in Phase 9b / 9c) ------------------------------------------------------------------

STAFF_PAGES = {
    "/doctor": ("doctor", "Doctor portal", "Patients referred to you, their signed reports, and one-click verification "
                "with revocation checking.", "9b"),
    "/staff": ("lab_staff", "Diagnostic staff portal", "Release signed reports to patients and doctors, and follow each "
               "report from sample to pathologist signature. Signing itself stays with the pathologist's own key.", "9b"),
    "/branch": ("branch_staff", "Branch portal", "Sample uploads from a branch PC: the PC proves itself with its device "
                "certificate (mutual TLS) and the staff member signs in as well.", "9b"),
    "/admin": ("security_admin", "Security administration", "Certificate inventory, revocation and CRL status, approval "
               "requests and the security audit log. Read-only: certificates are issued only through two-person "
               "approval at the CA.", "9c"),
}


def staff_page(path: str):
    role, title, what, phase = STAFF_PAGES[path]

    def handler(request: Request):
        cx = Ctx(request)
        if (g := guard(cx, role)) is not None:
            return g
        body = (f'<div class="dhead"><div><div class="kicker">{esc(ROLES[role][0])}</div><h1>{title}</h1>'
                f'<p>Signed in as {esc(cx.user["full_name"])}.</p></div></div><div class="card narrow">'
                f'<h2>Coming in Phase {phase}</h2><p>{esc(what)}</p><p class="hint">Your role was checked by the server; '
                f'other roles cannot open this page.</p></div>')
        return cx.html(title, body, active="account")
    return handler


for _p in STAFF_PAGES:
    app.add_api_route(_p, staff_page(_p), methods=["GET"])
