

import os
import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

API_KEY = os.environ["SPORTSTATS_API_KEY"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

BASE_URL = "https://api.sportstatsapi.com/api/v1/hockey/matches"

LEAGUES = {
    "NHL": "l49f",
    "KHL": "l49c"
}


def get_matches(league_name, league_id, today):
    params = urllib.parse.urlencode({
        "date": today,
        "league_id": league_id,
        "limit": 100
    })

    request = urllib.request.Request(
        f"{BASE_URL}?{params}",
        headers={"Authorization": f"Bearer {API_KEY}"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("success"):
        raise RuntimeError(f"Ошибка API для {league_name}: {result}")

    return result.get("data", [])


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message
    }).encode()

    request = urllib.request.Request(url, data=data)

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("ok"):
        raise RuntimeError(f"Ошибка Telegram: {result}")


def main():
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    message = [f"🏒 МАТЧИ NHL / KHL\nДата UTC: {today}\n"]

    total = 0

    for league_name, league_id in LEAGUES.items():
        matches = get_matches(league_name, league_id, today)

        message.append(f"\n===== {league_name} =====")

        if not matches:
            message.append("Матчей на эту дату нет.")
            continue

        for match in matches:
            home = match.get("home_team", {}).get("display_name", "Хозяева")
            away = match.get("away_team", {}).get("display_name", "Гости")
            status = match.get("status", "Статус неизвестен")
            start = match.get("start_at", "Время неизвестно")

            message.append(
                f"\n{home} — {away}\n"
                f"Начало: {start}\n"
                f"Статус: {status}"
            )
            total += 1

    message.append(f"\n\nВсего матчей: {total}")

    send_telegram("\n".join(message))
    print(f"Отправлено. Найдено матчей: {total}")


if __name__ == "__main__":
    main()
