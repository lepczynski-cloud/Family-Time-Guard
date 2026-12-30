# Security Policy

## Supported version

Security fixes are currently intended for the newest 1.3.x release.

## Reporting a vulnerability

Use GitHub's private security-advisory feature when it is available for the repository. Do not open a public issue containing:

- passwords or password hashes,
- private keys or certificates,
- unsanitized configuration files,
- private network addresses,
- child names, usernames, or other personal data,
- complete logs that may identify a household or device.

For non-sensitive bugs, use the normal issue template after removing private information.

## Intended security model

Family Time Guard is designed for a standard child account managed by an adult with operating-system administrator access.

It is not designed to resist a user who has administrator or root permissions. Such a user can stop services, replace files, alter the system clock, remove the application, or modify its local database.

The dashboard is intended for:

- loopback access on the child's computer,
- access from trusted devices on the same home network,
- access through a separate private VPN or authenticated tunnel configured by the administrator.

Do not expose port 8443 directly to the public Internet.

## Default credentials

A new installation may use `admin` / `admin`. The application does not force a complex password because simple family use and local access are supported use cases. Change the default credentials after installation and use a separate access layer for any remote connection.

## Certificate warning

The installer creates a self-signed certificate. It encrypts the connection but is not trusted by a public certificate authority. Confirm that the address belongs to the child's computer before accepting the browser warning.

## Dependency model

The Python application uses the standard library only. The Windows installer downloads an official embedded Python runtime and verifies its SHA-256 checksum. Linux uses the system Python package provided by the distribution.

---

# Zasady bezpieczeństwa

## Obsługiwana wersja

Poprawki bezpieczeństwa są obecnie przeznaczone dla najnowszej wersji 1.3.x.

## Zgłaszanie podatności

Użyj prywatnego zgłoszenia bezpieczeństwa GitHub, gdy funkcja jest dostępna w repozytorium. Nie publikuj haseł, certyfikatów, prywatnych kluczy, pełnych konfiguracji, danych dziecka ani nieoczyszczonych logów.

## Model bezpieczeństwa

Program zakłada, że dziecko używa zwykłego konta bez uprawnień administratora, a rodzic ma konto administratora systemu.

Program nie zabezpiecza przed użytkownikiem posiadającym uprawnienia administratora lub root. Taki użytkownik może zatrzymać usługę, usunąć program, zmienić zegar systemowy albo zmodyfikować lokalną bazę.

Panel jest przeznaczony do używania lokalnie, w zaufanej sieci domowej albo przez dodatkowy prywatny VPN lub tunel z uwierzytelnianiem. Nie wystawiaj portu 8443 bezpośrednio do Internetu.
