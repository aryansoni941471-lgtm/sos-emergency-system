from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
print(f"Testing with gemini-1.5-flash-8b...")

try:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model='gemini-1.5-flash-8b',
        contents="Hello, this is a test."
    )
    print("Response Success!")
    print(response.text)
except Exception as e:
    print("Error during API call:")
    print(e)
