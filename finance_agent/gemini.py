import google.generativeai as genai

from .settings import get_env


def extract_receipt_text(image_bytes: bytes, mime_type: str = "image/jpeg") -> str:
    api_key = get_env("GOOGLE_API_KEY", required=True)
    model_name = get_env("GEMINI_OCR_MODEL", "gemini-3-flash")
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name)

    prompt = (
        "Extraia o texto da nota fiscal e destaque valor total, data e estabelecimento. "
        "Responda em portugues com um resumo curto e o texto bruto."
    )

    response = model.generate_content(
        [
            prompt,
            {
                "mime_type": mime_type,
                "data": image_bytes,
            },
        ]
    )
    return response.text or ""
