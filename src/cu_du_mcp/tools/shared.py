"""Shared helpers for tools: git_init, cluster_get_client and Git operations.

These functions are thin wrappers around the Go helper binary to keep
complex Git/cluster operations in Go (from the original controller)
"""
from ..utils.go_runner import GoHelper


go = GoHelper()


def git_init(path):
    return True


def cluster_get_client():
    return None


def commit_and_push(tmp_dir: str, branch: str, repo_url: str, commit_message: str):
    """Commit and push changes back to git (stub)."""
    return go.commit_and_push(tmp_dir, branch, repo_url, commit_message)


def get_workload_cluster_client(cluster_name: str):
    """Return a kube client for the workload cluster (stub)."""
    return None
