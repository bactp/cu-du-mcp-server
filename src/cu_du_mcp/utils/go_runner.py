"""Unified interface to your Go helpers binary"""
import subprocess
import json
import yaml
import os

class GoHelper:
    def __init__(self):
        # Prefer an explicitly set env var, else use a repo-local helpers binary if present
        from pathlib import Path
        resolved = Path(__file__).resolve()
        candidates = [
            resolved.parents[2] / "helpers" / "cu-du-helpers",
            resolved.parents[3] / "helpers" / "cu-du-helpers",
            Path("/app/helpers/cu-du-helpers"),
        ]
        env_bin = os.environ.get("CU_DU_HELPERS_BINARY")
        if env_bin:
            self.binary = env_bin
        else:
            chosen = None
            for c in candidates:
                if c.exists():
                    chosen = c
                    break
            self.binary = str(chosen) if chosen is not None else "/app/helpers/cu-du-helpers"
    
    def check_repo(self, repo_url: str, cluster_info: dict = None, kind: str = None) -> dict:
        """helpers.CheckRepoForMatchingManifests

        cluster_info is optional for quick local tests.
        """
        cluster_info = cluster_info or {}
        cmd = [self.binary, "check-repo", "--repo", repo_url]
        if kind:
            cmd += ["--kind", kind]
        if cluster_info:
            cmd += ["--cluster-info", json.dumps(cluster_info)]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        result.check_returncode()
        return yaml.safe_load(result.stdout)
    
    def update_nfdeployment_ips(self, file_path: str, ip_map: dict):
        """helpers.UpdateInterfaceIPsNFDeployment"""
        cmd = [
            self.binary, "update-nfdeployment-ips",
            "--file", file_path,
            "--ip-map", json.dumps(ip_map)
        ]
        subprocess.run(cmd, check=True)

    # Minimal placeholder helpers so imports/tests work without the Go binary
    def find_nads(self, tmp_dir: str, interfaces: list) -> list:
        """Return candidate NADs matching requested interfaces."""
        cmd = [self.binary, "find-nads", "--repo", tmp_dir]
        result = subprocess.run(cmd, capture_output=True, text=True)
        result.check_returncode()
        return json.loads(result.stdout) if result.stdout else []

    def extract_ips(self, tmp_dir: str) -> dict:
        """Extract IP map from a temporary repo scan."""
        cmd = [self.binary, "extract-ips", "--repo", tmp_dir]
        result = subprocess.run(cmd, capture_output=True, text=True)
        result.check_returncode()
        return json.loads(result.stdout) if result.stdout else {}

    def find_edge_repos(self, repo: str = None) -> list:
        """Return a list of edge repos (DU/CUUP) discovered."""
        cmd = [self.binary, "find-edge-repos"]
        if repo:
            cmd += ["--repo", repo]
        result = subprocess.run(cmd, capture_output=True, text=True)
        result.check_returncode()
        return json.loads(result.stdout) if result.stdout else []

    # Additional helpers mapped from original controller
    def commit_and_push(self, tmp_dir: str, branch: str, repo: str, commit_msg: str, gitea_user: str = None, gitea_token: str = None, retries: int = 2) -> dict:
        cmd = [self.binary, "commit-and-push", "--tmp-dir", tmp_dir, "--branch", branch, "--msg", commit_msg, "--retries", str(retries)]
        if repo:
            cmd += ["--repo", repo]
        if gitea_user:
            cmd += ["--gitea-user", gitea_user]
        if gitea_token:
            cmd += ["--gitea-token", gitea_token]
        result = subprocess.run(cmd, capture_output=True, text=True)
        result.check_returncode()
        return json.loads(result.stdout) if result.stdout else {"status": "ok"}

    def create_and_push_argo_app(self, tmp_dir: str = None, repo: str = None, folder: str = "manifests", app_name: str = "argo-app", project: str = "default", source_repo: str = None, source_path: str = ".", dest_server: str = "https://kubernetes.default.svc", dest_namespace: str = "default", commit_msg: str = "create argo application", branch: str = "main", gitea_user: str = None, gitea_token: str = None) -> dict:
        cmd = [self.binary, "create-and-push-argo-app", "--folder", folder, "--app-name", app_name, "--project", project, "--source-repo", source_repo or "", "--source-path", source_path, "--dest-server", dest_server, "--dest-namespace", dest_namespace, "--msg", commit_msg, "--branch", branch]
        if repo:
            cmd += ["--repo", repo]
        if tmp_dir:
            cmd += ["--tmp-dir", tmp_dir]
        if gitea_user:
            cmd += ["--gitea-user", gitea_user]
        if gitea_token:
            cmd += ["--gitea-token", gitea_token]
        result = subprocess.run(cmd, capture_output=True, text=True)
        result.check_returncode()
        return json.loads(result.stdout) if result.stdout else {"status": "ok"}

    def trigger_argo_sync(self, app: str = None, cluster: str = None, repo: str = None) -> dict:
        cmd = [self.binary, "trigger-argo-sync"]
        if app:
            cmd += ["--app", app]
        if cluster:
            cmd += ["--cluster", cluster]
        if repo:
            cmd += ["--repo", repo]
        result = subprocess.run(cmd, capture_output=True, text=True)
        result.check_returncode()
        return json.loads(result.stdout) if result.stdout else {"status": "ok"}

    def delete_nfdeployment(self, name: str) -> dict:
        cmd = [self.binary, "delete-nfdeployment", "--name", name]
        result = subprocess.run(cmd, capture_output=True, text=True)
        result.check_returncode()
        return json.loads(result.stdout) if result.stdout else {"status": "ok"}

    def list_argo_apps(self) -> list:
        cmd = [self.binary, "list-argo-apps"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.stdout:
            return json.loads(result.stdout)
        return []

    def update_nad_master(self, file_path: str, new_master: str) -> dict:
        cmd = [self.binary, "update-nad-master", "--file", file_path, "--master", new_master]
        result = subprocess.run(cmd, capture_output=True, text=True)
        result.check_returncode()
        return json.loads(result.stdout) if result.stdout else {"status": "ok"}

    # Add methods for ALL your helpers...
