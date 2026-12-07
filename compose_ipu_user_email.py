#!/usr/bin/env python3
"""Compose the IPU end-user onboarding email as an Outlook draft (.eml).

Writes an .eml with X-Unsent so Outlook opens it as an editable draft. Attaches the user guide PDF and the download script.
Nothing is sent automatically.

Usage:
  python compose_ipu_user_email.py [--region us|emea] [--client-id ID] [--suborg NAME]
                                   [--contact TEXT] [--to a@x.com,b@y.com] [--cc ...]
Blank fields are left as ______ to fill in Outlook.
"""
import argparse, html, os
from email.message import EmailMessage

HERE = os.path.dirname(os.path.abspath(__file__))
ATTACH = ["IPU-Export-User-Guide.pdf", "download_ipu_export.py"]
BLANK = "______________________"


def code(text):
    return ('<pre style="background:#f4f4f4;border:1px solid #ddd;padding:8px;'
            'font-family:Consolas,Menlo,monospace;font-size:12px;white-space:pre-wrap">'
            f"{html.escape(text)}</pre>")


def body(region, client_id, suborg, contact):
    host = "dm-em" if region == "emea" else "dm-us"
    reg = region or "us"
    mcp = ('{\n  "servers": {\n    "ipu-management": {\n      "type": "http",\n'
           f'      "url": "https://mcp.{host}.informaticacloud.com/mcp-servers/public/ipumanagement",\n'
           '      "oauth": { "dynamicRegistration": false, "clientId": "'
           f'{client_id or "<CLIENT_ID>"}" }}\n    }}\n  }}\n}}')
    td = 'style="border:1px solid #ccc;padding:4px 10px"'
    details = "".join(f"<tr><td {td}><b>{k}</b></td><td {td}>{html.escape(v or BLANK)}</td></tr>"
                      for k, v in [("Region", region), ("Client ID", client_id),
                                   ("IDMC sub-org", suborg), ("Questions", contact)])
    return f"""<html><body style="font-family:Calibri,Arial,sans-serif;font-size:14px;color:#222">
<p>Hello All,</p>
<p>You can now check your sub-org's Informatica IPU usage yourself. You ask GitHub Copilot in VS Code
to run an export, then a small script downloads it and shows the totals. You sign in with your own IDMC
account and <b>see only your own sub-org's usage</b>.</p>

<h3>Your details</h3>
<table style="border-collapse:collapse">{details}</table>

<h3>What you need</h3>
<ul>
<li>VS Code (<a href="https://code.visualstudio.com">code.visualstudio.com</a>)</li>
<li>GitHub Copilot, signed in to VS Code</li>
<li>Python 3. Mac usually has it already. On Windows, install it from
<a href="https://python.org/downloads">python.org/downloads</a> and tick <b>Add Python to PATH</b>.</li>
<li>The attached <code>download_ipu_export.py</code>, saved in your <b>Downloads</b> folder</li>
</ul>

<h3>One-time setup (about 10 minutes)</h3>
<ol>
<li><b>Sign in to Copilot.</b> In VS Code, open the Chat panel (Windows <code>Ctrl+Alt+I</code>,
Mac <code>Ctrl+Cmd+I</code>) and click <b>Sign in</b>.</li>
<li><b>Add the IPU server.</b> Open the Command Palette (Windows <code>Ctrl+Shift+P</code>,
Mac <code>Cmd+Shift+P</code>) and run <b>MCP: Open User Configuration</b>. Paste the block below and save.
{"" if client_id else "Replace <code>&lt;CLIENT_ID&gt;</code> with your Client ID. "}{"" if region else "<i>EMEA users: change <code>dm-us</code> to <code>dm-em</code>.</i>"}
{code(mcp)}</li>
<li><b>Sign in to IDMC.</b> In the Command Palette, run <b>MCP: List Servers</b>, choose
<b>ipu-management</b>, then <b>Start</b>. Click <b>Allow</b> and <b>Open</b>, and sign in with your
<b>sub-org IDMC account</b>.<br>To check it worked: <b>View &rarr; Output</b>, then choose
<b>MCP: ipu-management</b>. It should say <b>"Discovered 5 tools"</b>.</li>
<li><b>Save the script.</b> Save the attached <code>download_ipu_export.py</code> in your <b>Downloads</b> folder.</li>
</ol>

<h3>Each time you want your IPU usage</h3>
<ol>
<li><b>Open a new Copilot chat.</b> At the bottom of the chat box, set the session type to <b>Local</b>
(not Copilot CLI or Background) and the mode to <b>Agent</b>.</li>
<li><b>Start the export.</b> Type the line below, changing the dates as needed. Click <b>Allow</b> when
asked, and <b>write down the job ID</b>.
{code("Use the ipu-management tools: run request_metering_summary_export for 2026-11-01 to 2026-11-30 and tell me the job ID.")}</li>
<li><b>Wait for it to finish</b> (usually a few minutes).
{code("Check the status of job <JOB ID> with get_metering_export_job_status. Check every minute until it is SUCCESS.")}</li>
<li><b>Download the export.</b> Enter your IDMC username and password when asked.
<br><b>Mac</b> (Terminal):{code(f"cd ~/Downloads{chr(10)}python3 download_ipu_export.py <JOB ID> {reg}")}
<b>Windows</b> (cmd):{code(f"cd %USERPROFILE%\\Downloads{chr(10)}python download_ipu_export.py <JOB ID> {reg}")}
The script saves and unzips the export in <b>Downloads</b> and prints the IPU total per meter and overall.</li>
<li><b>Optional: analyse it with Copilot.</b> Use <b>File &rarr; Open Folder</b> to open the
<code>ipu_export_&lt;JOB ID&gt;</code> folder (click <b>Yes</b> to trust it), then ask for example:
<i>"Give me total IPUs per meter, the top 3 meters, and the daily trend."</i></li>
</ol>
<p>More detailed exports you can ask for in step 2:</p>
<ul>
<li><b>By project or folder:</b> <code>request_project_metering_export</code> (up to 30 days)</li>
<li><b>By asset:</b> <code>request_asset_metering_export</code> (up to 30 days)</li>
<li><b>By job run:</b> <code>request_job_metering_export</code> (up to 180 days)</li>
</ul>

<h3>Common issues</h3>
<ul>
<li><b>Only 1 tool found, or a <code>redirect_uri</code> error:</b> contact us. Once fixed, sign out of VS Code and sign in again.</li>
<li><b>"Failed to fetch authorization server metadata":</b> you're not in a <b>Local</b> chat. Open a new chat and choose <b>Local</b>.</li>
<li><b>Script says "Login failed":</b> check your username, password and region. SSO-only accounts can't use the download script yet.</li>
<li><b><code>python</code> not found on Windows:</b> try <code>py</code> instead of <code>python</code>, or reinstall Python with <b>Add Python to PATH</b> ticked.</li>
</ul>
<p>The attached user guide has full step-by-step instructions and troubleshooting.</p>
<p>Best Regards,<br>[Your name]</p>
</body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", choices=["us", "emea"])
    ap.add_argument("--client-id", default="")
    ap.add_argument("--suborg", default="")
    ap.add_argument("--contact", default="")
    ap.add_argument("--to", default="")
    ap.add_argument("--cc", default="")
    ap.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "Downloads", "ipu_user_email"))
    a = ap.parse_args()

    msg = EmailMessage()
    msg["Subject"] = "Check your sub-org's Informatica IPU usage in VS Code"
    if a.to:
        msg["To"] = a.to
    if a.cc:
        msg["Cc"] = a.cc
    msg["X-Unsent"] = "1"  # Outlook opens it as an editable draft
    msg.set_content("This email needs an HTML-capable mail client.")
    msg.add_alternative(body(a.region, a.client_id, a.suborg, a.contact), subtype="html")
    for name in ATTACH:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            print(f"Warning: attachment not found, skipped: {path}")
            continue
        with open(path, "rb") as f:
            data = f.read()
        if name.endswith(".pdf"):
            msg.add_attachment(data, maintype="application", subtype="pdf", filename=name)
        else:
            msg.add_attachment(data, maintype="text", subtype="x-python", filename=name)

    os.makedirs(a.out, exist_ok=True)
    tag = "_".join(x for x in [a.region, a.suborg.replace(" ", "-")] if x) or "template"
    path = os.path.join(a.out, f"ipu_user_email_{tag}.eml")
    with open(path, "wb") as f:
        f.write(bytes(msg))
    print(f"Draft email: {path}  (double-click to open in Outlook)")


if __name__ == "__main__":
    main()
