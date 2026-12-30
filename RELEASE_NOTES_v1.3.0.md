# Family Time Guard v1.3.0

Family Time Guard is a local computer time limiter for children. It includes a countdown window for the child and a password-protected management dashboard for a parent on the same home network.

## Highlights

- Windows 10/11 installer with a real auto-starting Windows service
- Debian package for Debian, Ubuntu, Linux Mint, Zorin OS, and compatible systems
- time counted only while the configured child session is active and unlocked
- counting paused when the screen is locked, the child signs out, or the computer sleeps
- local dashboard for changing the daily limit, adding time, locking, unlocking, exporting history, and shutting down the computer
- no child-side time-extension requests
- no cloud account, subscription, telemetry, browser tracking, or screen recording
- simple passwords and PINs supported

## Installation files

- `FamilyTimeGuard_Setup_v1.3.exe`
- `family-time-guard_1.3.0_all.deb`
- `SHA256SUMS.txt`

## Default login

```text
Username: admin
Password: admin
```

Change the default credentials after installation. Do not expose port 8443 directly to the Internet.

## Updating Windows 1.0 to 1.2

Run the new installer without uninstalling the old version. Leave the password fields empty to preserve the existing password. Configuration and history are retained.

## Notes

The Windows installer is not commercially code-signed, so SmartScreen may show a warning. The local dashboard uses a self-signed certificate, so the browser will also display a certificate warning.

The current installer and application interface are Polish. English and Polish instructions are included in the repository.
