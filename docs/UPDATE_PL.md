# Aktualizacja Family Time Guard

## Windows 1.0, 1.1 lub 1.2 do 1.3

Nie odinstalowuj starej wersji przed uruchomieniem aktualizacji.

1. Opcjonalnie skopiuj katalog `C:\ProgramData\FamilyTimeGuard` jako kopię zapasową.
2. Uruchom `installers/FamilyTimeGuard_Setup_v1.3.exe` jako administrator.
3. Sprawdź wykrytą nazwę konta dziecka i login panelu.
4. Pozostaw pola hasła puste, aby zachować obecne hasło.
5. Kliknij `Zainstaluj / Aktualizuj`.
6. Po zakończeniu uruchom komputer ponownie.
7. Zaloguj konto dziecka i sprawdź licznik.
8. Otwórz `https://127.0.0.1:8443/login` i sprawdź panel.

Aktualizacja zachowuje limit, dodatkowy czas, historię i konfigurację. Wersja 1.3 zastępuje starsze zadanie autostartu usługą Windows.

## Ponowna instalacja wersji 1.3

Uruchom ten sam instalator i użyj `Zainstaluj / Aktualizuj`. Jest to także podstawowa opcja naprawcza, gdy brakuje plików programu lub certyfikatu.

## Linux

Otwórz nowszy plik `.deb` w menedżerze oprogramowania i wybierz instalację lub aktualizację. Dane w `/var/lib/family-time-guard` pozostaną zachowane.

Możesz też zainstalować pakiet poleceniem administracyjnym:

```bash
sudo apt install ./family-time-guard_1.3.0_all.deb
```

## Powrót do starszej wersji

Nie jest zalecany. Starsza wersja może nie rozumieć konfiguracji lub mechanizmu usługi używanego przez wersję 1.3. Przed eksperymentami wykonaj kopię katalogu danych.
