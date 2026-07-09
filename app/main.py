import os

import httpx
from deep_translator import GoogleTranslator
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Geo → UA Telegram Translator")

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


class TranslateRequest(BaseModel):
    message: str = Field(..., min_length=1)
    chat_id: str | int
    sender: str | None = None


class TranslateResponse(BaseModel):
    original: str
    translated: str
    chat_id: str | int


def translate_ka_to_uk(text: str) -> str:
    return GoogleTranslator(source="ka", target="uk").translate(text)


async def send_telegram(chat_id: str | int, text: str) -> None:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{TELEGRAM_API}/sendMessage",
            json={"chat_id": chat_id, "text": text},
        )
        if response.status_code != 200:
            raise HTTPException(502, f"Telegram error: {response.text}")
        data = response.json()
        if not data.get("ok"):
            raise HTTPException(502, f"Telegram error: {data}")


@app.post("/translate", response_model=TranslateResponse)
async def translate_and_send(body: TranslateRequest):
    try:
        translated = translate_ka_to_uk(body.message)
    except Exception as exc:
        raise HTTPException(502, f"Translation failed: {exc}") from exc

    if body.sender:
        telegram_text = f"👤 {body.sender}\n\n🇬🇪 {body.message}\n\n🇺🇦 {translated}"
    else:
        telegram_text = f"🇬🇪 {body.message}\n\n🇺🇦 {translated}"

    await send_telegram(body.chat_id, telegram_text)

    return TranslateResponse(
        original=body.message,
        translated=translated,
        chat_id=body.chat_id,
    )


@app.get("/health")
async def health():
    return {"status": "ok"}
