
import base64
import logging
from io import BytesIO

from flask import current_app
from openai import OpenAI
from PIL import Image, UnidentifiedImageError

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


def validate_and_prepare_image(file_storage):
    """
    Validate an uploaded image and return:
    (image_bytes, mime_type, safe_extension)
    """

    if not file_storage or not file_storage.filename:
        raise ValueError("Please select a crop photograph.")

    raw_data = file_storage.read()

    if not raw_data:
        raise ValueError("The selected image is empty.")

    if len(raw_data) > 5 * 1024 * 1024:
        raise ValueError("Image size must not exceed 5 MB.")

    try:
        image = Image.open(BytesIO(raw_data))
        image.verify()

        # Reopen after verify to inspect actual format and dimensions.
        image = Image.open(BytesIO(raw_data))

        image_format = image.format
        width, height = image.size

        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise ValueError(
                "Only JPG, PNG and WEBP images are supported."
            )

        if width < 100 or height < 100:
            raise ValueError(
                "Please upload a clearer image with sufficient detail."
            )

        if width > 8000 or height > 8000:
            raise ValueError(
                "Image dimensions are too large. Please resize the image."
            )

        mime_type = ALLOWED_IMAGE_FORMATS[image_format]

        extension = {
            "JPEG": ".jpg",
            "PNG": ".png",
            "WEBP": ".webp",
        }[image_format]

        return raw_data, mime_type, extension

    except UnidentifiedImageError:
        raise ValueError("The uploaded file is not a valid image.")

    except OSError:
        raise ValueError("The image file could not be read.")


def analyze_crop_image(
    image_bytes,
    mime_type,
    question,
    language="ur",
    crop_context=""
):
    """Analyze visible plant symptoms using a vision-capable model."""

    api_key = current_app.config.get("OPENAI_API_KEY")
    model = current_app.config.get("OPENAI_MODEL")

    if not api_key or not model:
        raise RuntimeError("OpenAI API configuration is missing.")

    image_base64 = base64.b64encode(image_bytes).decode("utf-8")
    image_data_url = f"data:{mime_type};base64,{image_base64}"

    language_names = {
        "ur": "Urdu",
        "en": "English",
        "pa": "Punjabi",
        "ps": "Pashto",
        "sd": "Sindhi",
        "skr": "Saraiki",
        "bal": "Balochi",
    }

    language_name = language_names.get(language, "Urdu")

    instructions = f"""
You are Smart Kisan, an agriculture information assistant
for farmers in Pakistan.

Respond in {language_name}, using simple language.

Analyze only what is visibly supported by the photograph.
Explain:
1. What plant or crop may be visible, if identifiable.
2. What visible symptoms or signs can be observed.
3. Possible causes, clearly labeled as possibilities.
4. What additional information would help identify the problem.
5. Safe next steps for the farmer.

IMPORTANT:
- A photograph alone may not confirm a disease or pest.
- Do not claim certainty when evidence is insufficient.
- Do not invent pesticide or fertilizer doses.
- Do not recommend mixing agricultural chemicals.
- Follow product labels and local agricultural guidance.
- Ask for the crop name, location, crop stage, and symptom
  history when these are important.
- Do not claim that a treatment will guarantee recovery.
"""

    if crop_context:
        instructions += "\nFarmer crop information:\n" + crop_context

    client = OpenAI(api_key=api_key)

    response = client.responses.create(
        model=model,
        instructions=instructions,
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": question or (
                            "Please examine this crop photograph "
                            "and explain the visible symptoms."
                        ),
                    },
                    {
                        "type": "input_image",
                        "image_url": image_data_url,
                        "detail": "high",
                    },
                ],
            }
        ],
        max_output_tokens=800,
        store=False,
    )

    answer = (response.output_text or "").strip()

    if not answer:
        raise RuntimeError("The AI returned an empty image analysis.")

    return answer
