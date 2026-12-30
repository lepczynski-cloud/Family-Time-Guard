# Family Time Guard

**English** | [Polski](README_PL.md)

<p align="center">
  <img src="docs/images/overview.png" alt="Family Time Guard child countdown and parent dashboard" width="100%">
</p>

Family Time Guard is a local computer-time limiter for children on Windows and selected Debian-based Linux systems. The child sees a small countdown window, while a parent manages the daily allowance from a password-protected dashboard on the home network.

The application works without a cloud account, subscription, telemetry, browser-history tracking, keylogging, or screen recording.

> The application and installer interface in version 1.3 are currently in Polish. This README and the user guide explain the controls in English.

## Features

- Counts time only while the configured child account is signed in, active, and unlocked.
- Pauses the counter after screen lock, sign-out, sleep, hibernation, or shutdown.
- Shows the remaining allowance in a window that can be minimized but not closed normally.
- Warns the child 15, 5, and 1 minute before the allowance expires.
- Locks the session when no time remains.
- Lets the parent set the daily limit, add time, lock the session, remove a manual lock, and shut down the computer.
- Stores daily usage history locally and supports CSV export.
- Starts automatically with Windows or Linux.
- Does not provide a child-side request-more-time button.
- Accepts simple passwords or PINs. Complex-password rules are not forced.

## Interface

### Child countdown

<p align="center">
  <img src="docs/images/child-timer.png" alt="Family Time Guard child countdown window" width="760">
</p>

The child window only displays the remaining time and warnings. It cannot change the limit or add time.

### Parent dashboard

<p align="center">
  <img src="docs/images/admin-dashboard.png" alt="Family Time Guard parent dashboard" width="100%">
</p>

The dashboard is available from the child's computer, a phone, or another computer on the same local network. The preview uses demonstration data. Window decorations can vary by operating-system theme.

## Downloads

Ready-to-use packages are in [`installers/`](installers/):

- `FamilyTimeGuard_Setup_v1.3.1.exe` for 64-bit Windows 10 and Windows 11
- `family-time-guard_1.3.1_all.deb` for Debian, Ubuntu, Linux Mint, Zorin OS, and compatible systems
- `SHA256SUMS.txt` for integrity verification

For normal use, install the matching package. Building from source is not required.

## Quick start

### Windows 10 or Windows 11

1. Sign in to an administrator account on the child's computer.
2. Run `installers/FamilyTimeGuard_Setup_v1.3.1.exe`.
3. Confirm the exact Windows username of the child account.
4. Set the dashboard username and password, or keep the new-installation defaults.
5. Click `Zainstaluj / Aktualizuj`.
6. Restart the computer and sign in to the child account.

The installer registers Family Time Guard in **Settings > Apps > Installed apps**, so it can be updated, repaired, or removed like a normal Windows application.

### Debian-based Linux

1. Copy `installers/family-time-guard_1.3.1_all.deb` to the child's computer.
2. Open it in the system software manager.
3. Choose Install and provide the Linux administrator password.
4. Restart the computer, or sign out and sign back in to the child account.

The package is intended for systems using Debian packages and `systemd`, including Debian, Ubuntu, Linux Mint, and Zorin OS.

## Open the dashboard

On the child's computer:

```text
https://127.0.0.1:8443/login
```

From another device on the same home network:

```text
https://CHILD-COMPUTER-IP:8443/login
```

Default credentials for a new installation:

```text
Username: admin
Password: admin
```

The browser will warn about a locally generated, self-signed certificate. Change the default password after the first sign-in, especially when other people can access the home network.

Do not expose port `8443` directly to the public Internet. For access outside the home, use a private VPN or an authenticated tunnel.

## Updating

### Windows

Run the newer installer as administrator and choose `Zainstaluj / Aktualizuj`. Do not uninstall versions 1.0, 1.1, 1.2, or 1.3.0 first. Leave the password fields empty to preserve the current dashboard password.

The update keeps the configuration, daily limit, additional time, and history.
Version 1.3.1 also repairs the Windows service startup problem present in 1.3.0.

### Linux

Open the newer `.deb` package in the software manager and choose Update or Install. Configuration and history in `/var/lib/family-time-guard` are preserved.

## Uninstalling

- **Windows:** Settings > Apps > Installed apps > Family Time Guard > Uninstall
- **Linux:** remove Family Time Guard in the software manager

A normal Linux removal preserves local data. Package purge removes it. The Windows uninstaller asks whether configuration and history should also be deleted.

## Documentation

| Topic | English | Polski |
|---|---|---|
| Complete user guide | [User guide](docs/USER_GUIDE.md) | [Instrukcja użytkownika](docs/USER_GUIDE_PL.md) |
| Troubleshooting | [Troubleshooting](docs/TROUBLESHOOTING.md) | [Diagnostyka](docs/TROUBLESHOOTING_PL.md) |
| Building from source | [Build guide](docs/BUILDING.md) | [Budowanie](docs/BUILDING_PL.md) |
| Architecture | [Architecture](docs/ARCHITECTURE.md) | English |
| Privacy | [Privacy](PRIVACY.md) | [Prywatność](PRIVACY.md#polski) |
| Security | [Security](SECURITY.md) | [Bezpieczeństwo](SECURITY.md#zasady-bezpieczeństwa) |

## Privacy and stored data

Family Time Guard stores the limit, granted minutes, active unlocked session time, lock state, daily history, and administrative events on the child's computer.

It does not store visited websites, keystrokes, screenshots, document contents, or a list of running applications in version 1.3.1.

Data locations:

```text
Windows: C:\ProgramData\FamilyTimeGuard
Linux:   /var/lib/family-time-guard
```

## Tests and source builds

Run tests on Linux or macOS:

```bash
./scripts/test.sh
```

Run tests in Windows PowerShell:

```powershell
./scripts/test.ps1
```

Build instructions are available in [`docs/BUILDING.md`](docs/BUILDING.md). GitHub Actions also tests the project and builds both installation packages.

## Important limitations

- The dashboard is available only while the child's computer is powered on and connected to the network.
- Removing a Family Time Guard lock does not bypass the normal Windows or Linux sign-in screen.
- Linux lock-state detection depends on the desktop environment correctly reporting session state through `systemd-logind`.
- The Windows installer is not commercially code-signed, so Microsoft Defender SmartScreen can display a warning on first launch.

## License

Family Time Guard is released under the [MIT License](LICENSE). Third-party notices are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
