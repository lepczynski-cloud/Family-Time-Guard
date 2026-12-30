# Installers

## English

- `FamilyTimeGuard_Setup_v1.3.exe` installs, updates, repairs, diagnoses, changes credentials, and uninstalls Family Time Guard on 64-bit Windows 10 and Windows 11.
- `family-time-guard_1.3.0_all.deb` installs Family Time Guard on supported Debian-based Linux systems using `systemd`.
- `SHA256SUMS.txt` contains SHA-256 values for both files.

From the repository root, verify the Windows installer with PowerShell:

```powershell
Get-FileHash .\installers\FamilyTimeGuard_Setup_v1.3.exe -Algorithm SHA256
```

Verify both files on Linux:

```bash
cd installers
sha256sum -c SHA256SUMS.txt
```

## Polski

- `FamilyTimeGuard_Setup_v1.3.exe` instaluje, aktualizuje, naprawia, diagnozuje, zmienia dane logowania i odinstalowuje Family Time Guard na 64-bitowym Windows 10 i Windows 11.
- `family-time-guard_1.3.0_all.deb` instaluje program na obsługiwanych systemach Linux opartych na Debianie i `systemd`.
- `SHA256SUMS.txt` zawiera sumy SHA-256 obu plików.

Sprawdzenie instalatora z głównego katalogu repozytorium na Windows PowerShell:

```powershell
Get-FileHash .\installers\FamilyTimeGuard_Setup_v1.3.exe -Algorithm SHA256
```

Sprawdzenie obu plików na Linux:

```bash
cd installers
sha256sum -c SHA256SUMS.txt
```
