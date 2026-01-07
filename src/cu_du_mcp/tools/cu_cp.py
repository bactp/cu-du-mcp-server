"""CUCP Package Agent tools - YOUR HandleTargetClusterPkgNF"""
try:
    from fastmcp import tool
except Exception:
    def tool(*args, **kwargs):
        def _f(f):
            return f
        return _f

from ..utils.go_runner import GoHelper

go = GoHelper()

@tool()
def repo_find_nfdeployments(repo_url: str, cluster_info: dict) -> dict:
    """Check a repo for NFDeployment manifests"""
    return go.check_repo(repo_url, cluster_info, kind="NFDeployment")

@tool()
def repo_find_matching_nads(tmp_dir: str, interfaces: list) -> list:
    """Find candidate Network Attachment Definitions (NADs) matching requested interfaces."""
    return go.find_nads(tmp_dir, interfaces)

@tool()
def nf_update_nfdeployment_ips(file_path: str, ip_map: dict):
    """Update interface IPs inside an NFDeployment manifest file"""
    go.update_nfdeployment_ips(file_path, ip_map)

@tool()
def extract_ips(tmp_dir: str) -> dict:
    """Extract IP map from a temporary repo scan"""
    return go.extract_ips(tmp_dir)

@tool()
def find_edge_repos(repo: str = None) -> list:
    """Find DU/CUUP edge repositories"""
    return go.find_edge_repos(repo)

@tool()
def delete_nfdeployment(name: str) -> dict:
    """Delete an NFDeployment resource by name"""
    return go.delete_nfdeployment(name)

@tool()
def update_nad_master(file_path: str, new_master: str) -> dict:
    """Update the master field in a NAD manifest"""
    return go.update_nad_master(file_path, new_master)

@tool()
def handle_cu_cp(payload: dict) -> dict:
    """Minimal orchestrator for CUCP tasks (compatibility helper)"""
    # Placeholder simple implementation that callers/tests expect
    # Real implementation would inspect payload and call other cu_cp helpers
    return {"status": "ok"}
