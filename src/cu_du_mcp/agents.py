"""DEPRECATED: agent orchestrator (moved to KAgent).

The agent orchestration logic should live in KAgent (external agent runtime).
This file remains as a placeholder to indicate the original design; do not
use it for MCP server logic – instead use `tools/controller.py` which contains
MCP-exposed controller-style tools (reconcile, handle_target_cluster_pkg_nf,
handle_dependent_cluster_pkg_nf).
"""

# Placeholder to avoid accidental imports being used as active orchestrator


def _deprecated_placeholder():
    raise RuntimeError("agents.py is deprecated — move orchestration to KAgent")

