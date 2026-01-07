from cu_du_mcp.utils.go_runner import GoHelper
from pathlib import Path


def test_check_repo_local(tmp_path):
    repo_dir = Path(__file__).parent / "sample_repo"
    go = GoHelper()
    res = go.check_repo(str(repo_dir), cluster_info={}, kind="NFDeployment")
    assert isinstance(res, dict)
    assert "tmpDir" in res
    assert "files" in res
    assert any("nf.yaml" in f for f in res.get("files", []))


def test_find_nads_local():
    repo_dir = Path(__file__).parent / "sample_repo"
    go = GoHelper()
    # call binary directly through our wrapper since there's no dedicated method
    nads = go.find_nads(str(repo_dir), [])
    assert isinstance(nads, list)
    assert any("nad.yaml" in n for n in nads)
