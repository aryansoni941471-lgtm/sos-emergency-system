import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
print(f"Testing with google-generativeai SDK...")

genai.configure(api_key=api_key)

try:
    model = genai.GenerativeModel('gemini-pro')
    response = model.generate_content("Hello, this is a test.")
    print("Response Success!")
    print(response.text)
except Exception as e:
    print("Error during API call:")
    print(e)
