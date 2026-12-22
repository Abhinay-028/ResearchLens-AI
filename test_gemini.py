import os
from google import genai

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("API key not found.")
else:
    client = genai.Client(api_key=api_key)

    print("Connecting to Gemini...")
    print("\nAvailable models:\n")

    for model in client.models.list():
        if "generateContent" in (model.supported_actions or []):
            print(model.name)

    print("\nGemini connection successful!")