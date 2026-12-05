"""Phase 9c (D-38): public pages of the Dhrubotara website: About, Branches, Project report, Evidence.

The project report is rendered live from the repository's own documents (./docs mounted read-only at /data/docs),
so the website never drifts from the report. Only the documents listed in REPORT are served (no path from the URL
is ever used to open a file).
"""
import os
import re

import markdown

from app import soc
from app.ui import esc

DOCS = "/data/docs"

# report-outline.md: 16 sections -> the documents that hold their content
REPORT = [
    ("01", "Executive summary", [("outline", "Report outline & management decisions", "report-outline.md")]),
    ("02", "System, diagrams & assets", [("scenario", "Scenario architecture", "architecture/scenario-architecture.md"),
                                         ("lab", "Lab architecture", "architecture/lab-architecture.md"),
                                         ("data-flow", "Data flows", "architecture/data-flow.md"),
                                         ("assets", "Asset inventory", "asset-inventory.md")]),
    ("03", "Stakeholders", [("stakeholders", "Stakeholder register", "stakeholder-register.md")]),
    ("04", "Threat model & risks", [("threats", "Threat model", "threat-model.md")]),
    ("05", "AI-driven threat", [("approvals", "Two-person approval (AI impersonation defence)", "approvals.md")]),
    ("06", "Security design", [("cert-policy", "Certificate policy", "certificate-policy.md"),
                               ("tls", "TLS policy", "tls-policy.md"),
                               ("revocation", "Renewal & revocation", "renewal-and-revocation.md"),
                               ("signing", "Report signing", "report-signing.md"),
                               ("keys", "Key management", "key-management.md"),
                               ("doctor-guide", "Doctor's verification guide", "doctor-verification-guide.md"),
                               ("accounts", "Portal accounts & roles", "portal-accounts.md")]),
    ("07", "Standards & gaps", [("standards", "Standards gap analysis", "standards-gap-analysis.md")]),
    ("08", "Design decisions", [("decisions", "Design decisions", "design-decisions.md")]),
    ("09", "Implementation", [("build-log", "Build log", "build-log.md")]),
    ("10", "Testing", [("test-plan", "Test plan", "test-plan.md"),
                       ("traceability", "Requirements traceability", "requirements-traceability.md")]),
    ("11", "Legal analysis", [("legal", "Legal analysis (research draft)", "legal-analysis-research.md"),
                              ("authorization", "Testing authorization", "testing-authorization.md")]),
    ("12", "Ethical analysis", [("ethics", "Ethical analysis", "ethical-analysis.md")]),
    ("13", "Interactions & innovation", [("interactions", "Interaction matrix", "interaction-matrix.md")]),
    ("14", "Adaptation & reflection", [("adaptation", "Adaptation plan", "adaptation-plan.md")]),
    ("15", "Resources & conclusion", [("resources", "Resources register", "resources-register.md")]),
    ("16", "Extensions (appendix)", [("x3-pq", "X3 Post-quantum readiness", "crypto-inventory.md"),
                                     ("x6-ocsp", "X6 OCSP stapling", "ocsp-stapling.md")]),
]
SLUGS = {slug: (title, path, num) for num, _, docs in REPORT for slug, title, path in docs}
BY_FILE = {os.path.basename(path): slug for slug, (_, path, _) in SLUGS.items()}


def _relink_md(h: str) -> str:
    """Links between documents -> /project/<slug>; links to files we do not serve become plain text."""
    def fix(m):
        target, frag = m.group(1), m.group(2) or ""
        slug = BY_FILE.get(os.path.basename(target))
        return f'href="/project/{slug}{frag}"' if slug else 'href="#" class="nolink"'
    return re.sub(r'href="(?!https?:|#|/)([^"#]+\.md)(#[^"]*)?"', fix, h)


def render_doc(slug: str) -> tuple[str, str] | None:
    if slug not in SLUGS:
        return None
    title, path, _ = SLUGS[slug]
    try:
        with open(f"{DOCS}/{path}", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return title, '<p class="empty">This document is not available in this copy of the lab.</p>'
    text = re.sub(r"```mermaid\n", "```text\n", text)  # diagram sources are shown as text (no script allowed)
    # The documents are the project's own (repository, read-only mount); the CSP forbids any script anyway.
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "toc"])
    return title, _relink_md(body)


def report_sidebar(active: str) -> str:
    out = []
    for num, name, docs in REPORT:
        links = "".join(f'<a href="/project/{s}"{" class=on" if s == active else ""}>{esc(t)}</a>' for s, t, _ in docs)
        out.append(f'<div class="rs"><div class="rsn"><span>{num}</span> {esc(name)}</div>{links}</div>')
    return '<aside class="rside"><div class="kicker">Report sections</div>' + "".join(out) + "</aside>"


def project_page(slug: str) -> tuple[str, str] | None:
    r = render_doc(slug)
    if r is None:
        return None
    title, body = r
    num = SLUGS[slug][2]
    src = SLUGS[slug][1]
    return title, (f'<div class="dhead"><div><div class="kicker">CSE487 · Track 2 · Project report · section {num}</div>'
                   f'<h1>{esc(title)}</h1><p>Rendered live from <code>docs/{esc(src)}</code> in the project repository: the '
                   f'website and the report never differ.</p></div></div>'
                   f'<div class="report">{report_sidebar(slug)}<article class="card doc">{body}</article></div>')


def about_body() -> str:
    d = soc.diagrams()
    return f"""<div class="dhead"><div><div class="kicker">About Dhrubotara Diagnostics</div>
<h1>A diagnostic laboratory that can prove its reports are genuine</h1>
<p>Dhrubotara Diagnostics Ltd. is a fictional laboratory used for the CSE487 PKI and Secure Communication project.</p></div></div>
<div class="grid3">
<div class="card"><div class="kicker">The laboratory</div><h3>Dhaka head office + 3 branches</h3>
<p>Central laboratory in Dhaka and three sample-collection branches; about 140 staff including 12 pathologists, about
1,200 samples a day, about 40,000 portal patients and 300 referring doctors (scenario figures).</p></div>
<div class="card"><div class="kicker">What we do</div><h3>Results online, signed</h3>
<p>Branches collect samples and upload the data over mutual TLS; pathologists approve and digitally sign every report;
patients download their reports here and share them with their doctor.</p></div>
<div class="card"><div class="kicker">Why it matters</div><h3>From weak to verifiable</h3>
<p>The scenario started with shared branch passwords, a self-signed portal certificate, a private key on a shared
drive and scanned signature images. The project replaced each of them with certificate-based controls.</p></div></div>
<div class="grid2">
<div class="card"><h2>How a report reaches you</h2>{d.get("signing", "")}</div>
<div class="card"><h2>How the networks are separated</h2>{d.get("network", "")}</div></div>
<br><div class="card"><h2>The security behind the website</h2><div class="grid3 tight">
<div><h3>Two-tier certificate authority</h3><p>An offline root CA (no network, switched off) signs only the online issuing CA,
which issues the website, branch-device, pathologist and OCSP certificates.</p></div>
<div><h3>Two-person approval</h3><p>Every certificate needs two approvers with their own keys, so a single phone call, a
deep-fake voice or an AI agent cannot get one issued.</p></div>
<div><h3>Monitoring</h3><p>An independent auditor checks every issued certificate against policy; revocation lists and
OCSP tell everyone which certificates must no longer be trusted.</p></div></div>
<p><a href="/project/outline">Read the full project report</a> · <a href="/evidence">See the test evidence</a></p></div>"""


def branches_body() -> str:
    return """<div class="dhead"><div><div class="kicker">Branches</div><h1>Sample collection branches</h1>
<p>Three sample-collection branches send their data to the Dhaka head office. The lab simulates two of them.</p></div></div>
<div class="grid3">
<div class="card"><div class="kicker">BR-01</div><h3>Branch PC with its own certificate</h3><p>Simulated in the lab as
<code>branch-01</code>. Uploads only with its device certificate; a refused upload stays in the local queue.</p></div>
<div class="card"><div class="kicker">BR-02</div><h3>Branch PC with its own certificate</h3><p>Simulated as
<code>branch-02</code>. It is the branch revoked and recovered in the revocation test (TC-11).</p></div>
<div class="card"><div class="kicker">Third branch</div><h3>Same design</h3><p>Not simulated: it would get its own
device certificate (BR-03) through the same two-person approval.</p></div></div>
<div class="grid2"><div class="card"><h2>How a branch upload is protected</h2><ol class="steps">
<li>The branch PC opens a TLS 1.3 connection to <code>upload.dhrubotara.test</code> and checks the server certificate.</li>
<li>The server asks for the PC's <b>device certificate</b> (mutual TLS) and checks it against the revocation list.</li>
<li>Missing, untrusted, expired, revoked or wrong-type certificates are refused before any data is read.</li>
<li>The upload service checks that the data really belongs to the branch named in the certificate.</li>
<li>If the link is down the PC keeps the upload in its local queue and sends it later.</li></ol></div>
<div class="card"><h2>For branch staff</h2><p>The branch portal opens only on a branch PC: the PC proves itself with its
certificate first, then you sign in with your own account. A stolen password alone is not enough.</p>
<p><code>https://upload.dhrubotara.test/login</code> (branch PCs only)</p></div></div>"""


def evidence_body() -> str:
    return ('<div class="dhead"><div><div class="kicker">Tests & evidence</div><h1>Every test, its result and the log behind it</h1>'
            '<p>A test is marked PASS only after it was run in the lab. Click an evidence ID to read the raw log.</p></div></div>'
            + soc.evidence_html())
