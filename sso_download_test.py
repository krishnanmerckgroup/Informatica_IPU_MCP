#!/usr/bin/env python3
"""Test: can the IDMC OAuth (SSO-capable) login download an IPU export?

Signs in through IDMC's browser login (works with SSO), using the same public
OAuth client as VS Code. Then it tries the metering download API with that token.
It prints only HTTP status codes and field names. Tokens are never printed or saved.

Usage: python3 sso_download_test.py <jobId> [us|emea]
Quit VS Code first, because it may be using port 33418.
"""
import base64, hashlib, http.server, json, secrets, socket, sys, threading
import urllib.error, urllib.parse, urllib.request, webbrowser

import os
# Client ID of your sub-org's IDMC OAuth client (IDMC Administrator > Connected Apps).
# Never hard-code it here; pass it in: IPU_CLIENT_ID=<id> python3 sso_download_test.py ...
CLIENT_ID = os.environ.get("IPU_CLIENT_ID") or sys.exit(
    "Set IPU_CLIENT_ID to your sub-org's IDMC OAuth client ID, e.g.\n"
    "  IPU_CLIENT_ID=<client-id> python3 sso_download_test.py <jobId> [us|emea]"
)
PORT = 33418
REDIRECT_URI = f"http://127.0.0.1:{PORT}/"
SCOPES = "mcp:tools:read mcp:tools:execute"

job_id = sys.argv[1] if len(sys.argv) > 1 else sys.exit("Usage: sso_download_test.py <jobId> [us|emea]")
pod = {"us": "dm-us", "emea": "dm-em"}[(sys.argv[2] if len(sys.argv) > 2 else "us").lower()]
AUTHZ = f"https://{pod}.informaticacloud.com/authz-service/oauth2"
RESOURCE = f"https://mcp.{pod}.informaticacloud.com/mcp-servers/public/ipumanagement"

with socket.socket() as s:
    if s.connect_ex(("127.0.0.1", PORT)) == 0:
        sys.exit(f"Port {PORT} is in use. Quit VS Code and try again.")

verifier = secrets.token_urlsafe(64)
challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
state = secrets.token_urlsafe(16)
result = {}

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if q.get("state", [""])[0] == state and "code" in q:
            result["code"] = q["code"][0]
            msg = b"Signed in. You can close this tab and go back to the Terminal."
        else:
            result["error"] = q.get("error_description", q.get("error", ["unknown"]))[0]
            msg = b"Sign-in failed. Check the Terminal."
        self.send_response(200); self.end_headers(); self.wfile.write(msg)
    def log_message(self, *a): pass

srv = http.server.HTTPServer(("127.0.0.1", PORT), Handler)
t = threading.Thread(target=srv.handle_request); t.start()
webbrowser.open(f"{AUTHZ}/authorize?" + urllib.parse.urlencode({
    "client_id": CLIENT_ID, "response_type": "code", "redirect_uri": REDIRECT_URI,
    "scope": SCOPES, "code_challenge": challenge, "code_challenge_method": "S256",
    "state": state, "resource": RESOURCE}))
print("Browser opened. Sign in to IDMC (SSO is fine)...")
t.join()
if "code" not in result:
    sys.exit(f"Sign-in failed: {result.get('error')}")

body = urllib.parse.urlencode({"grant_type": "authorization_code", "client_id": CLIENT_ID,
    "code": result["code"], "redirect_uri": REDIRECT_URI, "code_verifier": verifier,
    "resource": RESOURCE}).encode()
tok = json.load(urllib.request.urlopen(urllib.request.Request(f"{AUTHZ}/token", data=body)))
access = tok["access_token"]
print("Token received. Fields in token response:", sorted(tok.keys()))
try:  # show non-secret claims only
    claims = json.loads(base64.urlsafe_b64decode(access.split(".")[1] + "=="))
    print("Token claims:", {k: claims[k] for k in ("aud", "scope", "iss") if k in claims},
          "| other claim names:", sorted(set(claims) - {"aud", "scope", "iss"}))
except Exception:
    print("Token is not a JWT (opaque).")

path = f"/saas/public/core/v3/license/metering/ExportMeteringData/{job_id}/download"
out = f"{__import__('os').path.expanduser('~')}/Downloads/ipu_export_{job_id}_sso.zip"
hosts = [f"https://{pod}.informaticacloud.com"]
if len(sys.argv) > 3:  # optional pod host, e.g. usw3.dm-us.informaticacloud.com
    hosts.insert(0, "https://" + sys.argv[3].replace("https://", "").strip("/"))
for host in hosts:
    for hdr in ({"Authorization": f"Bearer {access}"}, {"INFA-SESSION-ID": access}):
        name = next(iter(hdr))
        try:
            data = urllib.request.urlopen(urllib.request.Request(host + path, headers=hdr), timeout=60).read()
            open(out, "wb").write(data)
            print(f"SUCCESS with {name} at {host}. Saved: {out}")
            sys.exit(0)
        except urllib.error.HTTPError as e:
            print(f"{name} at {host}: HTTP {e.code} {e.read()[:200].decode(errors='replace')}")
        except Exception as e:
            print(f"{name} at {host}: {type(e).__name__} {e}")
print("The OAuth token did not work for the download API.")
