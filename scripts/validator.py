"""n8n workflow validator. Catches the failure modes that turn into refunds.

Refusal patterns:
- Missing nodes or empty workflow.
- Real credentials embedded (id values that look real, not placeholders).
- Webhook node without explicit path.
- HTTP node calling a localhost or private IP.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

REQUIRED_TOP_LEVEL = ["name", "nodes"]
PLACEHOLDER_TOKENS = {"REPLACE_ME", "TODO", "XXX", "your-id-here"}
PRIVATE_IP_PATTERN = re.compile(
    r"://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)"
)


@dataclass
class Issue:
    severity: str
    workflow: str
    detail: str


def validate_workflow(name: str, wf: dict[str, Any]) -> list[Issue]:
    issues: list[Issue] = []

    for key in REQUIRED_TOP_LEVEL:
        if key not in wf:
            issues.append(Issue("error", name, f"missing required key {key!r}"))

    nodes = wf.get("nodes") or []
    if not isinstance(nodes, list) or len(nodes) == 0:
        issues.append(Issue("error", name, "no nodes"))
        return issues

    for node in nodes:
        node_name = node.get("name", "<unnamed>")
        creds = node.get("credentials") or {}
        for cred_type, cred_obj in creds.items():
            cred_id = (cred_obj or {}).get("id") if isinstance(cred_obj, dict) else None
            if cred_id and not _looks_placeholder(str(cred_id)):
                issues.append(
                    Issue(
                        "error",
                        name,
                        f"node {node_name!r} has non placeholder credential {cred_type}.id={cred_id!r}",
                    )
                )

        node_type = (node.get("type") or "").lower()
        params = node.get("parameters") or {}

        if "webhook" in node_type:
            path = params.get("path")
            if not path:
                issues.append(Issue("warn", name, f"webhook node {node_name!r} has no explicit path"))

        if "http" in node_type:
            url = params.get("url") or params.get("uri") or ""
            if isinstance(url, str) and PRIVATE_IP_PATTERN.search(url):
                issues.append(
                    Issue(
                        "error",
                        name,
                        f"node {node_name!r} HTTP url points to localhost or private IP: {url!r}",
                    )
                )

    return issues


def _looks_placeholder(s: str) -> bool:
    return any(tok.lower() in s.lower() for tok in PLACEHOLDER_TOKENS)


def summarize(issues: list[Issue]) -> dict[str, int]:
    counts = {"error": 0, "warn": 0, "info": 0}
    for i in issues:
        counts[i.severity] = counts.get(i.severity, 0) + 1
    return counts
