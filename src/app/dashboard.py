"""Escaped HTML rendering for the local parent dashboard."""
from __future__ import annotations

from html import escape


def minutes(seconds: float) -> str:
    total = max(0, int(seconds))
    if total >= 3600:
        return f"{total // 3600} godz. {(total % 3600) // 60:02d} min"
    return f"{total // 60} min"


def fmt_remainder(seconds: int) -> str:
    total = max(0, int(seconds))
    return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}"


def page(title: str, body: str, *, login: bool = False, version: str = "") -> str:
    logout = "" if login else (
        '<form method="post" action="/logout">'
        '<button class="plain" type="submit">Wyloguj</button></form>'
    )
    return f"""<!doctype html>
<html lang="pl"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Family Time Guard</title>
<link rel="stylesheet" href="/assets/style.css">
<script src="/assets/app.js" defer></script>
</head><body><div class="wrap">
<header class="topbar"><div class="brand"><span class="logo">◷</span>
<span>Family <strong>Time Guard</strong><small>Panel administratora</small></span></div>{logout}</header>
<main>{body}</main>
<footer>Dane pozostają na komputerze dziecka. Wersja {escape(version)}.</footer>
</div></body></html>"""


def login_page(message: str = "", *, version: str = "") -> str:
    alert = f'<p class="error" role="alert">{escape(message)}</p>' if message else ""
    body = f"""<section class="login card"><div class="eyebrow">PANEL ZARZĄDZANIA</div>
<h1>Zaloguj się</h1><p>Zmień limit, dodaj czas lub zablokuj komputer dziecka.</p>
{alert}
<form action="/login" method="post" class="formstack">
<label>Login<input type="text" name="username" maxlength="64" required autocomplete="username" autofocus></label>
<label>Hasło<input type="password" name="password" maxlength="256" required autocomplete="current-password"></label>
<button class="primary" type="submit">Otwórz panel</button></form>
<p class="hint">Nowa instalacja domyślnie używa loginu <strong>admin</strong> i hasła <strong>admin</strong>. Zmień je po pierwszym logowaniu.</p>
</section>"""
    return page("Logowanie", body, login=True, version=version)


def csrf_field(csrf: str) -> str:
    return '<input type="hidden" name="csrf" value="' + escape(csrf, quote=True) + '">' 


def dashboard(store, runtime: dict, csrf: str, fingerprint: str, admin_username: str, child_username: str, version: str) -> str:
    state = store.status()
    remaining = fmt_remainder(state["remaining_seconds"])
    usage = minutes(state["usage_seconds"])
    child_status = runtime.get("label", "Brak danych")
    blocked = state["locked_by_policy"]
    status_class = "danger" if blocked else "ok"
    lock_label = "ZABLOKOWANY" if blocked else "CZAS DOSTĘPNY"
    total_limit = max(1, (state["limit_minutes"] + state["bonus_minutes"]) * 60)
    percent = min(100, round(state["usage_seconds"] / total_limit * 100))
    hidden = csrf_field(csrf)

    history = store.history(14)
    max_bar = max([state["limit_minutes"], 60] + [row["usage_minutes"] for row in history])
    rows = []
    for row in history:
        usage_width = max(0, min(100, row["usage_minutes"] / max_bar * 100))
        rows.append(
            f'''<div class="histrow"><span class="histdate">{escape(row["day"][5:])}</span>
<div class="bartrack"><span class="bar-usage" style="width:{usage_width:.1f}%"></span></div>
<span class="histvalue">{row["usage_minutes"]} min</span></div>'''
        )

    audit = "".join(
        "<tr><td>"
        + escape(event["time"].replace("T", " ")[:19])
        + "</td><td>"
        + escape(event["event"].replace("_", " "))
        + "</td><td>"
        + escape(event["detail"])
        + "</td></tr>"
        for event in store.events(15)
    ) or '<tr><td colspan="3">Brak zdarzeń</td></tr>'

    body = f"""<div class="intro"><div><div class="eyebrow">KOMPUTER DZIECKA</div><h1>Kontrola czasu</h1>
<p class="muted">Sesja: <strong id="session-label">{escape(child_status)}</strong>. Aktualizacja: <span id="last-check">teraz</span>.</p></div>
<span class="state {status_class}" id="policy-label">{lock_label}</span></div>
<div class="metrics">
<div class="card metric"><div class="eyebrow">POZOSTAŁO DZISIAJ</div><div class="big-number" id="remaining">{remaining}</div>
<div class="progress"><span style="width:{percent}%"></span></div><small>Limit {state["limit_minutes"]} min + dodatkowo {state["bonus_minutes"]} min</small></div>
<div class="card metric"><div class="eyebrow">CZAS UŻYWANIA</div><div class="number" id="usage">{usage}</div>
<small>Liczone wyłącznie przy aktywnej, odblokowanej sesji</small></div>
<div class="card metric"><div class="eyebrow">STAN SESJI</div><div class="session-state">{escape(child_status)}</div>
<small>Zablokowanie ekranu natychmiast zatrzymuje licznik</small></div>
</div>
<div class="twocol">
<section class="card"><h2>Dodatkowy czas</h2><p class="muted">Tylko administrator może zmienić czas. Na komputerze dziecka nie ma przycisku prośby.</p>
<div class="buttons">
<form method="post" action="/action">{hidden}<input type="hidden" name="action" value="add"><input type="hidden" name="minutes" value="15"><button class="primary" type="submit">+15 min</button></form>
<form method="post" action="/action">{hidden}<input type="hidden" name="action" value="add"><input type="hidden" name="minutes" value="30"><button class="secondary" type="submit">+30 min</button></form>
<form method="post" action="/action">{hidden}<input type="hidden" name="action" value="add"><input type="hidden" name="minutes" value="60"><button class="secondary" type="submit">+60 min</button></form>
</div>
<form method="post" action="/action" class="inlineform">{hidden}<input type="hidden" name="action" value="add">
<label>Inna liczba minut<input type="number" name="minutes" min="1" max="720" value="10" required></label><button class="secondary" type="submit">Dodaj</button></form>
<div class="buttons blockactions">
<form method="post" action="/action">{hidden}<input type="hidden" name="action" value="lock"><button class="dangerbutton" type="submit" {'disabled' if state['manual_lock'] else ''}>Zablokuj teraz</button></form>
<form method="post" action="/action">{hidden}<input type="hidden" name="action" value="unlock"><button class="secondary" type="submit" {'disabled' if not state['manual_lock'] else ''}>Zdejmij blokadę</button></form>
</div>
<p class="hint">Po wyczerpaniu limitu samo zdjęcie ręcznej blokady nie wystarczy. Trzeba dodać czas.</p>
<form method="post" action="/action" data-confirm="Komputer zostanie wyłączony za około minutę. Kontynuować?">{hidden}<input type="hidden" name="action" value="shutdown"><button class="textdanger" type="submit">Wyłącz komputer zdalnie</button></form>
</section>
<section class="card"><h2>Limit dzienny</h2><p class="muted">Limit odnawia się o północy według zegara komputera dziecka.</p>
<form method="post" action="/action" class="formstack">{hidden}<input type="hidden" name="action" value="limit">
<label>Minut dziennie<input type="number" name="minutes" min="1" max="1440" value="{state['limit_minutes']}" required></label>
<button class="secondary" type="submit">Zapisz limit</button></form>
<div class="divider"></div><h3>Konto systemowe dziecka</h3>
<form method="post" action="/action" class="formstack">{hidden}<input type="hidden" name="action" value="child_account">
<label>Nazwa konta Windows lub Linux<input type="text" name="child_username" maxlength="128" value="{escape(child_username, quote=True)}" required></label>
<label>Hasło administratora panelu<input type="password" name="current_password" maxlength="256" required autocomplete="current-password"></label>
<button class="secondary" type="submit">Zapisz konto dziecka</button></form>
<p class="hint">Na Linuxie po zmianie konta wyloguj i zaloguj dziecko, aby pojawiło się okno licznika.</p>
<div class="divider"></div><h3>Dane logowania</h3>
<form method="post" action="/action" class="formstack">{hidden}<input type="hidden" name="action" value="credentials">
<label>Obecne hasło<input type="password" name="current_password" maxlength="256" required autocomplete="current-password"></label>
<label>Nowy login<input type="text" name="username" maxlength="64" value="{escape(admin_username, quote=True)}" required autocomplete="username"></label>
<label>Nowe hasło, opcjonalne<input type="password" name="password" maxlength="256" autocomplete="new-password"></label>
<label>Powtórz nowe hasło<input type="password" name="confirm_password" maxlength="256" autocomplete="new-password"></label>
<button class="secondary" type="submit">Zapisz dane i wyloguj urządzenia</button></form>
<p class="hint">Program nie wymusza złożonego hasła. Przy dostępie spoza domu użyj bezpieczniejszego hasła i prywatnego tunelu VPN.</p>
</section></div>
<section class="card"><div class="sectionhead"><div><h2>Historia ostatnich 14 dni</h2><p class="muted">Słupki pokazują czas aktywnej, odblokowanej sesji dziecka.</p></div><a href="/export.csv" class="plain" download>Pobierz CSV</a></div>
<div class="chart">{''.join(rows)}</div></section>
<div class="twocol lower"><section class="card"><h2>Ostatnie zdarzenia</h2><div class="tablewrap"><table><thead><tr><th>Czas</th><th>Zdarzenie</th><th>Szczegóły</th></tr></thead><tbody>{audit}</tbody></table></div></section>
<section class="card"><h2>Połączenie</h2><p class="muted">Panel jest dostępny przez HTTPS pod adresem IP komputera dziecka i skonfigurowanym portem. Certyfikat jest lokalny i samopodpisany.</p>
<p class="fingerprint">Odcisk SHA-256 certyfikatu:<code>{escape(fingerprint)}</code></p>
<p class="hint">Nie przekierowuj portu bezpośrednio na routerze. Do dostępu spoza domu użyj prywatnego VPN, np. Tailscale.</p></section></div>"""
    return page("Panel", body, version=version)


def result(message: str, success: bool = True, *, version: str = "") -> str:
    return page(
        "Komunikat",
        f'''<section class="card login"><h1>{"Gotowe" if success else "Nie udało się"}</h1>
<p>{escape(message)}</p><p><a href="/" class="primary linkbutton">Wróć do panelu</a></p></section>''',
        version=version,
    )
