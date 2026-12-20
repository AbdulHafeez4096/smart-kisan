from dotenv import load_dotenv
from groq import Groq
import os

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

if not api_key:
    print("ERROR: GROQ_API_KEY is missing.")
    raise SystemExit(1)

try:
    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": "Give me three wheat farming tips for Pakistan."
            }
        ],
        max_completion_tokens=200
    )

    print("SUCCESS: Groq AI is working!")
    print(response.choices[0].message.content)

except Exception as error:
    print("GROQ CONNECTION FAILED")
    print(type(error).__name__)
    print(error)