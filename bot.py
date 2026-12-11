import os
import json
import time
import random
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

ENV_FILE = Path(".env")
LOG_FILE = Path("bot.log")

FUN_PHRASES = [
    "🎲 Ваше число дня: {number}. Если чётное — повезёт, если нечётное — тоже повезёт.",
    "🐱 Секретный код доступа к каналу котиков: {number}.",
    "🎰 Выпало {number}. Ставьте на это в казино на свой страх и риск.",
    "🔮 Высшие силы (и функция random) выбрали для вас число {number}.",
    "🤫 Сегодняшнее число: {number}. Не делите его на ноль.",
    "👀 Число {number} было выбрано. Оно смотрит на вас.",
    "🎯 Случайность сказала: {number}. Спорьте с ней, если смеете.",
    "✨ Число {number} — это то, что вы искали всю жизнь.",
    "🍀 Джекпот: {number}! (скорее всего нет, но приятно dreaming).",
    "🤡 Ваше число: {number}. Не теряйте его, оно únicas.",
    "📊 Официальная статистика дня: {number} из 1000 человек это подтверждают.",
    "🎉 Поздравляем! Ваше счастливое число сегодня — {number}.",
    "🔢 Введите код {number}, чтобы активировать режим удачи.",
    "🎡 Крутим барабан… и выпадает {number}!.",
    "💫 Вселенная шепчет: {number}. Прислушайтесь."
]

TIME_PHRASES = {
    "09:00": "☀️ Солнце встало... и отдало число {number}.",
    "22:00": "🦉 Ночная пташка отдала число {number}.",
}


def log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_env(path: Path) -> dict:
    env = dict(os.environ)
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                env[key.strip()] = value.strip()
    return env


def html_error(body: str) -> bool:
    try:
        desc = str(json.loads(body).get("description", "")).lower()
        return "parse" in desc or "entity" in desc
    except Exception:
        return "parse" in body.lower() or "entity" in body.lower()


def send(token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"

    def post(parse_mode):
        payload = {"chat_id": chat_id, "text": text}
        if parse_mode:
            payload["parse_mode"] = parse_mode
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            resp.read()

    try:
        post("HTML")
        return
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        if e.code == 400 and html_error(body):
            try:
                post(None)
                return
            except Exception as e2:
                log(f"Ошибка отправки (повтор без HTML): {e2}")
        else:
            log(f"Ошибка Telegram: HTTP {e.code}")
    except Exception as e:
        log(f"Ошибка отправки: {e}")


def parse_times(value: str) -> list:
    times = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        times.append(part[:5])
    return times


def main() -> None:
    env = load_env(ENV_FILE)

    tz = env.get("TZ", "UTC")
    os.environ["TZ"] = tz
    try:
        time.tzset()
    except AttributeError:
        pass

    token = env.get("BOT_TOKEN", "")
    chat_id = env.get("CHANNEL_ID", "")
    send_times = parse_times(env.get("SEND_TIMES", ""))
    interval_minutes = int(env.get("SEND_INTERVAL_MINUTES", "0") or "0")

    if not token:
        print("В переменных окружения не задан BOT_TOKEN.")
        return
    if not chat_id:
        print("В переменных окружения не задан CHANNEL_ID.")
        return

    if interval_minutes > 0:
        log(f"Бот запущен. Отправка каждые {interval_minutes} минут")
    elif send_times:
        log(f"Бот запущен. Отправка в: {', '.join(send_times)}")
    else:
        print("В переменных окружения не задан SEND_TIMES или SEND_INTERVAL_MINUTES.")
        return

    sent_minutes = set()
    last_day = None

    try:
        while True:
            now = datetime.now()
            current_day = now.strftime("%Y-%m-%d")

            if last_day is not None and current_day != last_day:
                sent_minutes = set()
            last_day = current_day

            current_minute = now.strftime("%H:%M")
            now_minute_total = now.hour * 60 + now.minute

            targets = []
            if interval_minutes > 0:
                if now_minute_total % interval_minutes == 0:
                    targets.append(current_minute)
            else:
                targets = send_times

            for t in targets:
                if t not in sent_minutes and current_minute == t:
                    number = random.randint(1, 1000)
                    if t in TIME_PHRASES:
                        phrase = TIME_PHRASES[t].replace("{number}", str(number))
                    else:
                        phrase = random.choice(FUN_PHRASES).replace("{number}", str(number))
                    text = (
                        f"<b>🎲 Случайное число</b>\n"
                        f"{phrase}\n"
                        f"Время: {now.hour:02d}:{now.minute:02d}:{now.second:02d}"
                    )
                    send(token, chat_id, text)
                    log(f"Отправлено: число {number} в {now.strftime('%H:%M:%S')} (время {t})")
                    sent_minutes.add(t)

            time.sleep(1)
    except KeyboardInterrupt:
        log("Остановлен пользователем")


if __name__ == "__main__":
    main()
