#!/usr/bin/env python3
"""Download a finished IDMC IPU metering export, unzip it and show the IPU totals.

Works on Windows and Mac. Needs Python 3 only (no extra packages).
Usage:  python download_ipu_export.py <jobId> [us|emea]
Asks for your IDMC username and password. The password is not shown or saved.
Uses an IDMC username/password login, so it does not work for SSO-only accounts.
"""
import collections, csv, getpass, json, os, sys, urllib.error, urllib.request, zipfile

if len(sys.argv) < 2:
    sys.exit("Usage: python download_ipu_export.py <jobId> [us|emea]")
job_id = sys.argv[1].strip()
region = (sys.argv[2] if len(sys.argv) > 2 else "us").lower()
hosts = {"us": "https://dm-us.informaticacloud.com", "emea": "https://dm-em.informaticacloud.com"}
if region not in hosts:
    sys.exit("Region must be us or emea")
login_host = hosts[region]

user = input("IDMC username: ").strip()
password = getpass.getpass("IDMC password: ")

def call(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    return urllib.request.urlopen(req, timeout=120)

try:
    login = json.load(call(login_host + "/saas/public/core/v3/login",
                           data=json.dumps({"username": user, "password": password}).encode(),
                           headers={"Content-Type": "application/json", "Accept": "application/json"}))
except urllib.error.HTTPError as e:
    sys.exit(f"Login failed (HTTP {e.code}). Check the username, password and region.")
finally:
    password = None

session_id = login.get("userInfo", {}).get("sessionId")
base_url = (login.get("products") or [{}])[0].get("baseApiUrl")
if not session_id or not base_url:
    sys.exit("Login failed. Check the username, password and region.")

downloads = os.path.join(os.path.expanduser("~"), "Downloads")
zip_path = os.path.join(downloads, f"ipu_export_{job_id}.zip")
try:
    with call(f"{base_url}/public/core/v3/license/metering/ExportMeteringData/{job_id}/download",
              headers={"INFA-SESSION-ID": session_id}) as r, open(zip_path, "wb") as f:
        f.write(r.read())
except urllib.error.HTTPError as e:
    sys.exit(f"Download failed (HTTP {e.code}): {e.read()[:300].decode(errors='replace')}")
finally:
    try:
        call(login_host + "/saas/public/core/v3/logout", data=b"",
             headers={"INFA-SESSION-ID": session_id}, method="POST")
    except Exception:
        pass

out_dir = os.path.join(downloads, f"ipu_export_{job_id}")
with zipfile.ZipFile(zip_path) as z:
    z.extractall(out_dir)
print(f"Saved:    {zip_path}")
print(f"Unzipped: {out_dir}")

by_meter, orgs, total = collections.defaultdict(float), set(), 0.0
for name in os.listdir(out_dir):
    if name.lower().endswith(".csv"):
        with open(os.path.join(out_dir, name), newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                ipu = float(row.get("IPU") or 0)
                by_meter[row.get("MeterName", "?")] += ipu
                orgs.add(f'{row.get("OrgName", "?")} ({row.get("OrgId", "?")})')
                total += ipu
if by_meter:
    print("\nOrgs in file: " + ", ".join(sorted(orgs)))
    print(f"\n{'Meter':38s}IPUs")
    for meter, ipu in sorted(by_meter.items(), key=lambda x: -x[1]):
        if ipu:
            print(f"{meter:38s}{ipu:.4f}")
    print(f"{'TOTAL':38s}{total:.4f}")
