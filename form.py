
import os
import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta, timezone

API = "https://api.sportstatsapi.com/api/v1/hockey/matches"

API_KEY = os.environ["SPORTSTATS_API_KEY"]
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]


def get_data(params):
    url = API + "?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {API_KEY}"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode())

    if not result.get("success"):
        raise RuntimeError(f"Ошибка API: {result}")

    return result.get("data", [])


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message
    }).encode()

    request = urllib.request.Request(url, data=data)

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode())

    if not result.get("ok"):
        raise RuntimeError(result)


def main():
    today = datetime.now(timezone.utc).date()
    date_from = (today - timedelta(days=30)).isoformat()
    date_to = today.isoformat()

    upcoming = get_data({
        "date": today.isoformat(),
        "limit": 100,
        print("Дата UTC:", today)
print("Матчей получено от API:", len(upcoming))
print("Названия лиг:", [
    m.get("league_name") for m in upcoming
])
    })

    upcoming = [
        m for m in upcoming
        if "nhl" in m.get("league_name", "").lower()
        or "khl" in m.get("league_name", "").lower()
    ]

    teams = {}

    for match in upcoming:
        for side in ("home_team", "away_team"):
            team = match.get(side, {})
            team_id = team.get("id")

            if team_id is not None:
                teams[team_id] = team.get("display_name", "Команда")

    if not teams:
        send_telegram("Сегодня матчей NHL/KHL не найдено.")
        return

    history = []

    for offset in range(0, 500, 100):
        batch = get_data({
            "date_from": date_from,
            "date_to": date_to,
            "limit": 100,
            "offset": offset,
            "order": "desc"
        })

        history.extend(batch)

        if len(batch) < 100:
            break

    results = {team_id: [] for team_id in teams}

    for match in history:
        league = match.get("league_name", "").lower()

        if "nhl" not in league and "khl" not in league:
            continue

        if match.get("status_code") != "finished":
            continue

        home = match.get("home_team", {})
        away = match.get("away_team", {})

        hs = home.get("score")
        aws = away.get("score")

        if hs is None or aws is None:
            continue

        for team_id, scored, conceded in (
            (home.get("id"), hs, aws),
            (away.get("id"), aws, hs)
        ):
            if team_id in results:
                results[team_id].append({
                    "scored": scored,
                    "conceded": conceded,
                    "win": scored > conceded
                })

    lines = ["🏒 ФОРМА КОМАНД NHL / KHL\n"]

    for match in upcoming:
        home = match.get("home_team", {})
        away = match.get("away_team", {})

        lines.append(
            f"\n{match.get('league_name', '')}\n"
            f"{home.get('display_name')} — "
            f"{away.get('display_name')}"
        )

        for team in (home, away):
            team_id = team.get("id")
            name = team.get("display_name", "Команда")
            games = results.get(team_id, [])[:5]

            if not games:
                lines.append(f"{name}: недостаточно данных")
                continue

            wins = sum(g["win"] for g in games)
            goals_for = sum(g["scored"] for g in games)
            goals_against = sum(g["conceded"] for g in games)

            lines.append(
                f"\n{name}\n"
                f"Последние игры: {len(games)}\n"
                f"Победы: {wins}, поражения: {len(games)-wins}\n"
                f"Забито: {goals_for}, пропущено: {goals_against}"
            )

    report = "\n".join(lines)

    for i in range(0, len(report), 3900):
        send_telegram(report[i:i + 3900])

    print("Анализ формы отправлен.")


if __name__ == "__main__":
    main()
