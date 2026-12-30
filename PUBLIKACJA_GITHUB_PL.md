# Publikacja repozytorium na GitHub

## Rekomendowana nazwa

```text
Family-Time-Guard
```

## Rekomendowany opis

```text
Local-first parental computer time limiter for Windows and Linux with a child countdown timer and a password-protected LAN dashboard. No cloud, telemetry, subscription, or tracking.
```

## Tagi

```text
parental-control
screen-time
windows
linux
local-first
privacy
python
golang
self-hosted
family-safety
time-limit
computer-time
```

## Najprostsza publikacja przez przeglądarkę

1. Utwórz na GitHub nowe publiczne repozytorium `Family-Time-Guard`.
2. Nie zaznaczaj tworzenia dodatkowego README, `.gitignore` ani licencji.
3. Rozpakuj paczkę repozytorium.
4. Otwórz rozpakowany katalog `Family-Time-Guard-GitHub-v1.3.0`.
5. Dodaj do repozytorium całą zawartość katalogu, a nie sam katalog nadrzędny.
6. Upewnij się, że dodane zostały również `.github`, `.gitignore`, `.gitattributes` i `.editorconfig`.
7. Użyj komunikatu:

```text
Initial release of Family Time Guard v1.3.0
```

8. Dodaj tagi z listy powyżej.
9. Nie konfiguruj GitHub Pages i pozostaw pole strony projektu puste.

## Pierwsze wydanie

1. Otwórz sekcję Releases.
2. Utwórz tag `v1.3.0`.
3. Ustaw tytuł:

```text
Family Time Guard v1.3.0 - Windows and Linux
```

4. Skopiuj opis z `RELEASE_NOTES_v1.3.0.md`.
5. Dodaj pliki z katalogu `installers`:

```text
FamilyTimeGuard_Setup_v1.3.exe
family-time-guard_1.3.0_all.deb
SHA256SUMS.txt
```

## Publikacja przez Git

Po utworzeniu pustego repozytorium wykonaj w rozpakowanym katalogu:

```bash
git init
git add .
git commit -m "Initial release of Family Time Guard v1.3.0"
git branch -M main
git remote add origin ADRES_TWOJEGO_REPOZYTORIUM
git push -u origin main
```

Przed wykonaniem poleceń sprawdź, czy znajdujesz się w katalogu zawierającym `README.md`, `README_PL.md`, `src`, `installers` i `.github`.
