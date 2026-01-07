"""ArgoCD integration tools (stubs) - translate Argo helpers from original controller."""
from ..utils.go_runner import GoHelper

go = GoHelper()


def list_argo_apps():
    """List Argo apps in the target cluster (stub)."""
    return go.list_argo_apps()


def create_and_push_argo_app(username: str, repo_name: str, folder: str, source_repo: str, target_cluster_repo: str):
    """Create an Argo app YAML and push it to target repo (stub)."""
    return go.create_and_push_argo_app(username, repo_name, folder, source_repo, target_cluster_repo)


def trigger_argo_sync(cluster_name: str):
    """Trigger Argo sync for a cluster (stub)."""
    return go.trigger_argo_sync(cluster_name)
