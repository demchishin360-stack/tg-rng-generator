# Telegram бот случайного числа

1. Скопируйте `.env.example` в `.env` и укажите `BOT_TOKEN`, `CHANNEL_ID` и `SEND_INTERVAL_MINUTES`.
2. `SEND_INTERVAL_MINUTES=30` — присылать число каждые 30 минут круглосуточно.
   Альтернативно можно использовать `SEND_TIMES=10:00,15:30,17:10` — по конкретным временам.
3. Запустите: `python bot.py`
