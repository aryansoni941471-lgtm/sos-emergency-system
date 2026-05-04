from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=api_key)
    print("Connecting to gemini-flash-latest...")
    response = client.models.generate_content(
        model='gemini-flash-latest',
        contents="Hello, tell me a short safety tip."
    )
    print("Response Success!")
    print(response.text)
except Exception as e:
    print("Error during API call:")
    print(e)
