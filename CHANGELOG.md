# Changelog

All notable changes to Family Time Guard are documented here.

## 1.3.1 - 2026-12-30

### Fixed

- Fixed the Windows service host exiting before startup because the service-main callback did not satisfy the `syscall.NewCallback` return-value contract.
- Added compile-time callback signature checks to prevent the same regression.
- Added a Windows host self-test that runs before service registration during installation or update.
- Service logging now starts before service-control registration, so early startup failures are written to `service.log`.
- Installer errors and diagnostics now include the service configuration, process state, and recent service and agent logs.

### Changed

- Windows service registration is explicitly configured as an automatic LocalSystem own-process service.
- The installer waits longer for the local HTTPS health check after updating an existing installation.

## 1.3.0 - 2026-12-30

### Added

- Windows service architecture with automatic startup and recovery.
- Windows timer supervision and restart after process termination.
- Debian package for Debian, Ubuntu, Linux Mint, Zorin OS, and compatible systems.
- Linux session detection through `systemd-logind` and `loginctl`.
- Administrator username in addition to the password.
- Dashboard option for changing the monitored operating-system account.
- Remote shutdown action.
- GitHub-ready source layout, build scripts, bilingual documentation, tests, and CI.

### Changed

- Usage is counted only for an active and unlocked child session.
- Locking, signing out, sleep, hibernation, and shutdown stop counting.
- Time changes are available only in the authenticated dashboard.
- Simple passwords and PINs are accepted without forced complexity rules.
- Existing Windows versions can be updated without removing history or configuration.

### Removed

- Child-side requests for additional time.
- Application-list collection from the 1.3.0 scope.

## 1.2.0

- Fixed valid logins being rejected with `Forbidden origin`.
- Added credential change and uninstall controls to the Windows installer.
- Improved diagnostics and startup-error messaging.

## 1.1.0

- Added a graphical Windows installer and repair workflow.
- Added installation diagnostics and application registration.

## 1.0.0

- Initial Windows proof of concept with a local HTTPS dashboard, daily limit, timer, history, and session lock.
