import base64
from typing import Any

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request

from finance_agent.gemini import extract_receipt_text
from finance_agent.settings import get_env
from webhook.providers.placeholder import parse_payload


load_dotenv()


app = FastAPI(title="Finance Agent Webhook")


def _require_token(provided: str | None) -> None:
    expected = get_env("WEBHOOK_TOKEN")
    if expected and provided != expected:
        raise HTTPException(status_code=401, detail="invalid token")


def _fetch_image_bytes(image_url: str) -> tuple[bytes, str]:
    resp = requests.get(image_url, timeout=20)
    resp.raise_for_status()
    mime = resp.headers.get("content-type", "image/jpeg")
    return resp.content, mime


def _image_from_message(message: dict) -> tuple[bytes | None, str | None]:
    if message.get("image_base64"):
        data = base64.b64decode(message["image_base64"])
        mime = message.get("mime_type") or "image/jpeg"
        return data, mime
    if message.get("image_url"):
        data, mime = _fetch_image_bytes(message["image_url"])
        return data, mime
    return None, None


def _build_prompt(text: str | None, receipt_text: str | None) -> str:
    base = text or "Recebi uma nota fiscal."
    if receipt_text:
        return f"{base}\n\nTexto da nota fiscal:\n{receipt_text}"
    return base


def _extract_reply(data: Any) -> str:
    if isinstance(data, dict):
        if "reply" in data and isinstance(data["reply"], str):
            return data["reply"]
        events = data.get("events")
        if isinstance(events, list):
            return _extract_reply(events)
        message = data.get("message")
        if isinstance(message, dict):
            parts = message.get("parts")
            if isinstance(parts, list):
                for part in parts:
                    text = part.get("text")
                    if isinstance(text, str) and text.strip():
                        return text
        return ""

    if isinstance(data, list):
        for event in reversed(data):
            content = event.get("content") or event.get("message") or {}
            parts = content.get("parts")
            if isinstance(parts, list):
                for part in parts:
                    text = part.get("text")
                    if isinstance(text, str) and text.strip():
                        return text
        return ""

    return ""


def _call_adk(user_id: str, text: str) -> Any:
    base = get_env("ADK_API_BASE", "http://localhost:8000").rstrip("/")
    app_name = get_env("ADK_APP_NAME", "finance_agent")
    session_prefix = get_env("ADK_SESSION_PREFIX", "whatsapp")
    style = (get_env("ADK_REQUEST_STYLE", "camel") or "camel").lower()
    message = {"role": "user", "parts": [{"text": text}]}
    if style == "snake":
        payload = {
            "app_name": app_name,
            "user_id": user_id,
            "session_id": f"{session_prefix}:{user_id}",
            "new_message": message,
        }
    else:
        payload = {
            "appName": app_name,
            "userId": user_id,
            "sessionId": f"{session_prefix}:{user_id}",
            "newMessage": message,
        }
    resp = requests.post(f"{base}/run", json=payload, timeout=60)
    resp.raise_for_status()
    return resp.json()


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/webhook/whatsapp")
async def whatsapp_webhook(
    request: Request,
    x_webhook_token: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_token(x_webhook_token)
    payload = await request.json()
    message = parse_payload(payload)

    image_bytes, mime = _image_from_message(message.model_dump())
    receipt_text = None
    if image_bytes:
        receipt_text = extract_receipt_text(image_bytes, mime_type=mime or "image/jpeg")

    prompt = _build_prompt(message.text, receipt_text)
    adk_response = _call_adk(message.user_id, prompt)
    reply = _extract_reply(adk_response)

    return {
        "reply": reply,
        "receipt_text": receipt_text,
        "adk_raw": adk_response,
    }
