
import os
from dotenv import load_dotenv

from langchain.chat_models import init_chat_model
from langchain.messages import SystemMessage, HumanMessage

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found in .env")

model = init_chat_model(
    "google_genai:gemini-3.5-flash-lite",
    api_key=api_key,
    temperature=0.3
)

messages = [
    SystemMessage(
        "You are a helpful Student Assistant. "
        "Explain everything in simple English."
    ),
    HumanMessage(
        "Explain RAG in simple English."
    )
]

response = model.invoke(messages)

print("AI Response:")
print(response.text)
