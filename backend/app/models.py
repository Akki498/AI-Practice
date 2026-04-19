from pydantic import BaseModel
from typing import List, Optional


class JiraCredentials(BaseModel):
    base_url: str
    email: str
    api_token: str


class FetchIssueRequest(BaseModel):
    credentials: JiraCredentials
    issue_id: str


class ParsedIssue(BaseModel):
    id: str
    summary: str
    description: str
    acceptance_criteria: str
    issue_type: str
    priority: str
    components: List[str]


class GenerateRequest(BaseModel):
    credentials: JiraCredentials
    issue_id: str
    template: str  # functional | regression | smoke | edge | security | custom
    custom_template_yaml: Optional[str] = None
    llm_provider: Optional[str] = None  # e.g. claude-sonnet-4-5, gpt-4o, llama-3.3-70b-versatile


class TestCase(BaseModel):
    id: str
    title: str
    type: str  # Positive | Negative | Edge | Boundary | Security
    priority: str  # P0 | P1 | P2
    preconditions: str
    steps: List[str]
    test_data: str
    expected_result: str
    linked_jira_id: str


class GenerateResponse(BaseModel):
    issue: ParsedIssue
    test_cases: List[TestCase]
    latency_ms: int
    input_tokens: int
    output_tokens: int


class ExportRequest(BaseModel):
    test_cases: List[TestCase]
    format: str  # md | csv
    issue_id: str
