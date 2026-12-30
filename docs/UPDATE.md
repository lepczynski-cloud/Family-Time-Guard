# Updating Family Time Guard

## Windows 1.0, 1.1, or 1.2 to 1.3

Do not uninstall the older version before updating.

1. Optionally back up `C:\ProgramData\FamilyTimeGuard`.
2. Run `installers/FamilyTimeGuard_Setup_v1.3.exe` as administrator.
3. Check the detected child account and dashboard username.
4. Leave the password fields empty to keep the current password.
5. Click `Zainstaluj / Aktualizuj`, which means Install / Update.
6. Restart the computer after installation.
7. Sign in to the child account and verify the timer.
8. Open `https://127.0.0.1:8443/login` and verify the dashboard.

The update preserves the limit, extra time, history, and configuration. Version 1.3 replaces the older startup task with a Windows service.

## Repairing version 1.3

Run the same installer and choose Install / Update. This is also the normal repair method when program files or the local certificate are missing.

## Linux

Open the newer `.deb` file in the software manager and choose Install or Update. Data stored in `/var/lib/family-time-guard` is preserved.

Command-line installation is also possible:

```bash
sudo apt install ./family-time-guard_1.3.0_all.deb
```

## Downgrading

Downgrading is not recommended. An older version may not understand the configuration or service mechanism used by version 1.3. Back up the data directory before experimenting.
