from fastapi import APIRouter, HTTPException
from app.models import JiraCredentials, FetchIssueRequest, ParsedIssue
from app.jira_client import test_connection, fetch_issue

router = APIRouter(tags=["jira"])


@router.post("/test-connection")
async def api_test_connection(creds: JiraCredentials):
    result = await test_connection(creds)
    if not result["success"]:
        raise HTTPException(status_code=401, detail=result["error"])
    return result


@router.post("/fetch-issue", response_model=ParsedIssue)
async def api_fetch_issue(req: FetchIssueRequest):
    try:
        issue = await fetch_issue(req.credentials, req.issue_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return issue
