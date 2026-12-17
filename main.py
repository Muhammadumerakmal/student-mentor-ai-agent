
import os
import time

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

# Load environment variables
load_dotenv()

# Check API key
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found in .env")

# Initialize Gemini
model = init_chat_model(
    "google_genai:gemini-3.5-flash-lite",
    api_key=api_key,
    timeout=60,
    max_retries=0,
)


def ask_gemini(prompt, max_retries=5):

    for attempt in range(max_retries):
        try:
            response = model.invoke(prompt)
            return response.text

        except Exception as error:
            error_message = str(error)

            if "503" in error_message or "UNAVAILABLE" in error_message:
                wait_time = 2 ** attempt
                print(f"Gemini busy. Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                print("Error:", error)
                return None

    print("Gemini unavailable. Try again later.")
    return None


if __name__ == "__main__":
    print("Student Helper Agent Started!")

    answer = ask_gemini(
        "Explain AI agents in simple English."
    )

    if answer:
        print("\nGemini Response:")
        print(answer)
