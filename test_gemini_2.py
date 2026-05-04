from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
print(f"Testing Gemini 2.0 with API Key: {api_key[:10]}...")

try:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents="Hello, this is a test."
    )
    print("Response Success!")
    print(response.text)
except Exception as e:
    print("Error during API call:")
    print(e)
