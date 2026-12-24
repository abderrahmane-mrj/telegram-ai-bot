# Telegram AI Bot

A Telegram bot that answers text messages using the Mercury 2 model from Inception Labs. It is written in Python and runs as a serverless function on Vercel.

## How it works

1. Telegram sends each new message to the webhook in `api/webhook.py`.
2. The webhook checks that the request really comes from Telegram.
3. The text goes to the Inception Labs API, and the answer is sent back as a reply.

The bot only understands text. For photos, files, voice messages, videos, audio and stickers, it replies that they are not supported yet. It does not remember earlier messages.

## Security

- **Secrets stay out of the code.** The bot token and API key are read from environment variables, and `.env` is ignored by Git.
- **Requests are verified.** When `TELEGRAM_WEBHOOK_SECRET` is set, requests without the matching secret header are rejected with `403`. The comparison is constant-time.
- **Request size is limited.** Empty requests and requests over 1 MB are rejected.
- **Messages are not logged.** Logs record the type of event, not what users write.

Known limit: there is no rate limiting per user yet.

## Environment variables

| Name | Required | Purpose |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | Yes | Bot token from [@BotFather](https://t.me/BotFather) |
| `INCEPTION_API_KEY` | Yes | Inception Labs API key |
| `TELEGRAM_WEBHOOK_SECRET` | Strongly recommended | Random value used to verify requests (letters, digits, `_` and `-`) |

## Deploy

1. Import this repository into Vercel and add the environment variables.
2. Generate a secret:

   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

3. Register the webhook with the same secret:

   ```bash
   curl "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/setWebhook" \
     --data-urlencode "url=https://YOUR-PROJECT.vercel.app/api/webhook" \
     --data-urlencode "secret_token=$TELEGRAM_WEBHOOK_SECRET"
   ```

## Tests

```bash
pip install -r requirements.txt
python -m unittest discover tests
```

## Tech

Python, pyTelegramBotAPI, httpx, Vercel Functions
