# Family Time Guard

[English](README.md) | [Polski](README_PL.md)

Family Time Guard to lokalny program do ograniczania czasu korzystania z komputera przez dziecko. Obsługuje Windows 10/11 oraz wybrane dystrybucje Linux oparte na Debianie. Małe okno pokazuje dziecku pozostały czas, a zabezpieczony hasłem panel HTTPS pozwala rodzicowi zarządzać limitem z telefonu lub innego komputera w tej samej sieci domowej.

Program nie wymaga konta w chmurze, abonamentu ani zewnętrznego serwera. Nie śledzi historii przeglądania, nie zapisuje klawiszy i nie wykonuje zrzutów ekranu.

## Najważniejsze możliwości

- Naliczanie czasu tylko wtedy, gdy wskazane konto dziecka ma aktywną i odblokowaną sesję.
- Zatrzymanie licznika po zablokowaniu ekranu, wylogowaniu, uśpieniu, hibernacji lub wyłączeniu komputera.
- Okno z pozostałym czasem, które można zminimalizować, ale które nie steruje samym limitem.
- Ostrzeżenia 15, 5 i 1 minutę przed końcem czasu.
- Zablokowanie sesji po wykorzystaniu dziennego limitu.
- Zmiana limitu, dodawanie czasu, blokowanie, zdjęcie ręcznej blokady i zdalne wyłączenie przez lokalny panel administratora.
- Historia dzienna i eksport danych do CSV.
- Automatyczny start razem z systemem.
- Automatyczne ponowne uruchamianie agenta Windows po awarii lub zawieszeniu.
- Brak przycisku pozwalającego dziecku prosić o dodatkowy czas.
- Możliwość użycia prostego hasła lub PIN-u. Program nie wymusza złożonych zasad hasła.

## Pliki instalacyjne

Gotowe pakiety znajdują się w katalogu [`installers/`](installers/):

- `FamilyTimeGuard_Setup_v1.3.exe` dla 64-bitowego Windows 10 i Windows 11
- `family-time-guard_1.3.0_all.deb` dla Debian, Ubuntu, Linux Mint, Zorin OS i zgodnych systemów
- `SHA256SUMS.txt` do sprawdzenia integralności plików

Do zwykłego używania programu wystarczy właściwy instalator. Nie trzeba samodzielnie budować aplikacji ze źródeł.

## Szybka instalacja na Windows

1. Zaloguj się na konto administratora na komputerze dziecka.
2. Uruchom `FamilyTimeGuard_Setup_v1.3.exe`.
3. Sprawdź dokładną nazwę konta Windows dziecka.
4. Ustaw login i hasło do panelu. Nowa instalacja domyślnie używa `admin` / `admin`.
5. Kliknij `Zainstaluj / Aktualizuj`.
6. Uruchom komputer ponownie i zaloguj konto dziecka.
7. Otwórz panel na komputerze dziecka:

```text
https://127.0.0.1:8443/login
```

Z telefonu lub innego komputera w tej samej sieci użyj:

```text
https://ADRES-IP-KOMPUTERA-DZIECKA:8443/login
```

Przeglądarka pokaże ostrzeżenie o samopodpisanym certyfikacie. Jest to oczekiwane dla lokalnego panelu.

Podczas pierwszej instalacji program pobiera prywatne środowisko Python z oficjalnego serwera Python. Instalator sprawdza pobrany plik i nie instaluje Pythona globalnie w systemie.

Dokładna instrukcja: [Instrukcja użytkownika](docs/USER_GUIDE_PL.md)

## Szybka instalacja na Linux

Pakiet `.deb` jest przeznaczony dla systemów używających pakietów Debian i `systemd`, przede wszystkim Debian, Ubuntu, Linux Mint i Zorin OS.

1. Skopiuj `family-time-guard_1.3.0_all.deb` na komputer dziecka.
2. Kliknij plik dwukrotnie i otwórz go w menedżerze oprogramowania.
3. Wybierz instalację i podaj hasło administratora Linux.
4. Uruchom komputer ponownie albo wyloguj i ponownie zaloguj konto dziecka.
5. Otwórz lokalny panel pod adresem pokazanym wyżej.

Przy pierwszej instalacji pakiet wybiera pierwsze zwykłe konto Linux. Po zalogowaniu do panelu możesz zmienić monitorowane konto.

Dokładna instrukcja: [Instrukcja użytkownika](docs/USER_GUIDE_PL.md)

## Domyślne dane logowania

```text
Login: admin
Hasło: admin
```

Program celowo nie wymusza silnego hasła. Po instalacji warto zmienić domyślne hasło, szczególnie gdy inne osoby mają dostęp do sieci domowej. Nie wystawiaj portu 8443 bezpośrednio do Internetu przy prostym haśle.

## Co może zrobić dziecko

Dziecko może:

- sprawdzić pozostały czas,
- zminimalizować okno licznika,
- zablokować ekran,
- wylogować się,
- wyłączyć komputer.

Dziecko nie może przez okno licznika:

- dodać czasu,
- zmienić dziennego limitu,
- zdjąć blokady programu,
- wysłać prośby o dodatkowy czas.

Wszystkie zmiany czasu są dostępne wyłącznie po zalogowaniu do panelu administratora.

## Aktualizacja wcześniejszej wersji Windows

Nie odinstalowuj wcześniej wersji 1.0, 1.1 ani 1.2.

1. Uruchom nowy instalator jako administrator.
2. Sprawdź nazwę konta dziecka i login panelu.
3. Pozostaw oba pola hasła puste, aby zachować obecne hasło.
4. Kliknij `Zainstaluj / Aktualizuj`.

Aktualizacja zachowuje konfigurację, dzienny limit, dodatkowy czas i historię. Zastępuje też starszy mechanizm autostartu usługą Windows używaną przez wersję 1.3.

## Aktualizacja Linux

Otwórz nowszy pakiet `.deb` w menedżerze oprogramowania i wybierz aktualizację albo instalację. Konfiguracja i historia w `/var/lib/family-time-guard` pozostaną zachowane.

## Odinstalowanie

### Windows

Otwórz:

```text
Ustawienia Windows > Aplikacje > Zainstalowane aplikacje > Family Time Guard > Odinstaluj
```

Możesz również ponownie uruchomić instalator i kliknąć `Odinstaluj`. Program zapyta, czy usunąć także konfigurację i historię.

### Linux

Usuń `Family Time Guard` w menedżerze oprogramowania. Zwykłe usunięcie zachowuje dane lokalne. Pełne usunięcie pakietu typu `purge` usuwa również `/var/lib/family-time-guard`.

## Stały adres i dostęp spoza domu

Aby adres panelu w sieci domowej się nie zmieniał, ustaw w routerze rezerwację DHCP dla komputera dziecka.

Program nie udostępnia panelu automatycznie w Internecie. Do dostępu spoza domu użyj prywatnego VPN albo tunelu z dodatkowym uwierzytelnianiem. Nie konfiguruj bezpośredniego przekierowania portu 8443 na routerze.

## Jakie dane są zapisywane

Family Time Guard zapisuje:

- dzienny limit,
- dodatkowe minuty przyznane na bieżący dzień,
- czas aktywnej i odblokowanej sesji,
- stan ręcznej blokady,
- historię dzienną,
- zdarzenia administracyjne, na przykład logowanie, zmianę limitu i dodanie czasu.

Program nie zapisuje odwiedzanych stron, klawiszy, zrzutów ekranu, treści dokumentów ani listy uruchomionych aplikacji w wersji 1.3.0.

Dane Windows:

```text
C:\ProgramData\FamilyTimeGuard
```

Dane Linux:

```text
/var/lib/family-time-guard
```

Więcej informacji znajduje się w [PRIVACY.md](PRIVACY.md).

## Ważne ograniczenia

- Panel działa tylko wtedy, gdy komputer dziecka jest włączony i połączony z siecią.
- Zdalne zdjęcie blokady usuwa blokadę Family Time Guard, ale nie omija normalnego logowania do Windows lub Linux.
- W Linux wykrywanie blokady zależy od prawidłowego raportowania sesji przez środowisko graficzne i `systemd-logind`.
- Instalator Windows nie jest podpisany komercyjnym certyfikatem, dlatego SmartScreen może pokazać ostrzeżenie przy pierwszym uruchomieniu.

## Układ repozytorium

```text
installers/                 Gotowe instalatory Windows i Linux
src/app/                    Wspólny agent Python, panel, licznik i baza danych
src/windows-host/           Natywna usługa i host licznika Windows
src/windows-installer/      Kod natywnego instalatora Windows
packaging/linux/deb-root/   Metadane i integracja pakietu Debian
scripts/                    Skrypty testowania i budowania
tests/                      Testy automatyczne
docs/                       Instrukcje, diagnostyka, aktualizacja i budowanie
```

## Testy

Linux lub macOS:

```bash
./scripts/test.sh
```

Windows PowerShell:

```powershell
./scripts/test.ps1
```

Repozytorium zawiera również workflow GitHub Actions, który uruchamia testy i sprawdza budowanie obu pakietów.

## Budowanie ze źródeł

Zobacz:

- [Budowanie ze źródeł](docs/BUILDING_PL.md)
- [Building from source](docs/BUILDING.md)

## Bezpieczeństwo

Przed zgłoszeniem podatności przeczytaj [SECURITY.md](SECURITY.md). Nie dodawaj publicznie haseł, certyfikatów, prywatnych adresów ani pełnych logów zawierających dane osobowe.

## Licencja

Kod źródłowy Family Time Guard jest dostępny na licencji [MIT](LICENSE). Informacje o używanych składnikach znajdują się w [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
