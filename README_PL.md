# Family Time Guard

[English](README.md) | **Polski**

<p align="center">
  <img src="docs/images/overview.png" alt="Licznik dziecka i panel rodzica Family Time Guard" width="100%">
</p>

Family Time Guard to lokalny program ograniczający czas korzystania z komputera przez dziecko na Windows oraz wybranych systemach Linux opartych na Debianie. Dziecko widzi małe okno z odliczaniem, a rodzic zarządza dziennym limitem przez zabezpieczony hasłem panel w sieci domowej.

Program nie wymaga konta w chmurze, abonamentu ani zewnętrznego serwera. Nie śledzi historii przeglądania, nie zapisuje klawiszy i nie wykonuje zrzutów ekranu.

## Najważniejsze możliwości

- Naliczanie czasu tylko wtedy, gdy wskazane konto dziecka jest zalogowane, aktywne i odblokowane.
- Zatrzymanie licznika po zablokowaniu ekranu, wylogowaniu, uśpieniu, hibernacji lub wyłączeniu komputera.
- Okno z pozostałym czasem, które można zminimalizować, ale którego nie można normalnie zamknąć.
- Ostrzeżenia 15, 5 i 1 minutę przed końcem czasu.
- Zablokowanie sesji po wykorzystaniu limitu.
- Zmiana limitu, dodawanie czasu, blokowanie, zdjęcie ręcznej blokady i zdalne wyłączenie komputera przez panel rodzica.
- Lokalna historia dzienna oraz eksport do CSV.
- Automatyczny start razem z Windows lub Linux.
- Brak przycisku pozwalającego dziecku prosić o dodatkowy czas.
- Możliwość użycia prostego hasła lub PIN-u bez wymuszania złożonych zasad.

## Wygląd programu

### Licznik na komputerze dziecka

<p align="center">
  <img src="docs/images/child-timer.png" alt="Okno licznika Family Time Guard" width="760">
</p>

Okno dziecka pokazuje tylko pozostały czas i ostrzeżenia. Nie pozwala zmieniać limitu ani dodawać czasu.

### Panel rodzica

<p align="center">
  <img src="docs/images/admin-dashboard.png" alt="Panel rodzica Family Time Guard" width="100%">
</p>

Panel można otworzyć na komputerze dziecka, telefonie lub innym komputerze w tej samej sieci lokalnej. Grafika używa przykładowych danych. Wygląd ramki okna może się nieco różnić zależnie od systemu i motywu.

## Pliki instalacyjne

Gotowe pakiety znajdują się w katalogu [`installers/`](installers/):

- `FamilyTimeGuard_Setup_v1.3.1.exe` dla 64-bitowego Windows 10 i Windows 11
- `family-time-guard_1.3.1_all.deb` dla Debian, Ubuntu, Linux Mint, Zorin OS i zgodnych systemów
- `SHA256SUMS.txt` do sprawdzenia integralności plików

Do zwykłego korzystania z programu wystarczy właściwy instalator. Nie trzeba samodzielnie budować aplikacji ze źródeł.

## Szybki start

### Windows 10 lub Windows 11

1. Zaloguj się na konto administratora na komputerze dziecka.
2. Uruchom `installers/FamilyTimeGuard_Setup_v1.3.1.exe`.
3. Sprawdź dokładną nazwę konta Windows dziecka.
4. Ustaw login i hasło do panelu albo zachowaj wartości domyślne nowej instalacji.
5. Kliknij `Zainstaluj / Aktualizuj`.
6. Uruchom komputer ponownie i zaloguj konto dziecka.

Instalator rejestruje program w **Ustawienia > Aplikacje > Zainstalowane aplikacje**, dlatego można go aktualizować, naprawiać i usuwać jak zwykły program Windows.

### Linux oparty na Debianie

1. Skopiuj `installers/family-time-guard_1.3.1_all.deb` na komputer dziecka.
2. Otwórz plik w systemowym menedżerze oprogramowania.
3. Wybierz instalację i podaj hasło administratora Linux.
4. Uruchom komputer ponownie albo wyloguj i ponownie zaloguj konto dziecka.

Pakiet jest przeznaczony dla systemów używających pakietów Debian i `systemd`, między innymi Debian, Ubuntu, Linux Mint i Zorin OS.

## Otwieranie panelu

Na komputerze dziecka:

```text
https://127.0.0.1:8443/login
```

Z telefonu lub innego urządzenia w tej samej sieci domowej:

```text
https://ADRES-IP-KOMPUTERA-DZIECKA:8443/login
```

Domyślne dane nowej instalacji:

```text
Login: admin
Hasło: admin
```

Przeglądarka pokaże ostrzeżenie o lokalnym, samopodpisanym certyfikacie. Po pierwszym logowaniu warto zmienić domyślne hasło, szczególnie gdy inne osoby mają dostęp do sieci domowej.

Nie wystawiaj portu `8443` bezpośrednio do Internetu. Do dostępu spoza domu użyj prywatnego VPN albo tunelu z dodatkowym uwierzytelnianiem.

## Aktualizacja

### Windows

Uruchom nowszy instalator jako administrator i wybierz `Zainstaluj / Aktualizuj`. Nie odinstalowuj wcześniej wersji 1.0, 1.1, 1.2 ani 1.3.0. Pozostaw pola hasła puste, aby zachować obecne hasło panelu.

Aktualizacja zachowuje konfigurację, limit, dodatkowy czas i historię.
Wersja 1.3.1 naprawia również problem z uruchamianiem usługi Windows występujący w 1.3.0.

### Linux

Otwórz nowszy pakiet `.deb` w menedżerze oprogramowania i wybierz aktualizację albo instalację. Konfiguracja i historia w `/var/lib/family-time-guard` zostaną zachowane.

## Odinstalowanie

- **Windows:** Ustawienia > Aplikacje > Zainstalowane aplikacje > Family Time Guard > Odinstaluj
- **Linux:** usuń Family Time Guard w menedżerze oprogramowania

Zwykłe usunięcie pakietu Linux zachowuje dane lokalne. Pełne usunięcie typu `purge` je kasuje. Deinstalator Windows pyta, czy usunąć również konfigurację i historię.

## Dokumentacja

| Temat | Polski | English |
|---|---|---|
| Pełna instrukcja | [Instrukcja użytkownika](docs/USER_GUIDE_PL.md) | [User guide](docs/USER_GUIDE.md) |
| Rozwiązywanie problemów | [Diagnostyka](docs/TROUBLESHOOTING_PL.md) | [Troubleshooting](docs/TROUBLESHOOTING.md) |
| Budowanie ze źródeł | [Budowanie](docs/BUILDING_PL.md) | [Build guide](docs/BUILDING.md) |
| Architektura | English | [Architecture](docs/ARCHITECTURE.md) |
| Prywatność | [Prywatność](PRIVACY.md#polski) | [Privacy](PRIVACY.md) |
| Bezpieczeństwo | [Bezpieczeństwo](SECURITY.md#zasady-bezpieczeństwa) | [Security](SECURITY.md) |

## Prywatność i zapisywane dane

Family Time Guard zapisuje na komputerze dziecka limit, przyznane minuty, czas aktywnej i odblokowanej sesji, stan blokady, historię dzienną oraz zdarzenia administracyjne.

W wersji 1.3.1 program nie zapisuje odwiedzanych stron, klawiszy, zrzutów ekranu, treści dokumentów ani listy uruchomionych aplikacji.

Lokalizacje danych:

```text
Windows: C:\ProgramData\FamilyTimeGuard
Linux:   /var/lib/family-time-guard
```

## Testy i budowanie

Testy na Linux lub macOS:

```bash
./scripts/test.sh
```

Testy w Windows PowerShell:

```powershell
./scripts/test.ps1
```

Instrukcja budowania znajduje się w [`docs/BUILDING_PL.md`](docs/BUILDING_PL.md). GitHub Actions również uruchamia testy i sprawdza budowanie obu instalatorów.

## Ważne ograniczenia

- Panel działa tylko wtedy, gdy komputer dziecka jest włączony i połączony z siecią.
- Zdjęcie blokady Family Time Guard nie omija normalnego ekranu logowania Windows lub Linux.
- W Linux wykrywanie blokady zależy od prawidłowego raportowania sesji przez środowisko graficzne i `systemd-logind`.
- Instalator Windows nie jest podpisany komercyjnym certyfikatem, dlatego Microsoft Defender SmartScreen może pokazać ostrzeżenie przy pierwszym uruchomieniu.

## Licencja

Family Time Guard jest udostępniany na [licencji MIT](LICENSE). Informacje o składnikach zewnętrznych znajdują się w [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
