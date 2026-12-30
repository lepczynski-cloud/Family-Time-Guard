# Family Time Guard 1.3 User Guide

[Polska wersja](USER_GUIDE_PL.md)

## 1. How the application works

Family Time Guard has two main components:

1. A background service that counts time and enforces the limit.
2. A small desktop window that shows the child how much time remains.

The timer window does not store or control the limit. Closing it does not disable enforcement. On Windows, the service starts the timer again if its process is terminated.

Time is counted only when the configured child account has an active and unlocked session. Counting pauses when the screen is locked, the child signs out, another account becomes active, the computer sleeps, hibernates, or shuts down.

## 2. Installation on Windows 10 or Windows 11

### Requirements

- 64-bit Windows 10 or Windows 11
- an administrator account for installation
- Internet access during the first installation
- a separate standard Windows account used by the child

The child account should not have administrator permissions. A Windows administrator can stop services, remove applications, or modify protected files.

### New installation

1. Download `installers/FamilyTimeGuard_Setup_v1.3.1.exe`.
2. Run it as administrator.
3. Enter the exact Windows username of the child account.
4. Set the dashboard administrator username.
5. Set a password. It may be a simple password or PIN. The application does not require special characters or a complex format.
6. Click `Zainstaluj / Aktualizuj`, which means Install / Update.
7. Wait for the success message.
8. Restart the computer.
9. Sign in to the child account and verify that the remaining-time window appears.

During the first installation, the installer downloads a private Python runtime from the official Python server and verifies its SHA-256 checksum. Python is not installed globally in Windows.

### Installation locations

Program files:

```text
C:\Program Files\FamilyTimeGuard
```

Configuration, history, certificate, and logs:

```text
C:\ProgramData\FamilyTimeGuard
```

## 3. Updating Windows versions 1.0, 1.1, or 1.2 to 1.3

Do not uninstall the older version first.

1. Run `FamilyTimeGuard_Setup_v1.3.1.exe` as administrator.
2. Verify that the previous configuration was detected.
3. Check the child username and administrator username.
4. Leave both new-password fields empty to keep the current dashboard password.
5. Click `Zainstaluj / Aktualizuj`.
6. Restart the computer after the update.

The update preserves:

- the daily limit,
- extra time for the current day,
- history,
- the configured child account,
- the current username and password when the password fields remain empty.

Version 1.3 removes the older startup mechanism and registers a Windows service. The service starts with Windows and restarts the agent after a failure.

## 4. Installation on Linux

### Supported systems

The `.deb` package is intended for distributions that use Debian packages and `systemd`, especially:

- Debian,
- Ubuntu,
- Linux Mint,
- Zorin OS.

It is not intended for Fedora, openSUSE, Arch, or systems without `.deb` package support.

### Graphical installation

1. Copy `installers/family-time-guard_1.3.1_all.deb` to the child's computer.
2. Double-click the package.
3. Open it in the software manager.
4. Choose Install.
5. Enter the Linux administrator password.
6. Restart the computer, or sign out and sign back in to the child account.

The package chooses the first regular system account during initial installation. Verify the selected account in the dashboard.

### Linux data location

```text
/var/lib/family-time-guard
```

Service name:

```text
family-time-guard.service
```

## 5. Opening the administrator dashboard

On the child's computer:

```text
https://127.0.0.1:8443/login
```

From a phone or another computer on the same network:

```text
https://CHILD-COMPUTER-IP:8443/login
```

Default credentials for a new installation:

```text
Username: admin
Password: admin
```

The browser will show a warning for the self-signed certificate. This is expected. The certificate is created locally during installation.

## 6. Dashboard functions

### Adding time

You can add 15, 30, 60, or a custom number of minutes. Extra time applies only to the current day and is added to the daily limit.

### Changing the daily limit

The allowance resets at midnight according to the child's computer clock. The supported range is 1 to 1440 minutes per day.

### Manual lock

`Zablokuj teraz` means Lock now. It activates a lock regardless of the remaining allowance. `Zdejmij blokadę` means Remove manual lock.

If the daily allowance is already exhausted, removing only the manual lock is not enough. Add time or increase the daily limit.

### Remote shutdown

The dashboard can request a computer shutdown. On Linux, shutdown is scheduled for about one minute later. On Windows, behavior depends on the current system state and service permissions.

### History

The dashboard shows the last 14 days. The complete history can also be exported as CSV.

### Changing the child account

Enter the exact operating-system username and confirm the change using the current dashboard password. The service will use the new account without manual configuration-file editing.

### Changing the dashboard credentials

Enter the current password, the new username, and an optional new password. Leaving the new-password field empty changes only the username.

Changing credentials invalidates current dashboard sessions and requires signing in again.

## 7. Timer behavior

- Active and unlocked child session: time is counted.
- Locked screen: time is not counted.
- Child signed out: time is not counted.
- Another account is active: child time is not counted.
- Computer sleeping or powered off: time is not counted.
- Computer left unlocked without keyboard or mouse activity: time is counted.

The application does not measure keyboard or mouse activity. Its purpose is to limit active, unlocked session time.

## 8. Stable dashboard address at home

The computer IP address may change after a router or computer restart. Configure a DHCP reservation for the child's computer in the router. The dashboard can then use a stable local address, for example:

```text
https://192.168.1.50:8443/login
```

Use an address valid for your own network. Do not copy the example without checking the router configuration.

## 9. Access outside the home

The application does not publish the dashboard to the Internet. Use a private VPN or an authenticated tunnel for remote access.

Do not forward port 8443 directly from the router, especially when using a simple password. The child's computer must be powered on and connected to the Internet for remote access to work.

## 10. Backup

Before a major update, you can copy the data directory.

Windows:

```text
C:\ProgramData\FamilyTimeGuard
```

Linux:

```text
/var/lib/family-time-guard
```

The directory contains a password hash, not the clear-text password. It still includes history and the private certificate key, so keep the backup secure.

## 11. Uninstallation

### Windows

```text
Settings > Apps > Installed apps > Family Time Guard > Uninstall
```

You can also run the installer and choose `Odinstaluj`, which means Uninstall.

### Linux

Remove the package in the software manager. A normal removal keeps the data. A package purge removes the configuration and history as well.

## 12. Troubleshooting

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
