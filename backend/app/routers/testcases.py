import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from app.models import GenerateRequest, GenerateResponse, ExportRequest
from app.jira_client import fetch_issue
from app.llm_client import generate_test_cases
from app.template_loader import load_template
from app.exporter import export_markdown, export_csv

logger = logging.getLogger(__name__)
router = APIRouter(tags=["testcases"])


@router.post("/generate", response_model=GenerateResponse)
async def api_generate(req: GenerateRequest):
    # 1. Fetch issue
    try:
        issue = await fetch_issue(req.credentials, req.issue_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 2. Load template
    try:
        template_yaml = load_template(req.template, req.custom_template_yaml)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 3. Generate test cases
    try:
        test_cases, latency_ms, input_tokens, output_tokens = await generate_test_cases(issue, template_yaml, req.llm_provider)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception("LLM generation failed")
        raise HTTPException(status_code=500, detail=f"LLM error: {str(e)}")

    return GenerateResponse(
        issue=issue,
        test_cases=test_cases,
        latency_ms=latency_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )


@router.post("/export")
async def api_export(req: ExportRequest):
    fmt = req.format.lower()
    if fmt == "md":
        content = export_markdown(req.test_cases, req.issue_id)
        return Response(
            content=content,
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="test-cases-{req.issue_id}.md"'},
        )
    elif fmt == "csv":
        content = export_csv(req.test_cases, req.issue_id)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="test-cases-{req.issue_id}.csv"'},
        )
    else:
        raise HTTPException(status_code=400, detail="format must be 'md' or 'csv'")
