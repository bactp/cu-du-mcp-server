# API / MCP Tool Specs

This document contains MCP tool specs and example inputs/outputs.

## Orchestration

Controller-style orchestration (e.g., `handle_target_cluster_pkg_nf`, `handle_dependent_cluster_pkg_nf`, `reconcile`) has been removed from this repository: orchestration is intended to be performed by agents calling the lower-level primitives below.

Use the following primitives to implement orchestrations in agents or external controllers:
- `discovery.*` - topology discovery tools (cluster discovery, repo scanning)
- `cu_cp.*` - CUCP package handling helpers (repo scanning, update NFDeployment, NAD matching)
- `du_cuup.*` - DU/CUUP specific handlers
- `argo.*` - ArgoCD helpers (list, create/push app, trigger sync)
- `shared.*` - git helpers (commit & push), kube client helpers

## Lower-level tools

- `discovery.*` - topology discovery tools (cluster discovery, repo scanning)
- `cu_cp.*` - CUCP package handling helpers (repo scanning, update NFDeployment, NAD matching)
- `du_cuup.*` - DU/CUUP specific handlers
- `argo.*` - ArgoCD helpers (list, create/push app, trigger sync)
- `shared.*` - git helpers (commit & push), kube client helpers

### helpers (Go binary) new features

- `commit-and-push`
  - Flags: `--tmp-dir <path> --branch <name> --repo <remote> --msg <commit message> [--gitea-user <user> --gitea-token <token>] [--retries N]`
  - Behavior: stages changes, commits, and pushes to `origin/<branch>`. If `--gitea-user` and `--gitea-token` are provided and the remote is an HTTP URL, the remote origin URL will be updated to embed credentials for authenticated pushes.
  - Output: JSON object: `{"status": "pushed", "commit": "<sha>", "branch": "main", "pushed": true}`

- `create-and-push-argo-app`
  - Flags: `--tmp-dir <path> --repo <remote> --folder <folder> --app-name <name> --project <project> --source-repo <repoURL> --source-path <path> --dest-server <server> --dest-namespace <ns> --msg <commit-msg> --branch <branch> [--gitea-user <user> --gitea-token <token>]`
  - Behavior: generates a full Argo `Application` manifest, writes it under `<tmp-dir>/<folder>`, commits and pushes it to the target repo.
  - Output: JSON object: `{"status": "argo-app-created", "path": "<file>", "commit": "<sha>"}`

- `list-argo-apps` and `trigger-argo-sync` are available as helpers to list manifests and request a sync intent (stubbed for local testing).
