"""DU/CUUP handler tools and helpers."""
try:
    from fastmcp import tool
except Exception:
    def tool(*args, **kwargs):
        def _f(f):
            return f
        return _f

from ..utils.go_runner import GoHelper
from . import cu_cp, shared, argo

go = GoHelper()

@tool()
def find_du_manifests(repo_url: str, cluster_info: dict) -> dict:
    """Scan a repo for DU-related manifests (NFDeployment/NAD)."""
    return go.check_repo(repo_url, cluster_info, kind="NFDeployment")

@tool()
def update_nad_for_du(file_path: str, new_master: str) -> dict:
    """Update the NAD master (wraps Go helper)."""
    return go.update_nad_master(file_path, new_master)

@tool()
def apply_nfdeployment(tmp_dir: str, manifest_path: str, ip_map: dict = None) -> dict:
    """Apply changes to an NFDeployment manifest (e.g., update IPs).

    This delegates to cu_cp.nf_update_nfdeployment_ips when ip_map is provided.
    """
    if ip_map:
        cu_cp.nf_update_nfdeployment_ips(manifest_path, ip_map)
    return {"status": "applied", "path": manifest_path}

@tool()
def validate_du_config(config: dict) -> list:
    """Perform basic validation on a DU/CUUP config; return list of issues (empty if ok)."""
    issues = []
    if not isinstance(config, dict):
        issues.append("config must be a dict")
        return issues
    # Example checks
    if "name" not in config:
        issues.append("missing name")
    if "repo" in config and not config["repo"]:
        issues.append("repo empty")
    return issues

@tool()
def commit_and_push_changes(tmp_dir: str, branch: str, repo: str, msg: str) -> dict:
    """Commit & push wrapper using shared helpers."""
    return shared.commit_and_push(tmp_dir, branch, repo, msg)

@tool()
def trigger_cluster_sync(cluster_name: str) -> dict:
    """Trigger Argo sync for the given cluster."""
    try:
        return argo.trigger_argo_sync(cluster_name)
    except Exception:
        return {"status": "sync-failed"}

@tool()
def rollback_or_cleanup(tmp_dir: str, repo: str, rollback_info: dict = None) -> dict:
    """Simple rollback/cleanup placeholder."""
    # Placeholder: real impl could revert commits or delete temp dirs
    return {"status": "cleaned", "tmp_dir": tmp_dir}

@tool()
def report_status(nf: str, cluster: str, result: dict) -> None:
    """Emit or persist standardized status for an NF operation (placeholder)."""
    # For now, just return the dict so tests can inspect
    return {"nf": nf, "cluster": cluster, "result": result}

@tool()
def handle_du_cuup(payload: dict) -> dict:
    """Orchestrator for DU/CUUP changes.

    Expected payload keys: cluster (dict), nf_reconfig (dict)
    """
    res = {"status": "pending", "details": []}

    cluster = payload.get("cluster") or {}
    nf_reconfig = payload.get("nf_reconfig") or {}

    # Validate
    issues = validate_du_config(cluster)
    if issues:
        res["status"] = "error"
        res["errors"] = issues
        return res

    repo = cluster.get("repo")

    try:
        # 1. Find manifests
        scan = find_du_manifests(repo, cluster)
        tmp_dir = scan.get("tmpDir") if isinstance(scan, dict) else None
        files = scan.get("files", []) if isinstance(scan, dict) else []

        # 2. Update NADs if interfaces provided
        interfaces = nf_reconfig.get("spec", {}).get("interfaces", [])
        if interfaces:
            # map by name -> ip
            ip_map = {i.get("name"): i.get("ipv4", {}).get("address") for i in interfaces}
            for f in files:
                try:
                    apply_nfdeployment(tmp_dir, f, ip_map)
                    res["details"].append({"file": f, "status": "updated"})
                except Exception as e:
                    res.setdefault("errors", []).append(str(e))

        # 3. Commit & push
        try:
            commit_and_push_changes(tmp_dir or "", "main", repo, "DU/CUUP updates")
            res.setdefault("details", []).append({"commit": "pushed"})
        except Exception as e:
            res.setdefault("errors", []).append(f"commit failed: {e}")

        # 4. Trigger sync
        trigger_cluster_sync(cluster.get("name"))

        res["status"] = "ok" if not res.get("errors") else "partial"
    except Exception as e:
        res["status"] = "error"
        res.setdefault("errors", []).append(str(e))

    return res
