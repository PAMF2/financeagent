from pydantic import BaseModel


class InternalMessage(BaseModel):
    user_id: str
    text: str | None = None
    image_url: str | None = None
    image_base64: str | None = None
    mime_type: str | None = None
    timestamp: str | None = None
    raw: dict | None = None
