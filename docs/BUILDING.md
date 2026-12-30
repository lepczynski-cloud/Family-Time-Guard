# Building Family Time Guard from Source

## Common requirements

- Python 3.10 or newer for tests
- OpenSSL available in `PATH` for HTTPS server tests
- Git

The application uses only the Python standard library. There is no `requirements.txt`, and no PyPI packages are required.

## Running tests

Linux or macOS:

```bash
./scripts/test.sh
```

Windows PowerShell:

```powershell
./scripts/test.ps1
```

The tests create a temporary OpenSSL certificate and do not modify an installed Family Time Guard instance.

## Building the Windows installer

### Requirements

- Go 1.23 or newer
- PowerShell 5.1 or PowerShell 7
- approximately 50 MB of free space

Run from the repository root:

```powershell
./scripts/build-windows.ps1
```

The script:

1. Builds the native Windows host from `src/windows-host`.
2. Copies the host and `src/app` into a temporary payload.
3. Creates `src/windows-installer/payload.zip` required by `go:embed`.
4. Builds the installer from `src/windows-installer`.
5. Removes the temporary embedded payload.
6. Writes the installer and SHA-256 file to `dist/`.

Expected output:

```text
dist/FamilyTimeGuard_Setup_v1.3.1.exe
```

On Linux or macOS with Go and `zip`, the same Windows binaries can be cross-compiled with:

```bash
./scripts/build-windows-cross.sh
```

The installer downloads a private Python runtime when it is used on the target computer. Building the installer itself does not download Python.

## Building the Linux DEB package

### Requirements

- Linux with `dpkg-deb`
- standard `bash`, `cp`, `sed`, `chmod`, and `sha256sum` tools

Run:

```bash
./scripts/build-linux-deb.sh
```

The script creates a staging directory under `build/`, copies `src/app`, adds metadata from `packaging/linux/deb-root`, and writes the package to `dist/`.

Expected output:

```text
dist/family-time-guard_1.3.1_all.deb
```

## Changing the version

For a new release, update the version in:

- `VERSION`
- `src/app/main.py`
- `src/windows-host/main_windows.go`
- `src/windows-installer/main_windows.go`
- installer filenames and documentation when needed
- `CHANGELOG.md`

The scripts read `VERSION` for the DEB package and output information, but the source files still contain their own version constants. Verify that all values match before release.

## Pre-release checklist

1. Run all tests.
2. Build the Windows installer and DEB package.
3. Verify SHA-256 values.
4. Install both packages on clean test systems.
5. Verify startup after reboot.
6. Verify that only an active and unlocked session is counted.
7. Verify the policy lock after the allowance expires.
8. Test an update from the previous release.
9. Test uninstallation with both data retention and data removal.
10. Test the dashboard locally and from a second device on the network.

## GitHub Actions

`.github/workflows/ci.yml`:

- runs the Python tests,
- builds the DEB package,
- builds the Windows installer,
- uploads the packages as workflow artifacts.

The workflow does not publish a website and does not deploy the application to a cloud service.
