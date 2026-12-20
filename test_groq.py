import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
resp = client.chat.completions.create(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    messages=[{"role": "user", "content": "Hello Smart Kisan, give 2 wheat tips"}],
    max_completion_tokens=200
)
print("SUCCESS!")
print(resp.choices[0].message.content)