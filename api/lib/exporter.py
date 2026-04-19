import csv, io
from typing import List
from api.lib.models import TestCase


def export_markdown(test_cases: List[TestCase], issue_id: str) -> str:
    lines = [f"# Test Cases for {issue_id}\n"]
    for tc in test_cases:
        lines += [
            f"## {tc.id}: {tc.title}\n",
            f"- **Type:** {tc.type}",
            f"- **Priority:** {tc.priority}",
            f"- **Linked Issue:** {tc.linked_jira_id}",
            f"- **Preconditions:** {tc.preconditions}",
            f"- **Test Data:** {tc.test_data}",
            "\n**Steps:**",
            *[f"{i+1}. {s}" for i, s in enumerate(tc.steps)],
            f"\n**Expected Result:** {tc.expected_result}\n",
            "---\n",
        ]
    return "\n".join(lines)


def export_csv(test_cases: List[TestCase], issue_id: str) -> str:
    out = io.StringIO()
    fields = ["id","title","type","priority","preconditions","steps","test_data","expected_result","linked_jira_id"]
    w = csv.DictWriter(out, fieldnames=fields)
    w.writeheader()
    for tc in test_cases:
        w.writerow({**tc.model_dump(), "steps": " | ".join(tc.steps)})
    return out.getvalue()
