# IPU Usage Export: User Guide (Windows and Mac)

How to see your sub-org's Informatica IPU usage: run an export in VS Code Copilot, download it, and analyse it.

You can see **only your own sub-org's** IPU usage. You sign in with your own IDMC account.

## Your details

Your IDMC admin fills these in before sending you this guide.

| Item | Value |
|---|---|
| Region | __________ (`us` or `emea`) |
| Client ID | ______________________________ |
| IDMC sub-org | ______________________________ |
| Admin contact | ______________________________ |

---

## Part A: One-time setup

### A1. What you need

| Item | Where it comes from |
|---|---|
| Region and Client ID | **Your details** at the top of this guide |
| VS Code (recent version) | https://code.visualstudio.com |
| GitHub account with Copilot | Your company (or Copilot Free) |
| Python 3 (only for downloading the ZIP) | Mac: usually already installed. Windows: https://python.org/downloads (tick **Add Python to PATH** in the installer) |
| The download script | Included in step A5 of this guide |

### A2. Sign in to GitHub Copilot in VS Code
1. Open VS Code.
2. Open the Chat panel:
   - Windows: `Ctrl + Alt + I`
   - Mac: `Ctrl + Cmd + I`
3. Click **Sign in** and sign in with GitHub in the browser. Then go back to VS Code.

### A3. Add the IPU Management MCP server
1. Open the Command Palette:
   - Windows: `Ctrl + Shift + P`
   - Mac: `Cmd + Shift + P`
2. Run **MCP: Open User Configuration**. This opens `mcp.json`.
3. Paste the block below and replace `<CLIENT_ID>` with the Client ID from **Your details**.
   For EMEA, change `dm-us` to `dm-em` in the URL.

```jsonc
{
  "servers": {
    "ipu-management": {
      "type": "http",
      "url": "https://mcp.dm-us.informaticacloud.com/mcp-servers/public/ipumanagement",
      "oauth": {
        "dynamicRegistration": false,
        "clientId": "<CLIENT_ID>"
      }
    }
  }
}
```
4. Save (`Ctrl + S` or `Cmd + S`).

### A4. Start the server and sign in to IDMC
1. Command Palette → **MCP: List Servers** → **ipu-management** → **Start**.
2. A pop-up asks to authenticate. Click **Allow**. If asked to open a website, click **Open**.
3. In the browser, sign in with **your sub-org IDMC account**.
4. Go back to VS Code. To check it worked:
   **View → Output**, choose **MCP: ipu-management** in the dropdown.
   You should see **"Discovered 5 tools"**.

### A5. Create the download script
You do this once. It creates a file called `download_ipu_export.py` in your **Downloads** folder.

**1. Copy the script.** Select everything in the box below and copy it (`Ctrl + C` on Windows, `Cmd + C` on Mac).

```python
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
```

**2. Save it as a file using VS Code.**
1. In VS Code: **File → New Text File**.
2. Paste the script (`Ctrl + V` or `Cmd + V`).
3. **File → Save As...**
   - Folder: **Downloads**
   - File name: `download_ipu_export.py` (exactly this, ending in `.py`, not `.txt`)
4. Click **Save**.

**3. Check Python is installed.**
- **Windows:** press the `Windows` key, type `cmd`, press Enter, then type:
  ```
  python --version
  ```
  If you don't see `Python 3.x`, install Python from https://python.org/downloads. In the installer, tick **Add Python to PATH**. Then close and reopen cmd. If `python` still isn't found, try `py --version` and use `py` instead of `python` in step B4.
- **Mac:** press `Cmd + Space`, type `Terminal`, press Enter, then type:
  ```
  python3 --version
  ```
  If a pop-up offers to install developer tools, click **Install** and wait for it to finish.

**4. Check the file is in place.**
- **Windows** (in cmd):
  ```
  dir %USERPROFILE%\Downloads\download_ipu_export.py
  ```
- **Mac** (in Terminal):
  ```
  ls ~/Downloads/download_ipu_export.py
  ```
If it says *File Not Found* or *No such file*, repeat step 2 and check the file name.

---

## Part B: Each time you want IPU usage

**Overview:**

| Step | Where | What happens |
|---|---|---|
| B1–B3 | VS Code Copilot chat | Start the export and wait for **SUCCESS**. Note the job ID. |
| B4–B5 | Terminal (Mac) or cmd (Windows) | The script downloads the ZIP, unzips it in **Downloads** and prints the totals. |
| B6 | VS Code Copilot chat | Open the unzipped folder in VS Code and ask Copilot to analyse it. |

### B1. Open the right kind of chat
1. Open the Chat panel and click **+** (new chat).
2. Check the settings at the bottom of the chat box:
   - Session type: **Local**. Not *Copilot CLI* or *Background*: those can't use the IDMC connection.
   - Mode: **Agent**
3. Click the **tools icon** (wrench). **ipu-management** should show **5 tools**, ticked.

### B2. Start the export
Type, changing the dates as needed:

```
Use the ipu-management tools: run request_metering_summary_export for 2026-11-01 to 2026-11-30 and tell me the job ID.
```
Click **Allow** when Copilot asks to run the tool. **Write down the job ID.**

Other export types you can ask for:

| Ask for | Tool | Max range |
|---|---|---|
| Totals per org | `request_metering_summary_export` | 180 days |
| By project/folder | `request_project_metering_export` | 30 days |
| By asset (mapping, taskflow...) | `request_asset_metering_export` | 30 days |
| By job run | `request_job_metering_export` | 180 days |

### B3. Wait until it finishes
```
Check the status of job <JOB ID> with get_metering_export_job_status. Check every minute until it is SUCCESS.
```
The status goes CREATED → IN_PROGRESS → **SUCCESS** (or PARTIAL_SUCCESS). This usually takes a few minutes.

### B4. Download the ZIP
Copilot can't download the file, so use the script.

**Mac** (Terminal: `Cmd + Space`, type *Terminal*, press Enter):
```
cd ~/Downloads
python3 download_ipu_export.py <JOB ID> us
```

**Windows** (Command Prompt: `Windows` key, type *cmd*, press Enter):
```
cd %USERPROFILE%\Downloads
python download_ipu_export.py <JOB ID> us
```

Use `emea` instead of `us` if your sub-org is in EMEA.
Enter your IDMC username and password when asked. The password stays hidden while you type.

### B5. Result
The script:
- saves `ipu_export_<JOB ID>.zip` in **Downloads**
- unzips it to the `ipu_export_<JOB ID>` folder (one CSV per org, one row per meter per day)
- prints the IPU total per meter and the overall total

You can open the CSV in Excel, or ask Copilot to analyse it (step B6).

### B6. Analyse the data with Copilot
Copilot reads the **unzipped CSV**, not the ZIP. It can only see files in the folder open in VS Code.

1. In VS Code: **File → Open Folder...** and choose the `ipu_export_<JOB ID>` folder inside **Downloads**.
   If VS Code asks *"Do you trust the authors of the files in this folder?"*, click **Yes**.
2. Open the Chat panel: new chat, **Local**, **Agent**.
3. Ask, for example:
   ```
   Read the CSV in this folder. It has one row per meter per day, and the IPU column is IPU consumption. Give me total IPUs per meter for the month, the top 3 meters, and the daily trend.
   ```
   Other questions you can ask:
   - "Which days had the highest IPU usage, and which meters caused it?"
   - "Compare the first half of the month with the second half."
   - "Create a summary table I can paste into an email."
4. Copilot may ask to run a command or script to read the file. Click **Allow**.

Check Copilot's totals against the TOTAL the script printed in step B5. They should match.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Browser shows a `redirect_uri` error | Contact your IDMC admin and mention the redirect URI `http://127.0.0.1:33418/`. |
| Only 1 tool discovered | Contact your IDMC admin (the Execute scope may be missing). After they fix it, sign out (Accounts icon, bottom left) and sign in again. |
| "Failed to fetch authorization server metadata" | You're in a *Copilot CLI* or *Background* chat. Start a new chat and choose **Local**. |
| Chat doesn't show ipu-management tools | Check you're in **Local** + **Agent**. Restart the server: **MCP: List Servers** → **Restart**. |
| Script says "Login failed" | Wrong username/password or region. SSO-only accounts can't use this script yet. |
| Script says "Download failed (HTTP 4xx)" | Check the job ID and that the job is SUCCESS. Exports can only be downloaded by the same sub-org. |
| `python` not found (Windows) | Reinstall Python and tick **Add Python to PATH**. Or try `py` instead of `python`. |
| Copilot says it can't find or read the file | Open the `ipu_export_<JOB ID>` folder with **File → Open Folder** (not the ZIP), and click **Yes** to trust it. |
| Copilot's total doesn't match the script's TOTAL | Ask Copilot: "Recalculate by summing the IPU column of every row in the CSV." Trust the script's TOTAL. |
