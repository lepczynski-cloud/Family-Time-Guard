# Privacy

## English

Family Time Guard is local-first. The application does not require a cloud account and does not send telemetry to the project author.

Version 1.3.1 stores locally:

- the configured child account name,
- the administrator username,
- a salted password hash,
- the daily time limit,
- extra minutes for a day,
- active and unlocked session duration,
- manual-lock state,
- daily history,
- recent administrative events,
- a local TLS certificate and private key,
- operational logs.

It does not intentionally collect:

- visited websites,
- browser history,
- keystrokes,
- screenshots or camera images,
- document contents,
- messages,
- application usage lists in version 1.3.1,
- advertising identifiers,
- location data.

Windows data is stored in:

```text
C:\ProgramData\FamilyTimeGuard
```

Linux data is stored in:

```text
/var/lib/family-time-guard
```

The parent is responsible for protecting backups and exported CSV files. The HTTPS dashboard sends local data to the browser used by the parent. When a separate VPN or tunnel is configured, its provider may process connection metadata according to its own policy.

## Polski

Family Time Guard działa lokalnie. Program nie wymaga konta w chmurze i nie wysyła telemetrii do autora projektu.

Wersja 1.3.1 zapisuje lokalnie:

- nazwę konta dziecka,
- login administratora,
- hasz hasła z losową solą,
- dzienny limit,
- dodatkowe minuty,
- czas aktywnej i odblokowanej sesji,
- stan ręcznej blokady,
- historię dzienną,
- ostatnie zdarzenia administracyjne,
- lokalny certyfikat TLS i prywatny klucz,
- logi techniczne.

Program nie zapisuje celowo:

- odwiedzanych stron,
- historii przeglądarki,
- klawiszy,
- zrzutów ekranu ani obrazu z kamery,
- treści dokumentów,
- wiadomości,
- listy używanych aplikacji w wersji 1.3.1,
- identyfikatorów reklamowych,
- lokalizacji.

Rodzic odpowiada za zabezpieczenie kopii zapasowych i plików CSV. Gdy używany jest dodatkowy VPN lub tunel, jego dostawca może przetwarzać metadane połączenia zgodnie z własnymi zasadami.
