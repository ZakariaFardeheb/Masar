"""LLMClient: the ONE door to AI Grid. Every AI feature calls complete_json()."""
import hashlib
import json
import os

import psycopg
import redis
from openai import OpenAI
from pydantic import BaseModel, ValidationError


class AIBudgetExceeded(Exception):
    code = "AI_BUDGET_EXCEEDED"


class LLMClient:
    def __init__(self):
        self.ai = OpenAI(
            base_url=os.environ["AI_GRID_BASE_URL"],
            api_key=os.environ["AI_GRID_API_KEY"],
        )
        # Redis and DB are optional while you develop alone: without them, no cache / no logging.
        try:
            self.cache = redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379"))
            self.cache.ping()
        except Exception:
            self.cache = None
        self.db_url = os.environ.get("DATABASE_URL")
        self.price_in = float(os.environ.get("AI_PRICE_PER_1K_IN_DZD", "0"))
        self.price_out = float(os.environ.get("AI_PRICE_PER_1K_OUT_DZD", "0"))
        self.daily_budget = float(os.environ.get("AI_DAILY_BUDGET_DZD", "4000"))

    # ---------- the main method ----------
    def complete_json(self, task: str, model: str, prompt_version: str,
                      system: str, user: str, schema: type[BaseModel],
                      user_id: str | None = None, images: list[str] | None = None) -> BaseModel:
        """task = 'cv_extract', 'letter_review'...  schema = Pydantic class the answer must fit.
        images = optional list of base64 data URLs (only for vision models)."""
        input_hash = hashlib.sha256((system + user + "".join(images or [])).encode()).hexdigest()
        key = "ai:" + hashlib.sha256(f"{task}|{model}|{prompt_version}|{input_hash}".encode()).hexdigest()

        # 1. cache
        hit = self.cache.get(key) if self.cache else None
        if hit:
            self._log(user_id, task, model, prompt_version, 0, 0, 0, cached=True, ok=True)
            return schema.model_validate_json(hit)

        # 2. budget guard
        if self._spent_today() >= self.daily_budget:
            self._log(user_id, task, model, prompt_version, 0, 0, 0, cached=False, ok=False)
            raise AIBudgetExceeded("Daily AI budget reached")

        # 3-4. call + validate, one retry
        messages = self._build_messages(system, user, schema, images)
        last_error = None
        for attempt in range(2):
            resp = self.ai.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0,
            )
            text = resp.choices[0].message.content or ""
            p_tok = resp.usage.prompt_tokens if resp.usage else 0
            c_tok = resp.usage.completion_tokens if resp.usage else 0
            cost = p_tok / 1000 * self.price_in + c_tok / 1000 * self.price_out
            try:
                result = schema.model_validate_json(text)
                # 5. log  6. cache 24 h
                self._log(user_id, task, model, prompt_version, p_tok, c_tok, cost, cached=False, ok=True)
                if self.cache:
                    self.cache.set(key, result.model_dump_json(), ex=24 * 3600)
                return result
            except ValidationError as e:
                self._log(user_id, task, model, prompt_version, p_tok, c_tok, cost, cached=False, ok=False)
                last_error = e
                messages.append({"role": "assistant", "content": text})
                messages.append({"role": "user", "content":
                    f"Your JSON was invalid: {e.errors()[:3]}. Answer again with valid JSON only."})
        raise ValueError(f"LLM output invalid after retry: {last_error}")

    # ---------- helpers ----------
    def _build_messages(self, system, user, schema, images):
        system_full = (system + "\n\nAnswer with JSON only, matching this JSON schema:\n"
                       + json.dumps(schema.model_json_schema()))
        if images:
            content = [{"type": "text", "text": user}] + [
                {"type": "image_url", "image_url": {"url": img}} for img in images]
        else:
            content = user
        return [{"role": "system", "content": system_full}, {"role": "user", "content": content}]

    def _spent_today(self) -> float:
        if not self.db_url:
            return 0.0
        with psycopg.connect(self.db_url) as conn:
            row = conn.execute(
                "select coalesce(sum(cost_dzd), 0) from ai_calls "
                "where created_at >= date_trunc('day', now() at time zone 'Africa/Algiers') "
                "at time zone 'Africa/Algiers'").fetchone()
            return float(row[0])

    def _log(self, user_id, task, model, prompt_version, p_tok, c_tok, cost, cached, ok):
        if not self.db_url:
            print(f"[ai] {task} {model} in={p_tok} out={c_tok} cost={cost:.2f} DZD cached={cached} ok={ok}")
            return
        with psycopg.connect(self.db_url) as conn:
            conn.execute(
                "insert into ai_calls (user_id, task, model, prompt_version, prompt_tokens, "
                "completion_tokens, cost_dzd, cached, ok) values (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (user_id, task, model, prompt_version, p_tok, c_tok, round(cost, 2), cached, ok))


def load_prompt(name: str) -> tuple[str, str]:
    """Reads app/ai/prompts/<name>.md. First line must be: version: v1"""
    path = os.path.join(os.path.dirname(__file__), "prompts", f"{name}.md")
    with open(path, encoding="utf-8") as f:
        first, rest = f.read().split("\n", 1)
    return first.replace("version:", "").strip(), rest.strip()