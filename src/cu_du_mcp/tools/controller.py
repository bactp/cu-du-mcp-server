"""Controller module has been removed.

Orchestration is now the responsibility of agents and tool-level primitives
(`cu_cp`, `du_cuup`, `discovery`, etc.).
Importing this module will raise ImportError to avoid accidental usage.
"""

raise ImportError("controller module has been removed. Use primitives in `cu_cp`, `du_cuup`, `discovery` instead.")
try:
    from fastmcp import tool
except Exception:
    def tool(*args, **kwargs):
        def _f(f):
            return f
        return _f

from ..utils.go_runner import GoHelper
from . import cu_cp, du_cuup, argo, discovery, shared

go = GoHelper()

@tool()
def handle_target_cluster_pkg_nf(cluster_info: dict, nf_reconfig: dict) -> dict:
    """Handle the target cluster package: find NFDeployments, update IPs, commit, trigger Argo."""
    result = {"cluster": cluster_info.get("name") or cluster_info.get("Name"), "status": "pending"}

    # 1. Scan repo for NFDeployment manifests
    repo_url = cluster_info.get("repo") or cluster_info.get("Repo")
    if not repo_url:
        result.setdefault("errors", []).append("no repo specified for cluster")
        result["status"] = "error"
        return result

    tmpdir_files = cu_cp.repo_find_nfdeployments(repo_url, cluster_info)
    # cu_cp.repo_find_nfdeployments might return a tuple (tmpDir, files) in real impl
    if isinstance(tmpdir_files, tuple):
        tmp_dir, files = tmpdir_files
    else:
        tmp_dir, files = tmpdir_files.get("tmpDir", ""), tmpdir_files.get("files", [])

    # 2. Update NFDeployment IPs using ip map from nf_reconfig
    ip_map = nf_reconfig.get("spec", {}).get("interfaces", {})
    for f in files:
        try:
            cu_cp.nf_update_nfdeployment_ips(f, ip_map)
        except Exception as e:
            # log and continue
            result.setdefault("errors", []).append(str(e))

    # 3. Commit & push
    try:
        shared.commit_and_push(tmp_dir, "main", cluster_info.get("repo"), "Update interface IPs")
    except Exception as e:
        result.setdefault("errors", []).append(f"commit failed: {e}")

    # 4. Trigger Argo sync
    try:
        argo.trigger_argo_sync(cluster_info.get("name"))
    except Exception:
        pass

    result["status"] = "ok" if not result.get("errors") else "partial"
    return result

@tool()
def handle_dependent_cluster_pkg_nf(nf_reconfig: dict) -> dict:
    """Handle dependent clusters: find matching NADs, update, push, and cleanup."""
    summary = {"clusters": []}
    for cluster in nf_reconfig.get("spec", {}).get("clusterInfo", []) or []:
        # skip target cluster (has NFDeployment key) — in original controller they are separated
        if cluster.get("ConfigRef") in (None, {}, ""):
            continue
        res = {"cluster": cluster.get("name"), "status": "pending"}
        try:
            # find nads in repo
            tmp_dir_files = cu_cp.repo_find_nfdeployments(cluster.get("repo"), cluster)
            if isinstance(tmp_dir_files, tuple):
                tmp_dir, files = tmp_dir_files
            else:
                tmp_dir, files = tmp_dir_files.get("tmpDir", ""), tmp_dir_files.get("files", [])

            nads = cu_cp.repo_find_matching_nads(tmp_dir, nf_reconfig.get("spec", {}).get("interfaces", []))
            for nad in nads:
                # update NAD master or other required changes — placeholder:
                go.update_nad_master(nad, "new-master")

            shared.commit_and_push(tmp_dir, "main", cluster.get("repo"), "Update NAD master")
            res["status"] = "ok"
        except Exception as e:
            res["status"] = "error"
            res["error"] = str(e)
        summary["clusters"].append(res)
    return summary

@tool()
def reconcile(nf_reconfig: dict) -> dict:
    """Top-level reconcile tool: find target cluster, run target and dependent handlers."""
    # Determine target cluster
    target = None
    for c in nf_reconfig.get("spec", {}).get("clusterInfo", []) or []:
        if c.get("NFDeployment"):
            target = c
            break

    result = {"target": None, "dependent": None}

    if target:
        result["target"] = handle_target_cluster_pkg_nf(target, nf_reconfig)
    result["dependent"] = handle_dependent_cluster_pkg_nf(nf_reconfig)

    return result
