# Family Time Guard

[English](README.md) | [Polski](README_PL.md)

Family Time Guard is a local-first computer time limiter for children. It supports Windows 10/11 and selected Debian-based Linux distributions. A small countdown window shows the child how much time remains, while a password-protected HTTPS dashboard lets a parent manage the limit from another device on the same home network.

No cloud account, subscription, telemetry, browser history tracking, keylogging, or screen recording is used.

> Version 1.3.0 currently has a Polish installer and Polish application interface. This guide explains the controls in English.

## Main features

- Counts only the active and unlocked session of the configured child account.
- Pauses the counter when the screen is locked, the child signs out, the computer sleeps, hibernates, or shuts down.
- Shows the remaining time in a window that can be minimized but does not control the limit.
- Warns the child 15, 5, and 1 minute before the time expires.
- Locks the session when the daily allowance is exhausted.
- Lets the parent set the daily limit, add time, lock the session, remove a manual lock, and shut down the computer from the local dashboard.
- Stores daily history and allows CSV export.
- Starts automatically with the operating system.
- Restarts the Windows agent after a crash or failure.
- Does not provide a child-side button for requesting more time.
- Allows simple passwords or PINs. Strong-password rules are not forced.

## Downloads

Ready-to-use packages are included in [`installers/`](installers/):

- `FamilyTimeGuard_Setup_v1.3.exe` for 64-bit Windows 10 and Windows 11
- `family-time-guard_1.3.0_all.deb` for Debian, Ubuntu, Linux Mint, Zorin OS, and compatible systems
- `SHA256SUMS.txt` for integrity verification

For normal use, download the correct installer. You do not need to build the project from source.

## Windows quick start

1. Sign in to an administrator account on the child's computer.
2. Run `FamilyTimeGuard_Setup_v1.3.exe`.
3. Confirm the exact Windows username of the child account.
4. Set the dashboard username and password. A new installation defaults to `admin` / `admin`.
5. Click `Zainstaluj / Aktualizuj`.
6. Restart the computer and sign in to the child account.
7. Open the dashboard on the child's computer at:

```text
https://127.0.0.1:8443/login
```

From a phone or another computer on the same home network, use:

```text
https://CHILD-COMPUTER-IP:8443/login
```

The browser will warn about a self-signed certificate. This is expected for the local dashboard.

The Windows installer downloads a private embedded Python runtime from the official Python server during the first installation. It verifies the downloaded archive before installing it and does not add Python globally to Windows.

Detailed instructions: [Windows and general user guide](docs/USER_GUIDE.md)

## Linux quick start

The included `.deb` package is intended for systems that use Debian packages and `systemd`, especially Debian, Ubuntu, Linux Mint, and Zorin OS.

1. Copy `family-time-guard_1.3.0_all.deb` to the child's computer.
2. Double-click the package and open it in the software manager.
3. Choose Install and provide the Linux administrator password.
4. Restart the computer, or sign out and sign back in to the child account.
5. Open the same local dashboard address shown above.

The package selects the first regular Linux user during the initial installation. You can change the monitored account in the dashboard after signing in.

Detailed instructions: [Windows and general user guide](docs/USER_GUIDE.md)

## Default dashboard credentials

```text
Username: admin
Password: admin
```

The program intentionally does not force a complex password. Change the default password after installation, especially if other people can access the home network. Never expose port 8443 directly to the public Internet with a simple password.

## What the child can and cannot do

The child can:

- see the remaining time,
- minimize the timer window,
- lock the screen,
- sign out,
- shut down the computer.

The child cannot use the timer window to:

- add time,
- change the daily limit,
- remove a policy lock,
- send a request for more time.

All time changes are available only in the authenticated dashboard.

## Updating an existing Windows installation

Do not uninstall versions 1.0, 1.1, or 1.2 first.

1. Run the new installer as administrator.
2. Verify the child username and dashboard username.
3. Leave both password fields empty to keep the current dashboard password.
4. Click `Zainstaluj / Aktualizuj`.

The update preserves the configuration, daily limit, added time, and history. It replaces the old startup mechanism with the Windows service used by version 1.3.

## Updating Linux

Open the newer `.deb` package in the software manager and choose Update or Install. Configuration and history in `/var/lib/family-time-guard` are preserved.

## Uninstalling

### Windows

Open:

```text
Windows Settings > Apps > Installed apps > Family Time Guard > Uninstall
```

You can also run the installer again and click `Odinstaluj`. The uninstaller asks whether configuration and history should also be deleted.

### Linux

Remove `Family Time Guard` from the software manager. A normal removal keeps the local data. A package purge removes `/var/lib/family-time-guard` as well.

## Local and remote access

For a stable address inside the home network, reserve the child's computer IP address in the router DHCP settings.

The application does not publish the dashboard to the Internet. For access outside the home, use a private VPN or authenticated tunnel. Do not configure direct router port forwarding for port 8443.

## Data stored by the application

Family Time Guard stores:

- the daily time limit,
- additional minutes granted for the current day,
- active and unlocked session time,
- manual lock state,
- daily history,
- administrative events such as login, limit changes, and added time.

It does not store visited websites, keystrokes, screenshots, document contents, or the list of running applications in version 1.3.0.

Windows data location:

```text
C:\ProgramData\FamilyTimeGuard
```

Linux data location:

```text
/var/lib/family-time-guard
```

See [PRIVACY.md](PRIVACY.md) for details.

## Important limitations

- The dashboard is available only while the child's computer is powered on and connected to the network.
- Remote unlock removes the Family Time Guard policy lock, but it does not bypass the normal Windows or Linux sign-in screen.
- Linux lock-state detection depends on the desktop environment correctly reporting session state through `systemd-logind`.
- The Windows installer is not commercially code-signed, so Microsoft Defender SmartScreen may show a warning on first launch.
- The current Windows and application interface is Polish.

## Repository structure

```text
installers/                 Ready-to-use Windows and Linux packages
src/app/                    Shared Python agent, dashboard, timer, and storage code
src/windows-host/           Native Windows service and timer host
src/windows-installer/      Native Windows installer source
packaging/linux/deb-root/   Debian package metadata and system integration
scripts/                    Test and build scripts
tests/                      Automated tests
docs/                       User, troubleshooting, update, and build documentation
```

## Tests

Run the Python tests on Linux or macOS:

```bash
./scripts/test.sh
```

On Windows PowerShell:

```powershell
./scripts/test.ps1
```

The repository also includes a GitHub Actions workflow that runs tests and checks both package builds.

## Building from source

See:

- [Building from source](docs/BUILDING.md)
- [Budowanie ze źródeł](docs/BUILDING_PL.md)

## Security

Read [SECURITY.md](SECURITY.md) before reporting a vulnerability. Do not post passwords, certificates, private addresses, or unsanitized logs in a public issue.

## License

Family Time Guard source code is available under the [MIT License](LICENSE). Third-party notices are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
