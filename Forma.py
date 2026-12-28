
import os
import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta, timezone
from collections import defaultdict

API_KEY = os.environ["SPORTSTATS_API_KEY"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

BASE_URL = "https://api.sportstatsapi.com/api/v1/hockey/matches"

TARGET_LEAGUES = ("nhl", "khl")


def api_request(date):
    params = urllib.parse.urlencode({
        "date": date,
        "limit": 100
    })

    request = urllib.request.Request(
        f"{BASE_URL}?{params}",
        headers={"Authorization": f"Bearer {API_KEY}"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("success"):
        raise RuntimeError(f"Ошибка API: {result}")

    return result.get("data", [])


def is_target_league(match):
    league = str(match.get("league_name", "")).lower()
    return any(name in league for name in TARGET_LEAGUES)


def is_finished(match):
    status = str(match.get("status_code", "")).lower()
    return status in (
        "final",
        "final_overtime",
        "final_penalties"
    )


def team_name(team):
    if not isinstance(team, dict):
        return "Неизвестная команда"
    return team.get("display_name") or team.get("name") or "Неизвестная команда"


def collect_matches():
    today = datetime.now(timezone.utc).date()
    all_matches = {}

    for offset in range(3):
        date = (today - timedelta(days=offset)).isoformat()
        print(f"Получаем матчи за {date}")
        matches = api_request(date)

        for match in matches:
            if is_target_league(match):
                all_matches[match.get("code", str(len(all_matches)))] = match

        print("\nСТАТУСЫ МАТЧЕЙ API:")

    for match in all_matches.values():
        print(
            match.get("league_name"),
            "|",
            match.get("status"),
            "|",
            match.get("status_code")
        )

    return list(all_matches.values())


def calculate_form(matches):
    teams = defaultdict(list)

    for match in matches:
        if not is_finished(match):
            continue

        home = match.get("home_team", {})
        away = match.get("away_team", {})

        if not isinstance(home, dict) or not isinstance(away, dict):
            continue

        home_score = home.get("score")
        away_score = away.get("score")

        if home_score is None or away_score is None:
            continue

        try:
            home_score = int(home_score)
            away_score = int(away_score)
        except (ValueError, TypeError):
            continue

        date = match.get("start_at", "")

        home_name = team_name(home)
        away_name = team_name(away)

        teams[home_name].append({
            "date": date,
            "opponent": away_name,
            "scored": home_score,
            "conceded": away_score
        })

        teams[away_name].append({
            "date": date,
            "opponent": home_name,
            "scored": away_score,
            "conceded": home_score
        })

    return teams


def build_report(teams):
    report = ["🏒 АНАЛИЗ ФОРМЫ NHL / KHL\n"]

    if not teams:
        return "Пока нет доступных завершённых матчей для расчёта формы."

    for name, games in sorted(teams.items()):
        games.sort(key=lambda x: x["date"], reverse=True)
        last_games = games[:5]

        scored = sum(g["scored"] for g in last_games)
        conceded = sum(g["conceded"] for g in last_games)

        count = len(last_games)

        report.append(
            f"\n{name}\n"
            f"Матчей: {count}\n"
            f"Забито: {scored}\n"
            f"Пропущено: {conceded}\n"
            f"Средняя результативность: {scored / count:.2f}\n"
            f"Среднее пропущенных: {conceded / count:.2f}\n"
        )

    return "\n".join(report)


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message[:4000]
    }).encode()

    request = urllib.request.Request(url, data=data)

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("ok"):
        raise RuntimeError(f"Ошибка Telegram: {result}")


def main():
    matches = collect_matches()
    teams = calculate_form(matches)
    report = build_report(teams)

    print(report)
    send_telegram(report)

    print(f"Отправлено. Матчей API: {len(matches)}. Команд: {len(teams)}")


if __name__ == "__main__":
    main()
