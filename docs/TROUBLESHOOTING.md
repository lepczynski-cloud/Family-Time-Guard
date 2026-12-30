# Family Time Guard Troubleshooting

## The dashboard does not open on the child's computer

1. Enter exactly:

```text
https://127.0.0.1:8443/login
```

2. Use `https`, not `http`.
3. Accept the local certificate warning.
4. Run the installer as administrator and choose `Sprawdź działanie`, which means Check operation.
5. If the problem remains, use Install / Update to repair the files, service, and certificate.

## Windows 1.3.0 update leaves the service stopped

Version 1.3.0 contained a Windows service-host startup defect. Typical symptoms are a `STOPPED` service, a refused connection on port 8443, and no `service.log` file.

Run `FamilyTimeGuard_Setup_v1.3.1.exe` as administrator and choose `Zainstaluj / Aktualizuj`. Do not uninstall the existing version first. The repair preserves the configuration, limits, and history, replaces the service host, verifies its Windows callback before registration, and starts the service again.

## The dashboard works locally but not from a phone

1. Check the child's computer IPv4 address.
2. Use:

```text
https://IP-ADDRESS:8443/login
```

3. The phone and computer must be on the same network.
4. The Windows network profile should be Private.
5. A guest Wi-Fi network may isolate clients. Disable client isolation or use the normal home network.
6. Check whether a firewall or security application blocks port 8443.

## The IP address changes

Configure a DHCP reservation in the router for the child's computer. Do not assign a random static address without checking the router DHCP range.

## `Forbidden origin`

Update to version 1.3.1. Older builds could reject a valid login. Open the dashboard directly at its proper address and do not submit the form from a saved local copy of the page.

## The timer does not appear after Windows sign-in

1. Restart the computer.
2. Verify the exact child account name.
3. Run the installer as administrator and use the diagnostic function.
4. Check:

```text
C:\ProgramData\FamilyTimeGuard\service.log
C:\ProgramData\FamilyTimeGuard\agent.log
```

A missing optional error file does not itself indicate a failure. Such a file may be created only after a specific startup error.

## The application sometimes freezes

Version 1.3.1 uses a Windows service configured for automatic restart. Update older installations to 1.3.1 and restart the computer.

If the issue remains:

1. Run the installer diagnostic function.
2. Check the newest entries in `service.log` and `agent.log`.
3. Remove usernames, addresses, and private information before attaching logs to an issue.

## Time is counted while the screen is locked

This is not expected. Verify that the operating system is actually locked and showing its sign-in screen, rather than only turning off the display.

On Linux, inspect the session:

```bash
loginctl list-sessions
loginctl show-session SESSION-ID -p Name -p Active -p State -p LockedHint
```

If `LockedHint` is unavailable, the application pauses counting instead of guessing.

## Time is not counted on Linux

1. Check the exact child username in the dashboard.
2. Verify that the session appears in `loginctl list-sessions`.
3. Confirm that the system uses `systemd-logind`.
4. Inspect the service:

```bash
systemctl status family-time-guard.service
journalctl -u family-time-guard.service --no-pager -n 100
```

Some lightweight or unusual desktop environments do not report the lock state reliably.

## I forgot the dashboard password

On Windows, run the installer as administrator and use its credential update function.

Version 1.3 on Linux does not include a separate graphical reset tool. Back up the data and reconfigure the installation as the system administrator. Do not publish `config.json`, because it contains the password hash and local settings.

## The computer remains blocked after removing the manual lock

If the daily allowance is exhausted, add time or increase the limit. Removing the manual lock does not reset consumed time.

## The certificate is not trusted

This is expected because the application uses a locally generated self-signed HTTPS certificate. Do not ignore the warning if the address does not belong to the child's computer or if the certificate changes without a reinstall.

## Windows SmartScreen warns about the installer

The installer is not commercially code-signed. Verify its SHA-256 value using `installers/SHA256SUMS.txt` before using the Windows option to run the checked file.

## Safe information for a bug report

Include:

- application version,
- operating-system version,
- Linux distribution and desktop environment when applicable,
- steps to reproduce,
- expected and actual behavior,
- sanitized log excerpts.

Remove passwords, usernames, private addresses, certificates, and child information.
