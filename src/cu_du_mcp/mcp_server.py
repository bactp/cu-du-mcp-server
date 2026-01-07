#!/usr/bin/env python3
"""
CU-DU Reconfiguration MCP Server
Follows your diagram [image:129]
"""
try:
    from fastmcp import FastMCP
except Exception:
    # Lightweight fallback for local import/testing when `fastmcp` is not installed
    class FastMCP:
        def __init__(self, *args, **kwargs):
            self._modules = []
            self.name = kwargs.get("name") if kwargs else None
        def register_module(self, module):
            self._modules.append(module)
        def add_resource(self, *args, **kwargs):
            pass
        def run(self, **kwargs):
            print("[FakeFastMCP] run called with:", kwargs)

from .tools import discovery, cu_cp, du_cuup, argo, shared

try:
    mcp = FastMCP(
        name="cu-du-reconfig-mcp",
        version="v1.0.0",
        capabilities={
            "roots": {},  # Dynamic roots support
            "resources": ["docs://cu-du-api"],
            "prompts": ["cu-du-reconfig"],
        },
    )
except TypeError:
    # Older FastMCP versions don't support capabilities in __init__.
    mcp = FastMCP(
        name="cu-du-reconfig-mcp",
        version="v1.0.0",
    )

# Register core tools/modules (exposed by MCP server)
def _register_module_or_tools(module, tool_names):
    if hasattr(mcp, "register_module"):
        mcp.register_module(module)
        return
    for name in tool_names:
        func = getattr(module, name, None)
        if func is not None:
            tool_name = getattr(func, "key", None) or getattr(func, "name", None) or getattr(func, "__name__", None)
            tool_obj = func if hasattr(func, "key") else mcp.tool()(func)
            if tool_name and tool_obj.key != tool_name:
                tool_obj.key = tool_name
            try:
                mcp.add_tool(tool_obj)
            except Exception:
                continue


# _register_module_or_tools(
#     discovery,
#     [
#         "discover_cu_du_topology",
#         "planning",
#     ],
# )
# _register_module_or_tools(
#     cu_cp,
#     [
#         "repo_find_nfdeployments",
#         "repo_find_matching_nads",
#         "nf_update_nfdeployment_ips",
#         "extract_ips",
#         "find_edge_repos",
#         "delete_nfdeployment",
#         "update_nad_master",
#         "handle_cu_cp",
#     ],
# )
# _register_module_or_tools(
#     du_cuup,
#     [
#         "find_du_manifests",
#         "update_nad_for_du",
#         "apply_nfdeployment",
#         "validate_du_config",
#         "commit_and_push_changes",
#         "trigger_cluster_sync",
#         "rollback_or_cleanup",
#         "report_status",
#         "handle_du_cuup",
#     ],
# )
# _register_module_or_tools(
#     argo,
#     [
#         "list_argo_apps",
#         "create_and_push_argo_app",
#         "trigger_argo_sync",
#     ],
# )
# _register_module_or_tools(
#     shared,
#     [
#         "commit_and_push",
#         "git_init",
#         "cluster_get_client",
#         "get_workload_cluster_client",
#     ],
# )
# Note: controller orchestration has been removed; agents should use primitives (cu_cp, du_cuup, discovery, planning)

# Add API docs resource
_CU_DU_DOCS = """
Available agents:
- CU-DU Assoc Agent: Discovery → Planning → Execution
- CUCP Package Agent: HandleTargetClusterPkgNF equivalent
- DU/CUUP Config Agent: HandleDependentClusterPkgNF equivalent
- Argo Rollout Agent: Final sync + health checks
"""
try:
    mcp.add_resource("docs://cu-du-api", "CU-DU Reconfig API", _CU_DU_DOCS)
except TypeError:
    @mcp.resource("docs://cu-du-api", name="CU-DU Reconfig API")
    def cu_du_api():
        return _CU_DU_DOCS

if __name__ == "__main__":
    mcp.run(
        transport="http",  # For K8s Service
        host="0.0.0.0", 
        port=8000,
        # health_check=True
    )
