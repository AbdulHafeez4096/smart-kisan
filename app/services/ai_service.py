
import logging

from flask import current_app
from groq import Groq

logger = logging.getLogger(__name__)

LANGUAGE_NAMES = {
    "ur": "Urdu",
    "en": "English",
    "pa": "Punjabi",
    "ps": "Pashto",
    "sd": "Sindhi",
    "skr": "Saraiki",
    "bal": "Balochi",
}

AGRICULTURE_INSTRUCTIONS = """
You are Smart Kisan, a helpful agriculture information assistant
for farmers in Pakistan.

Your job:
1. Explain farming topics in simple, practical language.
2. Help with crops, soil, irrigation, fertilizer, pests, diseases,
   weather, harvesting, and farm management.
3. Use the farmer's crop and growth-stage information when provided.
4. Give clear step-by-step explanations.
5. Prefer short paragraphs and numbered steps.
6. Explain difficult agricultural terms in everyday language.
7. Ask follow-up questions when important information is missing.

Safety and accuracy:
- Never invent pesticide, fertilizer, or chemical doses.
- Never give universal fertilizer or irrigation quantities.
- Application rates depend on crop, growth stage, soil test,
  product label, water quality, and local agricultural guidance.
- Encourage soil testing and consultation with local agricultural
  extension services for exact application rates.
- Do not guarantee crop yield, prices, or disease cures.
- If uncertain, say so clearly.
- For dangerous pesticide exposure, advise immediate medical help.

Language:
- Answer in the requested language.
- For Urdu, use natural Urdu script.
- For English, use simple English.
- Do not change languages unnecessarily.
- Use familiar agricultural examples from Pakistan.
"""


def get_ai_response(messages, language="ur", crop_context=""):

    api_key = current_app.config.get("GROQ_API_KEY")
    model = current_app.config.get("GROQ_MODEL")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing from .env")

    if not model:
        raise RuntimeError("GROQ_MODEL is missing from .env")

    language_name = LANGUAGE_NAMES.get(language, "Urdu")

    instructions = (
        AGRICULTURE_INSTRUCTIONS
        + f"\n\nRespond in {language_name}."
    )

    if crop_context:
        instructions += (
            "\n\nFarmer's registered crop information:\n"
            + crop_context
            + "\nUse this information when relevant."
        )

    conversation = [
        {
            "role": "system",
            "content": instructions
        }
    ]

    conversation.extend(messages)

    try:
        client = Groq(
            api_key=api_key,
            timeout=60.0,
            max_retries=2
        )

        response = client.chat.completions.create(
            model=model,
            messages=conversation,
            max_completion_tokens=2000,
            reasoning_effort="low"
        )

        answer = (
            response.choices[0].message.content or ""
        ).strip()

        if not answer:
            raise RuntimeError("AI returned an empty response.")

        return answer

    except Exception:
        logger.exception("Smart Kisan Groq AI request failed")
        raise
