"""AI-00: run with  python scripts/test_aigrid.py  (from the repo root, .env filled with AI_GRID_API_KEY)."""
import base64
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parents[1] / "api" / ".env")
ai = OpenAI(base_url=os.environ.get("AI_GRID_BASE_URL", "https://app.ai-grid.io/v1"),
            api_key=os.environ["AI_GRID_API_KEY"])

# 1. Which models exist?
models = [m.id for m in ai.models.list().data]
print("MODELS:", models)

MODEL = input("Type a model name to test: ").strip()

# 2. JSON mode + speed + tokens
t = time.time()
r = ai.chat.completions.create(model=MODEL, response_format={"type": "json_object"}, messages=[
    {"role": "user", "content": 'Return JSON {"city": "...", "country": "..."} for the capital of Algeria.'}])
print("JSON:", r.choices[0].message.content)
print(f"TIME: {time.time() - t:.1f}s  TOKENS in={r.usage.prompt_tokens} out={r.usage.completion_tokens}")
json.loads(r.choices[0].message.content)
print("JSON mode OK")

# 3. Vision: put any small photo next to this file, named test.jpg
if os.path.exists("scripts/test.jpg"):
    img = base64.b64encode(open("scripts/test.jpg", "rb").read()).decode()
    try:
        r = ai.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": [
            {"type": "text", "text": "Describe this image in one sentence."},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}}]}])
        print("VISION OK:", r.choices[0].message.content)
    except Exception as e:
        print("NO VISION for this model:", e)
