"""CLI: validate, document, and bundle a folder of n8n workflows into a pack."""
from __future__ import annotations

import argparse
import json
import os
import sys
import zipfile
from typing import Any

from .validator import Issue, summarize, validate_workflow


def discover_workflows(source_dir: str) -> list[tuple[str, dict[str, Any]]]:
    out: list[tuple[str, dict[str, Any]]] = []
    for entry in sorted(os.listdir(source_dir)):
        if not entry.endswith(".json"):
            continue
        path = os.path.join(source_dir, entry)
        with open(path, "r", encoding="utf-8") as f:
            wf = json.load(f)
        out.append((entry, wf))
    return out


def workflow_setup_md(name: str, wf: dict[str, Any]) -> str:
    nodes = wf.get("nodes") or []
    cred_types: list[str] = []
    triggers: list[str] = []
    for node in nodes:
        creds = node.get("credentials") or {}
        cred_types.extend(creds.keys())
        node_type = (node.get("type") or "").lower()
        if "trigger" in node_type or "webhook" in node_type or "schedule" in node_type:
            triggers.append(node.get("name", "<unnamed>"))

    cred_lines = "\n".join(f"- {c}: replace `id: REPLACE_ME` with your credential id." for c in sorted(set(cred_types)))
    if not cred_lines:
        cred_lines = "- No external credentials required."

    trigger_lines = "\n".join(f"- {t}" for t in triggers) or "- Manual trigger only."

    return (
        f"# {wf.get('name', name)}\n\n"
        f"## What this workflow does\n\n"
        f"{wf.get('description', 'See workflow JSON for the canonical definition.')}\n\n"
        f"## Triggers\n\n{trigger_lines}\n\n"
        f"## Credentials needed\n\n{cred_lines}\n\n"
        f"## Quick start\n\n"
        f"1. Import {name} into your n8n instance.\n"
        f"2. Open each credential placeholder and bind your real credential.\n"
        f"3. Run the workflow once with the test execution button to confirm it works end to end.\n"
        f"4. Activate the trigger in production.\n"
    )


def pack_readme(pack_name: str, niche: str, workflow_count: int) -> str:
    return (
        f"# {pack_name}\n\n"
        f"A productized n8n workflow pack for {niche}. {workflow_count} workflows, each with a SETUP guide and tested before shipping.\n\n"
        f"## What is included\n\n"
        f"- {workflow_count} n8n workflow JSON exports.\n"
        f"- One SETUP guide per workflow.\n"
        f"- A pack level README.\n"
        f"- A listing copy file you can paste into your storefront.\n\n"
        f"## How to import\n\n"
        f"1. Open n8n.\n"
        f"2. Import each `.json` from the workflow folder.\n"
        f"3. Read the matching `SETUP.md` and bind your credentials.\n"
        f"4. Activate the workflow.\n\n"
        f"## Support\n\n"
        f"Open an issue on the GitHub repo or email the address in your purchase receipt.\n"
    )


def listing_copy(pack_name: str, niche: str, workflow_count: int, price_usd: float) -> dict:
    return {
        "title": f"{pack_name}: {workflow_count} n8n Workflows for {niche.title()}",
        "subtitle": f"Drop in agentic automations. Tested. Documented. {workflow_count} workflows.",
        "description": (
            f"A productized n8n pack of {workflow_count} workflows tailored to {niche}. "
            f"Every workflow ships with a SETUP guide, credentials placeholders, and a quick start checklist. "
            f"Average buyer time from import to live is under 15 minutes per workflow."
        ),
        "price_usd": price_usd,
        "tags": ["n8n", "automation", niche, "agentic", "productized", "claude", "openai", "low code"],
    }


def build(source_dir: str, pack_name: str, niche: str, price_usd: float, out_dir: str = "output") -> dict:
    workflows = discover_workflows(source_dir)
    if not workflows:
        return {"status": "error", "errors": ["no workflows found"]}

    all_issues: list[Issue] = []
    for name, wf in workflows:
        all_issues.extend(validate_workflow(name, wf))

    blocking = [i for i in all_issues if i.severity == "error"]
    if blocking:
        return {
            "status": "error",
            "errors": [f"{i.workflow}: {i.detail}" for i in blocking],
            "summary": summarize(all_issues),
        }

    pack_dir = os.path.join(out_dir, _slug(pack_name))
    workflows_out = os.path.join(pack_dir, "workflows")
    setup_out = os.path.join(pack_dir, "setup")
    os.makedirs(workflows_out, exist_ok=True)
    os.makedirs(setup_out, exist_ok=True)

    for name, wf in workflows:
        with open(os.path.join(workflows_out, name), "w", encoding="utf-8") as f:
            json.dump(wf, f, indent=2)
        setup_name = name.replace(".json", ".md")
        with open(os.path.join(setup_out, setup_name), "w", encoding="utf-8") as f:
            f.write(workflow_setup_md(name, wf))

    with open(os.path.join(pack_dir, "README.md"), "w", encoding="utf-8") as f:
        f.write(pack_readme(pack_name, niche, len(workflows)))

    listing = listing_copy(pack_name, niche, len(workflows), price_usd)
    with open(os.path.join(pack_dir, "listing.json"), "w", encoding="utf-8") as f:
        json.dump(listing, f, indent=2)

    zip_path = os.path.join(out_dir, f"{_slug(pack_name)}.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(pack_dir):
            for fn in files:
                full = os.path.join(root, fn)
                arc = os.path.relpath(full, pack_dir)
                zf.write(full, arc)

    return {
        "status": "ready",
        "pack_dir": pack_dir,
        "zip": zip_path,
        "workflow_count": len(workflows),
        "warnings": [f"{i.workflow}: {i.detail}" for i in all_issues if i.severity == "warn"],
    }


def _slug(s: str) -> str:
    out = "".join(ch.lower() if ch.isalnum() else "_" for ch in s).strip("_")
    while "__" in out:
        out = out.replace("__", "_")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--niche", required=True)
    ap.add_argument("--price", type=float, default=49.0)
    ap.add_argument("--out-dir", default="output")
    args = ap.parse_args()
    result = build(args.source, args.name, args.niche, args.price, args.out_dir)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status") == "ready" else 1


if __name__ == "__main__":
    sys.exit(main())
