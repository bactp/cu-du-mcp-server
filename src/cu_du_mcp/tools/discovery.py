"""Discovery tools for CU-DU Assoc Agent"""
try:
    from fastmcp import tool
except Exception:
    def tool(*args, **kwargs):
        def _f(f):
            return f
        return _f

from ..utils.go_runner import GoHelper
import yaml
import subprocess
import json
import os

@tool()
def discover_cu_du_topology(source_cluster: str, target_cluster: str, repo_base: str = None) -> dict:
    """Phase 1: Autonomously discover topology [image:129]"""
    go = GoHelper()
    
    # 1. Nephio clusters
    clusters = yaml.safe_load(subprocess.check_output([
        "kubectl", "get", "clusters.nephio.org", "-ojson"
    ]))
    
    # 2. Source CUCP repo
    # Allow a configurable repo base (env var or parameter) and accept full URLs.
    repo_base = repo_base or os.environ.get("CU_DU_GITEA_BASE") or os.environ.get("GITEA_BASE_URL") or "http://gitea/nephio"

    def _make_repo(name_or_url: str) -> str:
        if not name_or_url:
            return ""
        if name_or_url.startswith("http://") or name_or_url.startswith("https://"):
            return name_or_url
        base = repo_base.rstrip('/')
        return f"{base}/{name_or_url}.git"

    # 2a. Try to find repo URLs from Repository CRs in the management cluster
    repo_map = {}
    try:
        repos = yaml.safe_load(subprocess.check_output(["kubectl", "get", "repositories", "-ojson"]))
        for item in repos.get("items", []) if isinstance(repos, dict) else []:
            meta = item.get("metadata", {}) or {}
            spec = item.get("spec", {}) or {}
            labels = meta.get("labels", {}) or {}
            name = meta.get("name")

            # Candidate cluster identifiers for this repository
            cluster_names = set()
            if labels.get("cluster"):
                cluster_names.add(labels.get("cluster"))
            if spec.get("cluster"):
                cluster_names.add(spec.get("cluster"))
            if spec.get("clusterName"):
                cluster_names.add(spec.get("clusterName"))
            if name:
                cluster_names.add(name)

            # Candidate URL fields
            url = spec.get("url") or spec.get("repo") or spec.get("address") or item.get("status", {}).get("url")
            if not url:
                continue

            # Map cluster identifiers to the found URL
            for cn in cluster_names:
                if cn:
                    repo_map[cn] = url
    except Exception:
        repo_map = {}

    # Prefer repo_map entries when they exist, otherwise fall back to constructed URL
    source_repo = repo_map.get(source_cluster) or _make_repo(source_cluster)
    cu_cp_scan = go.check_repo(source_repo, kind="NFDeployment") if source_repo else {}

    # 3. Extract current IPs
    current_ips = go.extract_ips(cu_cp_scan.get("tmpDir", ""))

    # 4. Target repo
    target_repo = repo_map.get(target_cluster) or _make_repo(target_cluster)

    # 5. Edge repos (DU/CUUP)
    # Optionally pass repo_base to help discovery if needed
    edge_repos = go.find_edge_repos()
    
    return {
        "source_cluster": source_cluster,
        "target_cluster": target_cluster,
        "source_repo": source_repo,
        "target_repo": target_repo,
        "cu_cp_manifests": cu_cp_scan.get("files", []),
        "current_ips": current_ips,
        "edge_repos": edge_repos,
        "repo_map": repo_map
    }

def generate_cluster_info(topology: dict) -> list:
    """Generate `spec.clusterInfo` from discovered topology.

    - Includes a source CUCP entry and best-effort dependent cluster entries
    - Uses `repo_map`, `edge_repos` and `source/target` fields in topology
    """
    ci = []
    src = topology.get("source_cluster")
    if src:
        ci.append({
            "name": src,
            "repo": topology.get("source_repo"),
            "clusterType": "CUCP",
            "nfDeployment": None,  # best-effort: could be filled from manifests later
            "targetCluster": {
                "name": topology.get("target_cluster"),
                "repo": topology.get("target_repo")
            }
        })

    # Add repo_map-derived clusters (dependents)
    repo_map = topology.get("repo_map") or {}
    for name, repo in repo_map.items():
        if name == src or name == topology.get("target_cluster"):
            continue
        ci.append({
            "name": name,
            "repo": repo,
            "clusterType": "DU",
            "configRef": None
        })

    # Add edge_repos if they contain cluster names or repo URLs
    for repo in (topology.get("edge_repos") or []):
        name = None
        if isinstance(repo, str):
            parts = repo.rstrip('/').split('/')
            last = parts[-1]
            name = last[:-4] if last.endswith('.git') else last
        if name and name != src and name not in [c.get("name") for c in ci]:
            ci.append({"name": name, "repo": repo, "clusterType": "DU", "configRef": None})

    return ci


def generate_interfaces(current_ips: dict, source_cluster: str = "source", default_ns: str = "oai-ran-cucp") -> list:
    """Generate `spec.interfaces` list from current IP map.

    current_ips may be of the form:
      {"n2": "192.168.8.66/24", "f1c": {"address": "192.168.10.88/24", "gateway": "192.168.10.1"}}
    """
    out = []
    for if_name, val in (current_ips or {}).items():
        if isinstance(val, str):
            addr = val
            gw = None
        else:
            addr = val.get("address") or val.get("ipv4")
            gw = val.get("gateway")
        out.append({
            "name": if_name,
            "hostInterface": None,
            "nameNad": f"{source_cluster}-{if_name}",
            "namespaceNad": default_ns,
            "ipv4": {"address": addr, "gateway": gw} if addr else {}
        })
    return out


@tool()
def planning(topology: dict, output: str = "cr") -> dict:
    """Phase 1: Generate NFReconfig CR spec

    output: "cr" (default) returns full CR-shaped dict
            "spec" returns only the `spec` dict
            "both" returns {"cr": <cr>, "spec": <spec>}
    """
    # Auto-generate YOUR NFReconfig structure
    source_cluster = topology.get("source_cluster")
    interfaces = generate_interfaces(topology.get("current_ips", {}), source_cluster if source_cluster else "source")
    network_instances = [{"name": f"vpc-{i['name']}", "interfaces": [i['name']]} for i in interfaces]

    spec = {
        "clusterInfo": generate_cluster_info(topology),
        "interfaces": interfaces,
        "networkInstances": network_instances,
        "parametersRefs": topology.get("parametersRefs", []),
        "provider": topology.get("provider", "cucp.openairinterface.org")
    }

    cr = {
        "apiVersion": "cu-du-reconfig.cu-du-reconfig.dcnlab.ssu.ac.kr/v1",
        "kind": "NFReconfig",
        "metadata": {"name": f"auto-{topology.get('source_cluster', 'auto')}"},
        "spec": spec
    }

    if output == "spec":
        return spec
    if output == "both":
        return {"cr": cr, "spec": spec}
    return cr

# Backwards-compat alias
planning_mode = planning
