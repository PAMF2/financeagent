from pydantic import BaseModel

from ..models import InternalMessage


class PlaceholderPayload(BaseModel):
    user_id: str
    text: str | None = None
    image_url: str | None = None
    image_base64: str | None = None
    mime_type: str | None = None
    timestamp: str | None = None


def parse_payload(payload: dict) -> InternalMessage:
    data = PlaceholderPayload(**payload)
    return InternalMessage(
        user_id=data.user_id,
        text=data.text,
        image_url=data.image_url,
        image_base64=data.image_base64,
        mime_type=data.mime_type,
        timestamp=data.timestamp,
        raw=payload,
    )
