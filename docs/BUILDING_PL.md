# Budowanie Family Time Guard ze źródeł

## Wymagania wspólne

- Python 3.10 lub nowszy do testów
- OpenSSL dostępny w `PATH` do testów serwera HTTPS
- Git

Program korzysta wyłącznie ze standardowej biblioteki Python. Nie ma pliku `requirements.txt` i nie wymaga instalowania pakietów z PyPI.

## Uruchamianie testów

Linux lub macOS:

```bash
./scripts/test.sh
```

Windows PowerShell:

```powershell
./scripts/test.ps1
```

Testy tworzą tymczasowy certyfikat OpenSSL i nie modyfikują systemowej instalacji programu.

## Budowanie instalatora Windows

### Wymagania

- Go 1.23 lub nowszy
- PowerShell 5.1 albo PowerShell 7
- około 50 MB wolnego miejsca

Uruchom w katalogu repozytorium:

```powershell
./scripts/build-windows.ps1
```

Skrypt:

1. Buduje natywny host Windows z `src/windows-host`.
2. Kopiuje host i `src/app` do tymczasowego payloadu.
3. Tworzy `src/windows-installer/payload.zip` wymagany przez `go:embed`.
4. Buduje instalator z `src/windows-installer`.
5. Usuwa tymczasowy payload.
6. Zapisuje instalator i sumę SHA-256 w `dist/`.

Oczekiwany plik:

```text
dist/FamilyTimeGuard_Setup_v1.3.1.exe
```

Na Linux lub macOS z Go i narzędziem `zip` można zbudować te same pliki Windows przez kompilację krzyżową:

```bash
./scripts/build-windows-cross.sh
```

Instalator podczas użycia na komputerze docelowym pobiera prywatne środowisko Python. Sam proces kompilacji instalatora nie pobiera Pythona.

## Budowanie pakietu Linux DEB

### Wymagania

- system Linux z `dpkg-deb`
- standardowe narzędzia `bash`, `cp`, `sed`, `chmod` i `sha256sum`

Uruchom:

```bash
./scripts/build-linux-deb.sh
```

Skrypt tworzy katalog roboczy w `build/`, kopiuje kod z `src/app`, dodaje metadane z `packaging/linux/deb-root` i zapisuje wynik w `dist/`.

Oczekiwany plik:

```text
dist/family-time-guard_1.3.1_all.deb
```

## Zmiana wersji

Przy wydaniu nowej wersji zmień numer w:

- `VERSION`
- `src/app/main.py`
- `src/windows-host/main_windows.go`
- `src/windows-installer/main_windows.go`
- nazwach plików instalacyjnych i dokumentacji, jeżeli format nazwy uległ zmianie
- `CHANGELOG.md`

Skrypty odczytują `VERSION` dla pakietu DEB i informacji wyjściowych, ale kod źródłowy nadal zawiera własne stałe wersji. Przed wydaniem sprawdź ich zgodność.

## Kontrola przed wydaniem

1. Uruchom wszystkie testy.
2. Zbuduj instalator Windows i pakiet DEB.
3. Sprawdź sumy SHA-256.
4. Zainstaluj pakiety na czystej maszynie testowej.
5. Sprawdź start po restarcie.
6. Sprawdź naliczanie tylko aktywnej i odblokowanej sesji.
7. Sprawdź blokadę po wykorzystaniu limitu.
8. Sprawdź aktualizację z poprzedniej wersji.
9. Sprawdź odinstalowanie z zachowaniem i usunięciem danych.
10. Sprawdź panel lokalnie i z drugiego urządzenia w sieci.

## GitHub Actions

Workflow `.github/workflows/ci.yml`:

- uruchamia testy Python,
- buduje pakiet DEB,
- buduje instalator Windows,
- zapisuje pakiety jako artefakty workflow.

Workflow nie publikuje strony WWW i nie wdraża programu do żadnej chmury.
