import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from api.lib.models import GenerateRequest, GenerateResponse, ExportRequest
from api.lib.jira_client import fetch_issue
from api.lib.llm_client import generate_test_cases
from api.lib.template_loader import load_template
from api.lib.exporter import export_markdown, export_csv

logger = logging.getLogger(__name__)
router = APIRouter(tags=["testcases"])


@router.post("/generate", response_model=GenerateResponse)
async def api_generate(req: GenerateRequest):
    try:
        issue = await fetch_issue(req.credentials, req.issue_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        template_yaml = load_template(req.template, req.custom_template_yaml)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        test_cases, latency_ms, inp, out = await generate_test_cases(issue, template_yaml, req.llm_provider)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception("LLM generation failed")
        raise HTTPException(status_code=500, detail=f"LLM error: {str(e)}")

    return GenerateResponse(issue=issue, test_cases=test_cases, latency_ms=latency_ms, input_tokens=inp, output_tokens=out)


@router.post("/export")
async def api_export(req: ExportRequest):
    fmt = req.format.lower()
    if fmt == "md":
        return Response(
            content=export_markdown(req.test_cases, req.issue_id),
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="test-cases-{req.issue_id}.md"'},
        )
    elif fmt == "csv":
        return Response(
            content=export_csv(req.test_cases, req.issue_id),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="test-cases-{req.issue_id}.csv"'},
        )
    raise HTTPException(status_code=400, detail="format must be 'md' or 'csv'")
