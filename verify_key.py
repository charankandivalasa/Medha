import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
print(f"Testing API Key: {api_key}")

client = OpenAI(
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1"
)

try:
    models = client.models.list()
    print("✅ API Key is Valid! Successfully listed models.")
    # Try a simple completion
    print("Testing chat completion...")
    response = client.chat.completions.create(
        model="google/gemini-2.0-flash-001",
        messages=[{"role": "user", "content": "Hello"}],
    )
    print(f"✅ Chat Completion Success: {response.choices[0].message.content}")

except Exception as e:
    print(f"❌ API Key Verification Failed: {e}")
