import os, json, time, logging, asyncio
import anthropic
import httpx
from api.lib.models import ParsedIssue, TestCase

logger = logging.getLogger(__name__)

DEFAULT_MODEL       = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
DEFAULT_OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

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
- P0 = critical path, P1 = important, P2 = nice-to-have.
"""


def _build_prompt(issue: ParsedIssue, template_yaml: str) -> str:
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


def _parse(raw: str, issue: ParsedIssue) -> list[TestCase]:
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


async def _call_anthropic(model: str, prompt: str) -> tuple[str, int, int]:
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    msg = client.messages.create(
        model=model, max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text, msg.usage.input_tokens, msg.usage.output_tokens


async def _call_openai(model: str, prompt: str) -> tuple[str, int, int]:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise ValueError("OpenAI API key not configured. Add OPENAI_API_KEY to your environment variables.")
    for attempt in range(3):
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json={"model": model, "max_tokens": 4096,
                      "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                   {"role": "user", "content": prompt}]},
            )
        if resp.status_code == 429:
            await asyncio.sleep(2 ** attempt)
            continue
        resp.raise_for_status()
        d = resp.json()
        u = d.get("usage", {})
        return d["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    raise ValueError("OpenAI rate limit (429). Wait a moment or switch to a Claude model.")


async def _call_groq(model: str, prompt: str) -> tuple[str, int, int]:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise ValueError("Groq API key not configured. Add GROQ_API_KEY to your environment variables.")
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "max_tokens": 4096,
                  "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                {"role": "user", "content": prompt}]},
        )
    resp.raise_for_status()
    d = resp.json()
    u = d.get("usage", {})
    return d["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)


async def generate_test_cases(
    issue: ParsedIssue, template_yaml: str, llm_provider: str | None = None
) -> tuple[list[TestCase], int, int, int]:
    model = llm_provider or DEFAULT_MODEL
    prompt = _build_prompt(issue, template_yaml)
    start = time.time()

    if model in ANTHROPIC_MODELS or model.startswith("claude"):
        raw, inp, out = await _call_anthropic(model, prompt)
    elif model in OPENAI_MODELS or model.startswith("gpt"):
        raw, inp, out = await _call_openai(DEFAULT_OPENAI_MODEL, prompt)
    elif model in GROQ_MODELS or "llama" in model or "mixtral" in model:
        raw, inp, out = await _call_groq(model, prompt)
    else:
        raw, inp, out = await _call_anthropic(model, prompt)

    latency_ms = int((time.time() - start) * 1000)
    logger.info("LLM | model=%s latency=%dms in=%d out=%d", model, latency_ms, inp, out)
    return _parse(raw, issue), latency_ms, inp, out
