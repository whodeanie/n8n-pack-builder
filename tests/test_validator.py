import json
import os
import tempfile

from scripts.validator import validate_workflow, summarize
from scripts.build_pack import build


def _wf(name="Demo", nodes=None, **extra):
    return {"name": name, "nodes": nodes or [{"name": "Manual", "type": "n8n-nodes-base.manualTrigger", "parameters": {}}], **extra}


def test_validator_passes_clean_workflow():
    issues = validate_workflow("ok.json", _wf())
    assert summarize(issues) == {"error": 0, "warn": 0, "info": 0}


def test_validator_flags_missing_nodes():
    issues = validate_workflow("bad.json", {"name": "Empty"})
    assert summarize(issues)["error"] >= 1


def test_validator_flags_real_credentials():
    wf = _wf(nodes=[{"name": "HubSpot", "type": "n8n-nodes-base.hubspot", "credentials": {"hubspotApi": {"id": "ZXJlYWxsaXZldG9rZW4="}}}])
    issues = validate_workflow("creds.json", wf)
    assert any("non placeholder" in i.detail for i in issues)


def test_validator_accepts_placeholder_credentials():
    wf = _wf(nodes=[{"name": "HubSpot", "type": "n8n-nodes-base.hubspot", "credentials": {"hubspotApi": {"id": "REPLACE_ME"}}}])
    issues = validate_workflow("ok-creds.json", wf)
    assert all(i.severity != "error" for i in issues)


def test_validator_warns_on_webhook_without_path():
    wf = _wf(nodes=[{"name": "Hook", "type": "n8n-nodes-base.webhook", "parameters": {}}])
    issues = validate_workflow("hook.json", wf)
    assert any("webhook" in i.detail for i in issues)


def test_validator_blocks_localhost_http():
    wf = _wf(nodes=[{"name": "HTTP", "type": "n8n-nodes-base.httpRequest", "parameters": {"url": "http://localhost:8080/api"}}])
    issues = validate_workflow("local.json", wf)
    assert any("private IP" in i.detail or "localhost" in i.detail for i in issues)


def test_build_creates_pack_zip(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    wf_path = src / "lead.json"
    wf_path.write_text(json.dumps(_wf(name="Lead Flow")))
    out = tmp_path / "out"
    result = build(str(src), "Lead Pack", "real estate", 49.0, str(out))
    assert result["status"] == "ready"
    assert os.path.exists(result["zip"])
    assert result["workflow_count"] == 1


def test_build_blocks_on_real_credentials(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    bad = _wf(nodes=[{"name": "X", "type": "n8n-nodes-base.hubspot", "credentials": {"hubspotApi": {"id": "live-real-id"}}}])
    (src / "bad.json").write_text(json.dumps(bad))
    result = build(str(src), "Bad Pack", "ops", 49.0, str(tmp_path / "out"))
    assert result["status"] == "error"
    assert any("non placeholder" in e for e in result["errors"])
