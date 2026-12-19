import os
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL")

if not API_KEY:
    raise ValueError("Gemini API key not found!")

# Initialize Gemini
client = genai.Client(api_key=API_KEY)

try:
    print("Connecting to ForensicQuery AI...")

    response = client.models.generate_content(
        model=MODEL,
        contents="Introduce yourself as ForensicQuery AI, "
                 "an intelligent digital investigation assistant."
    )

    print("\nCONNECTION SUCCESSFUL!")
    print(response.text)

except Exception as e:
    print("API Error:", e)