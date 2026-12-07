# Connect to IDMC IPU Management from VS Code (Windows and Mac)

This lets you ask VS Code's AI chat about **your own sub-org's** IPU usage.
You sign in with your own IDMC account. You can only see what your sub-org role allows.

## What you need

From your IDMC admin:

| Item | Value |
|---|---|
| Region | US or EMEA |
| Client ID | `<CLIENT_ID>` |

On your laptop:

- **VS Code**, recent version (https://code.visualstudio.com)
- **A GitHub account with Copilot**, signed in to VS Code. Use your work GitHub account if the company provides Copilot; Copilot Free also works.
  MCP tools run in Copilot Chat's **Agent** mode. The first time you open the chat, VS Code asks you to sign in to GitHub. This is separate from the IDMC login.
- Nothing else. Node.js and Python are not needed.

## Step 1: Open the MCP configuration

1. In VS Code, press `Ctrl+Shift+P` (Windows) or `Cmd+Shift+P` (Mac).
2. Run **MCP: Open User Configuration**. This opens `mcp.json`.

## Step 2: Paste the configuration

Copy the block for your region and replace `<CLIENT_ID>` with the Client ID from your admin.
If the file already has a `"servers"` section, add only the `"ipu-management"` entry inside it.

**US**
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

**EMEA**
```jsonc
{
  "servers": {
    "ipu-management": {
      "type": "http",
      "url": "https://mcp.dm-em.informaticacloud.com/mcp-servers/public/ipumanagement",
      "oauth": {
        "dynamicRegistration": false,
        "clientId": "<CLIENT_ID>"
      }
    }
  }
}
```

Save the file.

## Step 3: Start and sign in

1. Above `"ipu-management"` in the file, click **Start**.
2. VS Code asks to sign in. Click **Allow**. A browser window opens.
3. Log in with **your own IDMC account for your sub-org**. Do not use a master-org account.
4. When the browser says sign-in succeeded, go back to VS Code.
   The server should show as **Running** with 5 tools.

## Step 4: Use it

1. Open Copilot Chat (`Ctrl+Alt+I` on Windows, `Ctrl+Cmd+I` on Mac) and switch the mode to **Agent**.
2. Click the tools icon and check that the `ipu-management` tools are ticked.
3. Ask, for example:
   - "Export my IPU usage summary for November 2026 and tell me when it's ready."
   - "Export IPU usage by project for last month."

Exports run as jobs. The chat starts the job, checks its status and gives you the download link when it finishes.

## Troubleshooting

| Problem | Fix |
|---|---|
| No **Start** link, or the tools don't show | Update VS Code and Copilot. Check that Chat is in **Agent** mode. |
| Browser shows a `redirect_uri` error | Tell your admin. The IDMC client needs the redirect URI `http://127.0.0.1:33418/`, **with** the `/` at the end. |
| Signed in, but tools return access errors | Your IDMC role is missing the IPU/metering permission. Ask your admin. |
| Wrong data or no data | Check that the region (US/EMEA) in the URL matches the region your sub-org is in. |
| Need to sign in again | `Ctrl+Shift+P` → **MCP: List Servers** → `ipu-management` → **Restart**. |

Do not share your login. Each person signs in with their own account.
