import os
import sys
from unittest.mock import patch

# ensure src is importable regardless of cwd
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from cu_du_mcp.tools import argo, shared


def test_argo_list_apps_calls_go():
    with patch("cu_du_mcp.tools.argo.go") as mock_go:
        mock_go.list_argo_apps.return_value = [{"name": "app1"}]
        res = argo.list_argo_apps()
        assert res == [{"name": "app1"}]
        mock_go.list_argo_apps.assert_called_once()


def test_argo_create_and_push_calls_go():
    with patch("cu_du_mcp.tools.argo.go") as mock_go:
        mock_go.create_and_push_argo_app.return_value = {"status": "argo-app-created"}
        res = argo.create_and_push_argo_app(
            "user", "repo", "manifests", "https://example/repo.git", "https://example/target.git"
        )
        assert res.get("status") == "argo-app-created"
        mock_go.create_and_push_argo_app.assert_called_once()


def test_argo_trigger_sync_calls_go():
    with patch("cu_du_mcp.tools.argo.go") as mock_go:
        mock_go.trigger_argo_sync.return_value = {"status": "sync"}
        res = argo.trigger_argo_sync("edge")
        assert res.get("status") == "sync"
        mock_go.trigger_argo_sync.assert_called_once_with("edge")


def test_shared_commit_and_push_calls_go():
    with patch("cu_du_mcp.tools.shared.go") as mock_go:
        mock_go.commit_and_push.return_value = {"status": "pushed"}
        res = shared.commit_and_push("/tmp/repo", "main", "http://example/repo.git", "msg")
        assert res.get("status") == "pushed"
        mock_go.commit_and_push.assert_called_once_with("/tmp/repo", "main", "http://example/repo.git", "msg")


def test_shared_stubs_return_expected_values():
    assert shared.git_init("/tmp/repo") is True
    assert shared.cluster_get_client() is None
    assert shared.get_workload_cluster_client("edge") is None
