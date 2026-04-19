import csv
import io
from app.models import TestCase
from typing import List


def export_markdown(test_cases: List[TestCase], issue_id: str) -> str:
    lines = [f"# Test Cases for {issue_id}\n"]
    for tc in test_cases:
        lines.append(f"## {tc.id}: {tc.title}\n")
        lines.append(f"- **Type:** {tc.type}")
        lines.append(f"- **Priority:** {tc.priority}")
        lines.append(f"- **Linked Issue:** {tc.linked_jira_id}")
        lines.append(f"- **Preconditions:** {tc.preconditions}")
        lines.append(f"- **Test Data:** {tc.test_data}")
        lines.append("\n**Steps:**")
        for i, step in enumerate(tc.steps, 1):
            lines.append(f"{i}. {step}")
        lines.append(f"\n**Expected Result:** {tc.expected_result}\n")
        lines.append("---\n")
    return "\n".join(lines)


def export_csv(test_cases: List[TestCase], issue_id: str) -> str:
    output = io.StringIO()
    fieldnames = ["id", "title", "type", "priority", "preconditions", "steps", "test_data", "expected_result", "linked_jira_id"]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for tc in test_cases:
        writer.writerow({
            "id": tc.id,
            "title": tc.title,
            "type": tc.type,
            "priority": tc.priority,
            "preconditions": tc.preconditions,
            "steps": " | ".join(tc.steps),
            "test_data": tc.test_data,
            "expected_result": tc.expected_result,
            "linked_jira_id": tc.linked_jira_id,
        })
    return output.getvalue()


def export_tsv(test_cases: List[TestCase]) -> str:
    output = io.StringIO()
    fieldnames = ["id", "title", "type", "priority", "preconditions", "steps", "test_data", "expected_result", "linked_jira_id"]
    writer = csv.DictWriter(output, fieldnames=fieldnames, delimiter="\t")
    writer.writeheader()
    for tc in test_cases:
        writer.writerow({
            "id": tc.id,
            "title": tc.title,
            "type": tc.type,
            "priority": tc.priority,
            "preconditions": tc.preconditions,
            "steps": " | ".join(tc.steps),
            "test_data": tc.test_data,
            "expected_result": tc.expected_result,
            "linked_jira_id": tc.linked_jira_id,
        })
    return output.getvalue()
