
import os
import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

API_KEY = os.environ["SPORTSTATS_API_KEY"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

BASE_URL = "https://api.sportstatsapi.com/api/v1/hockey/matches"


def get_matches(today):
    params = urllib.parse.urlencode({
        "date": today,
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
    name = str(match.get("league_name", "")).lower()
    return (
        "nhl" in name
        or "national hockey league" in name
        or "khl" in name
        or "kontinental hockey league" in name
    )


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
    matches = get_matches(today)

    print("ПРИМЕР ОТВЕТА API:")
    if matches:
        print(json.dumps(matches[0], ensure_ascii=False, indent=2))
    else:
        print("API не вернул матчей.")

    selected = [m for m in matches if is_target_league(m)]

    message = [f"🏒 NHL / KHL — матчи на {today} (UTC)\n"]

    for match in selected:
        league = match.get("league_name", "Хоккей")
        home = match.get("home_team", {}).get("display_name", "Хозяева")
        away = match.get("away_team", {}).get("display_name", "Гости")
        status = match.get("status", "Неизвестно")
        start = match.get("start_at", "Время неизвестно")

        message.append(
            f"\n{league}\n{home} — {away}\n"
            f"Начало: {start}\nСтатус: {status}\n"
        )

    if not selected:
        message.append("Матчей NHL/KHL на эту дату не найдено.")

    message.append(f"\nВсего матчей: {len(selected)}")

    send_telegram("\n".join(message))
    print(f"Отправлено. Найдено матчей: {len(selected)}")


if __name__ == "__main__":
    main()
