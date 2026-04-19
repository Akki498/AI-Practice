import httpx
import re
from api.lib.models import JiraCredentials, ParsedIssue


def _extract_text(node) -> str:
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        node_type = node.get("type", "")
        if node_type == "text":
            return node.get("text", "")
        children = node.get("content", [])
        parts = [_extract_text(c) for c in children]
        sep = "\n" if node_type in ("paragraph", "bulletList", "orderedList", "listItem", "heading") else ""
        return sep.join(p for p in parts if p)
    if isinstance(node, list):
        return "\n".join(_extract_text(n) for n in node)
    return ""


def _extract_acceptance_criteria(description_raw, fields: dict) -> str:
    for key, val in fields.items():
        if isinstance(val, str) and "acceptance" in key.lower():
            return val
        if isinstance(val, dict) and "acceptance" in key.lower():
            return _extract_text(val)
    text = description_raw or ""
    for pat in [r"(?i)acceptance criteria[:\s]*(.*?)(?=\n#{1,3}\s|\Z)", r"(?i)ac[:\s]*(.*?)(?=\n#{1,3}\s|\Z)"]:
        m = re.search(pat, text, re.DOTALL)
        if m:
            return m.group(1).strip()
    return ""


async def test_connection(creds: JiraCredentials) -> dict:
    url = f"{creds.base_url.rstrip('/')}/rest/api/3/myself"
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(url, auth=(creds.email, creds.api_token))
    if resp.status_code == 200:
        data = resp.json()
        return {"success": True, "display_name": data.get("displayName", ""), "email": data.get("emailAddress", "")}
    elif resp.status_code == 401:
        return {"success": False, "error": "Authentication failed — check email and API token."}
    elif resp.status_code == 403:
        return {"success": False, "error": "Forbidden — your account may lack API access."}
    else:
        return {"success": False, "error": f"Unexpected response: {resp.status_code}"}


async def fetch_issue(creds: JiraCredentials, issue_id: str) -> ParsedIssue:
    url = f"{creds.base_url.rstrip('/')}/rest/api/3/issue/{issue_id}"
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            url,
            auth=(creds.email, creds.api_token),
            params={"fields": "summary,description,issuetype,priority,components,customfield_10016,customfield_10014"},
        )
    if resp.status_code == 401:
        raise ValueError("Authentication failed — check your Jira credentials.")
    if resp.status_code == 404:
        raise ValueError(f"Issue '{issue_id}' not found.")
    if resp.status_code != 200:
        raise ValueError(f"Jira API error {resp.status_code}: {resp.text[:200]}")

    data = resp.json()
    fields = data.get("fields", {})
    description_node = fields.get("description")
    description_text = _extract_text(description_node) if description_node else ""
    if not description_text.strip():
        raise ValueError(f"Issue '{issue_id}' has no description.")

    return ParsedIssue(
        id=issue_id,
        summary=fields.get("summary", ""),
        description=description_text,
        acceptance_criteria=_extract_acceptance_criteria(description_text, fields),
        issue_type=(fields.get("issuetype") or {}).get("name", "Story"),
        priority=(fields.get("priority") or {}).get("name", "Medium"),
        components=[c.get("name", "") for c in (fields.get("components") or [])],
    )
