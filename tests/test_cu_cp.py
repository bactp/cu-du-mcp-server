from cu_du_mcp.tools import cu_cp
from unittest.mock import patch


def test_cu_cp_ok():
    r = cu_cp.handle_cu_cp({"foo": "bar"})
    assert r["status"] == "ok"


def test_extract_ips_and_find_edge_repos_and_update():
    with patch('cu_du_mcp.tools.cu_cp.go') as mock_go:
        mock_go.extract_ips.return_value = {"n2": "192.168.8.66/24"}
        mock_go.find_edge_repos.return_value = ["http://example/edge.git"]
        mock_go.delete_nfdeployment.return_value = {"status": "ok"}
        mock_go.update_nad_master.return_value = {"status": "ok"}

        ips = cu_cp.extract_ips('/tmp/repo')
        assert ips.get('n2') == "192.168.8.66/24"

        repos = cu_cp.find_edge_repos()
        assert repos == ["http://example/edge.git"]

        res = cu_cp.delete_nfdeployment('du-edge')
        assert res.get('status') == 'ok'

        res2 = cu_cp.update_nad_master('/tmp/nad.yaml', 'new-master')
        assert res2.get('status') == 'ok'
