from cu_du_mcp.tools import du_cuup
from unittest.mock import patch


def test_validate_du_config():
    assert du_cuup.validate_du_config({"name": "edge"}) == []
    issues = du_cuup.validate_du_config({"repo": ""})
    assert "missing name" in issues or "repo empty" in issues


def test_handle_du_cuup_flow():
    cluster = {"name": "edge", "repo": "http://example/edge.git"}
    nf_reconfig = {"spec": {"interfaces": [{"name": "n2", "ipv4": {"address": "192.0.2.5/24"}}]}}
    payload = {"cluster": cluster, "nf_reconfig": nf_reconfig}

    with patch('cu_du_mcp.tools.du_cuup.find_du_manifests') as mock_scan, \
         patch('cu_du_mcp.tools.du_cuup.apply_nfdeployment') as mock_apply, \
         patch('cu_du_mcp.tools.du_cuup.commit_and_push_changes') as mock_commit, \
         patch('cu_du_mcp.tools.du_cuup.trigger_cluster_sync') as mock_sync:

        mock_scan.return_value = {"tmpDir": "/tmp/repo", "files": ["/tmp/repo/nf.yaml"]}
        mock_apply.return_value = {"status": "applied", "path": "/tmp/repo/nf.yaml"}
        mock_commit.return_value = {"status": "pushed"}
        mock_sync.return_value = {"status": "sync"}

        res = du_cuup.handle_du_cuup(payload)
        assert res["status"] in ("ok", "partial")
        assert any(d.get("status") == "updated" for d in res.get("details", []))


def test_update_nad_for_du_calls_go():
    with patch('cu_du_mcp.tools.du_cuup.go') as mock_go:
        mock_go.update_nad_master.return_value = {"status": "ok"}
        r = du_cuup.update_nad_for_du('/tmp/nad.yaml', 'new-master')
        assert r.get('status') == 'ok'
