# Contributing

Small, focused pull requests are preferred.

## Before opening a pull request

1. Describe the practical problem being solved.
2. Keep Windows and Linux behavior aligned where possible.
3. Do not add telemetry, advertising, or mandatory cloud services.
4. Do not add child-side controls that can change the allowance.
5. Add or update tests for rule, storage, authentication, and dashboard changes.
6. Run `./scripts/test.sh` or `./scripts/test.ps1`.
7. Do not commit generated runtime data, certificates, logs, or personal configuration.
8. Update the appropriate English and Polish documentation.

## Style

- Python: standard library first, clear type hints where useful, no unnecessary dependency.
- Go: format with `gofmt`.
- Shell: use safe error handling and quote paths.
- Documentation: use concrete steps and state platform limitations clearly.

## Security changes

Do not discuss an unpatched vulnerability in a public pull request or issue. Follow [SECURITY.md](SECURITY.md).

---

# Współpraca

Preferowane są niewielkie, konkretne zmiany. Przed wysłaniem pull requestu uruchom testy, nie dodawaj danych lokalnych ani sekretów i zaktualizuj dokumentację polską oraz angielską. Projekt powinien pozostać lokalny, bez obowiązkowej chmury, telemetrii i reklam.
