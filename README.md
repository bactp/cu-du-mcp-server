# cu-du-mcp-server

KMCP-style MCP server + Go helpers for CU/DU operations.

Structure:

- `helpers/` - Go controller helpers (`cu-du-helpers` binary)
- `src/cu_du_mcp/` - Python MCP server (FastMCP)
- `config/`, `k8s/` - configuration and Kubernetes manifests
- `tests/` - integration and unit test stubs
- `.kmcp/project.yaml` - kmcp metadata

Quick start

1. Create a virtual env and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run the server (stub):

```bash
python -m cu_du_mcp.mcp_server
```
Note: The MCP server exposes lower-level tools (`discovery`, `cu_cp`, `du_cuup`, `argo`, `shared`). Orchestration is intended to be implemented by agents using these primitives.
3. Build Docker image:

```bash
docker build -t cu-du-mcp-server:local .
```
