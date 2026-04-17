from __future__ import annotations
import json
import re
import time
import anthropic
from specguard.config import Settings


def get_client() -> anthropic.Anthropic:
    settings = Settings.load()
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def build_cached_spec_content(spec_text: str) -> list[dict]:
    """Wrap spec text in a prompt-cache block. Reuse across all 3 phases."""
    return [
        {
            "type": "text",
            "text": f"AGENT SPECIFICATION:\n\n{spec_text}",
            "cache_control": {"type": "ephemeral"},
        }
    ]


def claude_analyze(
    system_prompt: str,
    cached_content: list[dict],
    user_query: str,
    max_tokens: int = 4096,
    retries: int = 3,
) -> str:
    settings = Settings.load()
    client = get_client()
    for attempt in range(retries):
        try:
            response = client.messages.create(
                model=settings.claude_model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": cached_content + [{"type": "text", "text": user_query}],
                    }
                ],
            )
            return response.content[0].text
        except anthropic.RateLimitError:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
            else:
                raise
        except anthropic.APIError as e:
            if attempt < retries - 1:
                time.sleep(1)
            else:
                raise


def parse_llm_json(raw: str) -> dict:
    """Strip markdown fences and parse JSON from LLM response."""
    text = raw.strip()
    # Remove ```json ... ``` fences
    fenced = re.search(r"```(?:json)?\s*([\s\S]+?)```", text)
    if fenced:
        text = fenced.group(1).strip()
    # Find outermost { ... }
    start = text.find("{")
    end = text.rfind("}") + 1
    if start >= 0 and end > start:
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass
    # Last resort: try full text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}
