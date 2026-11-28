# Sharing the app with friends (Windows desktop + Tailscale)

The app runs in a locked-down Docker container on the desktop. It is never
exposed to the internet: only people you explicitly share the desktop with on
Tailscale can open it, and only this one app, over HTTPS.

```
friend's device ──Tailscale (encrypted)──▶ desktop: tailscale serve :443 (HTTPS)
                                                └─▶ 127.0.0.1:8765 ─▶ container
```

## What protects you

| Layer | Protection |
|---|---|
| Tailscale | Nothing is reachable from the internet. Only invited accounts can connect, and the access rules below limit them to port 443 on the desktop. |
| `tailscale serve` | HTTPS with a real certificate, so traffic is encrypted end to end. |
| Docker port binding | The container is published on `127.0.0.1` only, so your home network can't reach it either. |
| Container | Runs as an unprivileged user, read-only filesystem, no Linux capabilities, no privilege escalation, capped memory, CPU and processes. It has **no access to your files** (no volumes are mounted). |
| `server.py` | Caps request size and concurrent requests, drops slow clients, sends strict security headers, hides error details and its version, never lists folders, and logs and stores nothing users send. |

Worst case if someone found a bug in the app: they would be inside an
empty, read-only container that can't see your files or other machines.

## One-time setup

1. **Install Docker Desktop** for Windows (WSL 2 backend, the default) and start it.
2. **Copy the project** to the desktop (e.g. `C:\apps\pol_avatar`).
3. **Start the container**: in PowerShell, from the project folder:
   ```powershell
   docker compose -f deploy/compose.yaml up -d --build
   ```
   Check it: open http://127.0.0.1:8765 on the desktop.
4. **Publish it on your tailnet only** (PowerShell, on the desktop):
   ```powershell
   tailscale serve --bg 8765
   tailscale serve status
   ```
   The status shows the link, e.g. `https://desktop.your-tailnet.ts.net`.
   If it asks you to enable HTTPS certificates, follow the link it prints.

   **Never run `tailscale funnel`**: that makes it public on the internet.
5. **Restrict what friends can reach.** In the Tailscale admin console,
   *Access controls*, add a host entry for the desktop's Tailscale IP
   (shown in *Machines*, `100.x.y.z`) and replace the default rule:
   ```jsonc
   {
     "hosts": { "avatar-desktop": "100.x.y.z" },
     "acls": [
       // You and your own devices: full access, as before.
       { "action": "accept", "src": ["autogroup:member"], "dst": ["*:*"] },
       // People you shared the desktop with: only the app over HTTPS.
       { "action": "accept", "src": ["autogroup:shared"], "dst": ["avatar-desktop:443"] }
     ]
   }
   ```
   Keep any other rules you already have. Use the editor's *Preview rules*
   to confirm a shared user can reach only `avatar-desktop:443`.
6. **Share the desktop**: *Machines* ▸ desktop ▸ *Share…* ▸ invite each
   friend by email. They need a free Tailscale account and the Tailscale app;
   after accepting, they open the `https://…ts.net` link.
7. **Test from a friend's view first**: ask one friend to try
   `https://desktop.your-tailnet.ts.net` (should work) and
   `http://100.x.y.z:3389` or any other port (should time out).

## Day to day

| Task | Command / place |
|---|---|
| Update after code changes | `docker compose -f deploy/compose.yaml up -d --build` |
| Stop sharing temporarily | `tailscale serve --https=443 off` (or stop the container) |
| Stop the app | `docker compose -f deploy/compose.yaml down` |
| Remove a friend | Admin console ▸ *Machines* ▸ desktop ▸ *Share…* ▸ revoke |
| See who is connected | Admin console ▸ *Machines* (shared users are listed) |

Keep Windows, Docker Desktop and Tailscale updated; they are the parts
facing the network.
