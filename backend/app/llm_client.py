import os, json, time, logging, asyncio
import httpx
from app.models import ParsedIssue, TestCase

logger = logging.getLogger(__name__)

# Free provider model sets
GROQ_MODELS = {
    "llama-3.3-70b-versatile",
    "llama3-70b-8192",
    "llama3-8b-8192",
    "gemma2-9b-it",
    "deepseek-r1-distill-llama-70b",
    "mixtral-8x7b-32768",
}
GEMINI_MODELS = {
    "gemini-1.5-flash",
    "gemini-1.5-pro",
    "gemini-2.0-flash",
}
MISTRAL_MODELS = {
    "mistral-small-latest",
    "open-mistral-nemo",
    "open-mixtral-8x7b",
}

DEFAULT_MODEL = os.getenv("DEFAULT_LLM_MODEL", "llama-3.3-70b-versatile")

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
**Type:** {issue.issue_type} | **Priority:** {issue.priority}
**Components:** {', '.join(issue.components) or 'N/A'}

**Description:**
{issue.description}

**Acceptance Criteria:**
{issue.acceptance_criteria or 'Not specified — infer from description.'}

## Test Template (YAML):
{template_yaml}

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
        raise ValueError(f"LLM returned invalid JSON: {e}\n\nRaw:\n{raw[:400]}")
    if not isinstance(cases_raw, list):
        raise ValueError("LLM response was not a JSON array.")
    tcs = [TestCase(
        id=tc.get("id", f"TC_{i+1:03d}"),
        title=tc.get("title", ""),
        type=tc.get("type", "Positive"),
        priority=tc.get("priority", "P1"),
        preconditions=tc.get("preconditions", ""),
        steps=tc.get("steps", []),
        test_data=tc.get("test_data", ""),
        expected_result=tc.get("expected_result", ""),
        linked_jira_id=tc.get("linked_jira_id", issue.id),
    ) for i, tc in enumerate(cases_raw)]
    if len(tcs) < 5:
        raise ValueError(f"LLM returned only {len(tcs)} test cases (minimum 5). Try regenerating.")
    return tcs


async def _call_groq(model: str, prompt: str) -> tuple[str, int, int]:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise ValueError("Groq API key not configured. Get a free key at console.groq.com and add GROQ_API_KEY to backend/.env")
    for attempt in range(3):
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "max_tokens": 4096,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                },
            )
        if resp.status_code == 429:
            await asyncio.sleep(2 ** attempt)
            continue
        resp.raise_for_status()
        d = resp.json()
        u = d.get("usage", {})
        return d["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    raise ValueError("Groq rate limit hit. Wait a moment and try again.")


async def _call_gemini(model: str, prompt: str) -> tuple[str, int, int]:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise ValueError("Gemini API key not configured. Get a free key at aistudio.google.com and add GEMINI_API_KEY to backend/.env")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            url,
            params={"key": key},
            json={
                "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": 4096},
            },
        )
    if resp.status_code == 429:
        raise ValueError("Gemini rate limit hit. Wait a moment and try again.")
    resp.raise_for_status()
    d = resp.json()
    text = d["candidates"][0]["content"]["parts"][0]["text"]
    usage = d.get("usageMetadata", {})
    return text, usage.get("promptTokenCount", 0), usage.get("candidatesTokenCount", 0)


async def _call_mistral(model: str, prompt: str) -> tuple[str, int, int]:
    key = os.getenv("MISTRAL_API_KEY")
    if not key:
        raise ValueError("Mistral API key not configured. Get a free key at console.mistral.ai and add MISTRAL_API_KEY to backend/.env")
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.mistral.ai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "max_tokens": 4096,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
            },
        )
    if resp.status_code == 429:
        raise ValueError("Mistral rate limit hit. Wait a moment and try again.")
    resp.raise_for_status()
    d = resp.json()
    u = d.get("usage", {})
    return d["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)


async def generate_test_cases(
    issue: ParsedIssue,
    template_yaml: str,
    llm_provider: str | None = None,
) -> tuple[list[TestCase], int, int, int]:
    model = llm_provider or DEFAULT_MODEL
    prompt = _build_user_prompt(issue, template_yaml)
    start = time.time()

    if model in GROQ_MODELS:
        raw, inp, out = await _call_groq(model, prompt)
    elif model in GEMINI_MODELS or model.startswith("gemini"):
        raw, inp, out = await _call_gemini(model, prompt)
    elif model in MISTRAL_MODELS or "mistral" in model or "mixtral" in model:
        raw, inp, out = await _call_mistral(model, prompt)
    else:
        # fallback to Groq
        raw, inp, out = await _call_groq(model, prompt)

    latency_ms = int((time.time() - start) * 1000)
    logger.info("LLM | model=%s latency=%dms in=%d out=%d", model, latency_ms, inp, out)
    return _parse_response(raw, issue), latency_ms, inp, out
