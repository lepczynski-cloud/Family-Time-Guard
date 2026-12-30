# Instrukcja użytkownika Family Time Guard 1.3

[English version](USER_GUIDE.md)

## 1. Jak działa program

Family Time Guard składa się z dwóch części:

1. Usługi działającej w tle, która nalicza czas i blokuje sesję po wyczerpaniu limitu.
2. Małego okna na pulpicie dziecka, które pokazuje pozostały czas i ostrzeżenia.

Okno licznika nie przechowuje limitu i nie daje dziecku możliwości jego zmiany. Zamknięcie okna nie wyłącza ochrony. Na Windows usługa uruchamia licznik ponownie, gdy proces zostanie zakończony.

Czas jest naliczany tylko wtedy, gdy wskazane konto dziecka ma aktywną i odblokowaną sesję. Licznik zatrzymuje się po zablokowaniu ekranu, wylogowaniu, przełączeniu na inne konto, uśpieniu, hibernacji i wyłączeniu komputera.

## 2. Instalacja na Windows 10 lub Windows 11

### Wymagania

- 64-bitowy Windows 10 albo Windows 11
- konto administratora do instalacji
- połączenie z Internetem podczas pierwszej instalacji
- osobne, zwykłe konto Windows używane przez dziecko

Konto dziecka nie powinno mieć uprawnień administratora. Administrator Windows może zatrzymać usługę, usunąć program albo zmienić jego pliki.

### Nowa instalacja

1. Pobierz `installers/FamilyTimeGuard_Setup_v1.3.1.exe`.
2. Kliknij plik prawym przyciskiem i wybierz uruchomienie jako administrator.
3. W polu konta dziecka wpisz dokładną nazwę konta Windows.
4. Ustaw login administratora panelu.
5. Ustaw hasło. Może to być proste hasło albo PIN. Program nie wymusza znaków specjalnych ani określonej długości poza wymaganiem co najmniej jednego znaku.
6. Kliknij `Zainstaluj / Aktualizuj`.
7. Poczekaj na potwierdzenie zakończenia instalacji.
8. Uruchom komputer ponownie.
9. Zaloguj konto dziecka i sprawdź, czy pojawiło się okno z pozostałym czasem.

Przy pierwszej instalacji instalator pobiera prywatne środowisko Python z oficjalnego serwera Python. Pobrany plik jest weryfikowany sumą SHA-256. Python nie jest dodawany globalnie do systemu.

### Gdzie instalowany jest program

Pliki programu:

```text
C:\Program Files\FamilyTimeGuard
```

Konfiguracja, historia, certyfikat i logi:

```text
C:\ProgramData\FamilyTimeGuard
```

## 3. Aktualizacja Windows 1.0, 1.1 lub 1.2 do 1.3

Nie odinstalowuj starej wersji przed aktualizacją.

1. Uruchom `FamilyTimeGuard_Setup_v1.3.1.exe` jako administrator.
2. Instalator powinien rozpoznać wcześniejszą konfigurację.
3. Sprawdź konto dziecka i login administratora.
4. Pozostaw pola nowego hasła puste, aby zachować obecne hasło.
5. Kliknij `Zainstaluj / Aktualizuj`.
6. Po zakończeniu uruchom komputer ponownie.

Zachowane zostają:

- dzienny limit,
- dodatkowy czas na bieżący dzień,
- historia,
- konto dziecka,
- login i hasło, jeżeli pola hasła pozostaną puste.

Wersja 1.3 usuwa starszy mechanizm autostartu i rejestruje usługę Windows. Dzięki temu agent uruchamia się wraz z systemem i jest ponownie uruchamiany po awarii.

## 4. Instalacja na Linux

### Obsługiwane systemy

Pakiet `.deb` jest przeznaczony dla dystrybucji korzystających z pakietów Debian i `systemd`, w szczególności:

- Debian,
- Ubuntu,
- Linux Mint,
- Zorin OS.

Pakiet nie jest przeznaczony dla Fedora, openSUSE, Arch ani innych systemów bez obsługi `.deb`.

### Instalacja graficzna

1. Skopiuj `installers/family-time-guard_1.3.1_all.deb` na komputer dziecka.
2. Kliknij plik dwukrotnie.
3. Otwórz go w menedżerze oprogramowania.
4. Kliknij Instaluj.
5. Podaj hasło administratora Linux.
6. Uruchom komputer ponownie albo wyloguj i ponownie zaloguj dziecko.

Pakiet wybiera pierwsze zwykłe konto systemowe. Po instalacji sprawdź w panelu, czy wybrane konto jest prawidłowe.

### Dane Linux

```text
/var/lib/family-time-guard
```

Usługa:

```text
family-time-guard.service
```

## 5. Otwieranie panelu administratora

Na komputerze dziecka:

```text
https://127.0.0.1:8443/login
```

Z telefonu lub innego komputera w tej samej sieci:

```text
https://ADRES-IP-KOMPUTERA-DZIECKA:8443/login
```

Domyślne dane nowej instalacji:

```text
Login: admin
Hasło: admin
```

Przeglądarka wyświetli ostrzeżenie o samopodpisanym certyfikacie. Jest to oczekiwane. Certyfikat jest tworzony lokalnie podczas instalacji.

## 6. Funkcje panelu

### Dodawanie czasu

Możesz dodać 15, 30, 60 albo własną liczbę minut. Dodatkowy czas obowiązuje tylko w bieżącym dniu i jest dodawany do dziennego limitu.

### Zmiana limitu

Limit odnawia się o północy zgodnie z zegarem komputera dziecka. Dozwolony zakres to od 1 do 1440 minut dziennie.

### Blokada ręczna

Przycisk `Zablokuj teraz` aktywuje blokadę niezależnie od pozostałego czasu. `Zdejmij blokadę` usuwa tylko blokadę ręczną.

Gdy dzienny limit został już wykorzystany, samo zdjęcie blokady ręcznej nie wystarczy. Trzeba dodać czas albo zwiększyć limit.

### Zdalne wyłączenie

Panel pozwala zlecić wyłączenie komputera. Na Linux wyłączenie następuje po około minucie. Na Windows działanie zależy od stanu systemu i aktualnych uprawnień usługi.

### Historia

Panel pokazuje historię ostatnich 14 dni. Można także pobrać pełną historię jako plik CSV.

### Zmiana konta dziecka

Wprowadź dokładną nazwę konta systemowego i potwierdź zmianę aktualnym hasłem administratora panelu. Nowe konto będzie używane przez usługę bez konieczności ręcznej edycji plików.

### Zmiana loginu i hasła

Wprowadź obecne hasło, nowy login oraz opcjonalne nowe hasło. Pozostawienie pola nowego hasła pustego zmienia tylko login.

Zmiana danych logowania usuwa aktywne sesje panelu i wymaga ponownego zalogowania.

## 7. Zachowanie licznika

- Odblokowana, aktywna sesja dziecka: czas jest naliczany.
- Ekran zablokowany: czas nie jest naliczany.
- Dziecko wylogowane: czas nie jest naliczany.
- Zalogowane jest inne konto: czas dziecka nie jest naliczany.
- Komputer uśpiony lub wyłączony: czas nie jest naliczany.
- Komputer pozostawiony odblokowany bez ruchu myszy: czas jest naliczany.

Program nie mierzy aktywności klawiatury i myszy. Priorytetem jest czas aktywnej, odblokowanej sesji.

## 8. Stały adres panelu w domu

Adres IP komputera może zmienić się po restarcie routera lub komputera. W routerze ustaw rezerwację DHCP dla komputera dziecka. Po jej ustawieniu panel będzie dostępny pod stałym lokalnym adresem, na przykład:

```text
https://192.168.1.50:8443/login
```

Wybierz adres pasujący do własnej sieci. Nie kopiuj przykładowego adresu bez sprawdzenia konfiguracji routera.

## 9. Dostęp spoza domu

Program nie wystawia panelu automatycznie do Internetu. Najbezpieczniej użyć prywatnego VPN albo tunelu z dodatkowym uwierzytelnianiem.

Nie przekierowuj bezpośrednio portu 8443 na routerze, szczególnie gdy używasz prostego hasła. Komputer dziecka musi być włączony i połączony z Internetem, aby panel był dostępny zdalnie.

## 10. Kopia zapasowa

Przed większą aktualizacją możesz skopiować katalog danych.

Windows:

```text
C:\ProgramData\FamilyTimeGuard
```

Linux:

```text
/var/lib/family-time-guard
```

Katalog zawiera hasz hasła, a nie jego czytelną treść. Mimo to przechowuj kopię bezpiecznie, ponieważ zawiera historię i prywatny klucz certyfikatu.

## 11. Odinstalowanie

### Windows

```text
Ustawienia > Aplikacje > Zainstalowane aplikacje > Family Time Guard > Odinstaluj
```

Możesz też uruchomić instalator i użyć przycisku `Odinstaluj`.

### Linux

Usuń pakiet w menedżerze oprogramowania. Zwykłe usunięcie zachowuje dane. Pełne usunięcie typu `purge` usuwa także konfigurację i historię.

## 12. Diagnostyka

Zobacz [TROUBLESHOOTING_PL.md](TROUBLESHOOTING_PL.md).
