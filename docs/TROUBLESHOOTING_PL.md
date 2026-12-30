# Diagnostyka Family Time Guard

## Panel nie otwiera się na komputerze dziecka

1. Wpisz dokładnie:

```text
https://127.0.0.1:8443/login
```

2. Upewnij się, że używasz `https`, a nie `http`.
3. Zaakceptuj ostrzeżenie o lokalnym certyfikacie.
4. Uruchom instalator jako administrator i kliknij `Sprawdź działanie`.
5. Gdy problem pozostaje, użyj `Zainstaluj / Aktualizuj`, aby naprawić pliki, usługę i certyfikat.

## Po aktualizacji 1.3.0 usługa Windows pozostaje zatrzymana

Wersja 1.3.0 zawierała błąd startu hosta usługi Windows. Typowe objawy to stan usługi `STOPPED`, odmowa połączenia na porcie 8443 i brak pliku `service.log`.

Uruchom `FamilyTimeGuard_Setup_v1.3.1.exe` jako administrator i kliknij `Zainstaluj / Aktualizuj`. Nie odinstalowuj wcześniej programu. Naprawa zachowuje konfigurację, limity i historię, zastępuje host usługi, sprawdza jego callback Windows przed rejestracją i ponownie uruchamia usługę.

## Panel działa lokalnie, ale nie działa z telefonu

1. Sprawdź adres IPv4 komputera dziecka.
2. Użyj adresu w formacie:

```text
https://ADRES-IP:8443/login
```

3. Telefon i komputer muszą być w tej samej sieci.
4. Sieć Windows powinna mieć profil `Prywatny`.
5. Sieć gościnna routera może izolować urządzenia. Wyłącz izolację klientów albo użyj zwykłej sieci domowej.
6. Sprawdź, czy zapora lub program ochronny nie blokuje portu 8443.

## Adres IP często się zmienia

Ustaw rezerwację DHCP w routerze dla komputera dziecka. Nie ustawiaj ręcznie losowego adresu IP bez sprawdzenia zakresu DHCP.

## Błąd `Forbidden origin`

Zaktualizuj program do wersji 1.3.1. Wersje sprzed poprawki mogły odrzucać prawidłowe logowanie. Otwórz panel bezpośrednio pod właściwym adresem i nie loguj się z zapisanej lokalnej kopii strony.

## Licznik nie pojawia się po zalogowaniu Windows

1. Uruchom komputer ponownie.
2. Sprawdź, czy konfiguracja zawiera dokładną nazwę konta dziecka.
3. Uruchom instalator jako administrator i kliknij `Sprawdź działanie`.
4. Sprawdź logi:

```text
C:\ProgramData\FamilyTimeGuard\service.log
C:\ProgramData\FamilyTimeGuard\agent.log
```

Brak dodatkowego pliku błędu nie oznacza awarii. Taki plik może być tworzony tylko po wystąpieniu konkretnego błędu.

## Program czasem się zawiesza

Wersja 1.3.1 używa usługi Windows skonfigurowanej do automatycznego restartu. Zaktualizuj starszą instalację do 1.3.1 i uruchom komputer ponownie.

Gdy problem nadal występuje:

1. Uruchom instalator i wybierz diagnostykę.
2. Sprawdź ostatnie wpisy w `service.log` i `agent.log`.
3. Usuń z logów nazwę użytkownika, adres IP i inne prywatne dane przed dodaniem ich do zgłoszenia.

## Czas jest naliczany przy zablokowanym ekranie

To nie jest oczekiwane. Sprawdź, czy ekran został rzeczywiście zablokowany, a nie tylko wygaszony. Po blokadzie system powinien przejść do ekranu logowania.

Na Linux sprawdź:

```bash
loginctl list-sessions
loginctl show-session IDENTYFIKATOR_SESJI -p Name -p Active -p State -p LockedHint
```

Jeżeli `LockedHint` nie jest raportowany, program celowo wstrzymuje naliczanie zamiast zgadywać.

## Czas nie jest naliczany na Linux

1. Sprawdź dokładną nazwę konta dziecka w panelu.
2. Sprawdź, czy sesja jest widoczna w `loginctl list-sessions`.
3. Upewnij się, że system używa `systemd-logind`.
4. Sprawdź usługę:

```bash
systemctl status family-time-guard.service
journalctl -u family-time-guard.service --no-pager -n 100
```

Niektóre lekkie lub nietypowe środowiska graficzne nie raportują stanu blokady poprawnie.

## Nie pamiętam hasła panelu

Na Windows uruchom instalator jako administrator i użyj funkcji zapisania nowego loginu i hasła.

Na Linux wersja 1.3 nie ma osobnego graficznego narzędzia resetu. W takim przypadku wykonaj kopię danych i ponownie skonfiguruj instalację jako administrator systemu. Nie publikuj pliku `config.json`, ponieważ zawiera hasz hasła i ustawienia lokalne.

## Po zdjęciu blokady komputer nadal się blokuje

Jeżeli wykorzystano cały dzienny limit, dodaj dodatkowy czas albo zwiększ limit. Zdjęcie blokady ręcznej nie zmienia wykorzystanego czasu.

## Certyfikat jest niezaufany

To oczekiwane. Program używa lokalnego, samopodpisanego certyfikatu HTTPS. Nie ignoruj jednak ostrzeżenia, jeżeli adres nie należy do komputera dziecka albo certyfikat nagle zmienił się bez ponownej instalacji.

## SmartScreen blokuje instalator Windows

Instalator nie jest podpisany komercyjnym certyfikatem. Sprawdź sumę SHA-256 z `installers/SHA256SUMS.txt`, a następnie użyj opcji Windows pozwalającej uruchomić sprawdzony plik.

## Jak zebrać bezpieczne informacje do zgłoszenia

Podaj:

- wersję programu,
- wersję systemu,
- nazwę dystrybucji Linux i środowiska graficznego,
- kroki prowadzące do problemu,
- oczekiwany i rzeczywisty wynik,
- oczyszczone fragmenty logów.

Usuń hasła, nazwy użytkowników, prywatne adresy, certyfikaty i dane dziecka.
