from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=api_key)
    # Testing with 2.0-flash which is in the list
    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents="Hello, this is a test with 2.0-flash."
    )
    print("Response Success!")
    print(response.text)
except Exception as e:
    print("Error during API call:")
    print(e)
