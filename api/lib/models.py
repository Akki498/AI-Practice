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
    template: str
    custom_template_yaml: Optional[str] = None
    llm_provider: Optional[str] = None


class TestCase(BaseModel):
    id: str
    title: str
    type: str
    priority: str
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
    format: str
    issue_id: str
