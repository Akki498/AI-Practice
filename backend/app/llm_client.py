import os
import json
import time
import logging
import anthropic
import httpx
from app.models import ParsedIssue, TestCase

logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
DEFAULT_OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

# Provider routing
ANTHROPIC_MODELS = {"claude-sonnet-4-5", "claude-opus-4-5", "claude-haiku-4-5"}
OPENAI_MODELS    = {"gpt-4o", "gpt-4o-mini", "gpt-4-turbo"}
GROQ_MODELS      = {"llama-3.3-70b-versatile", "mixtral-8x7b-32768", "llama3-70b-8192"}

SYSTEM_PROMPT = """You are a senior QA engineer. Given a Jira user story and a test template, generate structured test cases.

RULES:
- Return ONLY a valid JSON array — no markdown, no prose, no code fences.
- Generate AT LEAST 5 test cases. More is better.
- Each test case must follow this exact schema:
  {
    "id": "TC_001",
    "title": "string",
    "type": "Positive | Negative | Edge | Boundary | Security",
    "priority": "P0 | P1 | P2",
    "preconditions": "string",
    "steps": ["step 1", "step 2"],
    "test_data": "string",
    "expected_result": "string",
    "linked_jira_id": "PROJ-123"
  }
- IDs must be sequential: TC_001, TC_002, ...
- Steps must be concrete and actionable.
- Cover the types specified in the template's coverage_categories.
- P0 = critical path, P1 = important, P2 = nice-to-have.
"""


def _build_user_prompt(issue: ParsedIssue, template_yaml: str) -> str:
    return f"""## Jira Issue: {issue.id}

**Summary:** {issue.summary}
**Type:** {issue.issue_type}
**Priority:** {issue.priority}
**Components:** {', '.join(issue.components) or 'N/A'}

**Description:**
{issue.description}

**Acceptance Criteria:**
{issue.acceptance_criteria or 'Not specified — infer from description.'}

---

## Test Template (YAML):
{template_yaml}

---

Generate test cases now. Return ONLY the JSON array."""


def _parse_response(raw: str, issue: ParsedIssue) -> list[TestCase]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        cases_raw = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}\n\nRaw (first 500 chars):\n{raw[:500]}")

    if not isinstance(cases_raw, list):
        raise ValueError("LLM response was not a JSON array.")

    test_cases = []
    for i, tc in enumerate(cases_raw):
        test_cases.append(TestCase(
            id=tc.get("id", f"TC_{i+1:03d}"),
            title=tc.get("title", ""),
            type=tc.get("type", "Positive"),
            priority=tc.get("priority", "P1"),
            preconditions=tc.get("preconditions", ""),
            steps=tc.get("steps", []),
            test_data=tc.get("test_data", ""),
            expected_result=tc.get("expected_result", ""),
            linked_jira_id=tc.get("linked_jira_id", issue.id),
        ))

    if len(test_cases) < 5:
        raise ValueError(f"LLM returned only {len(test_cases)} test cases (minimum 5 required). Try regenerating.")

    return test_cases


async def _call_anthropic(model: str, user_prompt: str) -> tuple[str, int, int]:
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    message = client.messages.create(
        model=model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return message.content[0].text, message.usage.input_tokens, message.usage.output_tokens


async def _call_openai(model: str, user_prompt: str) -> tuple[str, int, int]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OpenAI API key is not configured. Add OPENAI_API_KEY to backend/.env and restart the server.")
    
    last_err = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                        "max_tokens": 4096,
                    },
                )
            if resp.status_code == 429:
                wait = 2 ** attempt  # 1s, 2s, 4s
                logger.warning("OpenAI 429 rate limit, retrying in %ds (attempt %d/3)", wait, attempt + 1)
                await __import__("asyncio").sleep(wait)
                last_err = f"OpenAI rate limit (429). Wait a moment and try again, or switch to a Claude model."
                continue
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            return text, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                last_err = "OpenAI rate limit (429). Wait a moment and try again, or switch to a Claude model."
                continue
            raise
    raise ValueError(last_err or "OpenAI request failed after 3 retries.")


async def _call_groq(model: str, user_prompt: str) -> tuple[str, int, int]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("Groq API key is not configured. Add GROQ_API_KEY to backend/.env and restart the server.")
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": 4096,
            },
        )
    resp.raise_for_status()
    data = resp.json()
    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return text, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)


async def generate_test_cases(
    issue: ParsedIssue,
    template_yaml: str,
    llm_provider: str | None = None,
) -> tuple[list[TestCase], int, int, int]:
    """Returns (test_cases, latency_ms, input_tokens, output_tokens)."""
    model = llm_provider or DEFAULT_MODEL
    user_prompt = _build_user_prompt(issue, template_yaml)

    start = time.time()

    if model in ANTHROPIC_MODELS or model.startswith("claude"):
        raw, input_tokens, output_tokens = await _call_anthropic(model, user_prompt)
    elif model in OPENAI_MODELS or model.startswith("gpt"):
        raw, input_tokens, output_tokens = await _call_openai(DEFAULT_OPENAI_MODEL, user_prompt)
    elif model in GROQ_MODELS or "llama" in model or "mixtral" in model:
        raw, input_tokens, output_tokens = await _call_groq(model, user_prompt)
    else:
        # Default to Anthropic
        raw, input_tokens, output_tokens = await _call_anthropic(model, user_prompt)

    latency_ms = int((time.time() - start) * 1000)
    logger.info("LLM done | model=%s latency_ms=%d in=%d out=%d", model, latency_ms, input_tokens, output_tokens)

    test_cases = _parse_response(raw, issue)
    return test_cases, latency_ms, input_tokens, output_tokens
