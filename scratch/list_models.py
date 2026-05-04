import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=api_key)
    for model in client.models.list():
        print(f"Model ID: {model.name}")
except Exception as e:
    print("Error:", str(e))
