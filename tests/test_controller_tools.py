import importlib


def test_controller_module_removed():
    try:
        importlib.import_module('cu_du_mcp.tools.controller')
    except ImportError:
        return
    assert False, "expected ImportError"


def test_primitives_present():
    # Ensure core primitives exist for agents to orchestrate
    from cu_du_mcp.tools import cu_cp, du_cuup, discovery
    assert hasattr(cu_cp, 'repo_find_nfdeployments')
    assert hasattr(cu_cp, 'nf_update_nfdeployment_ips')
    assert hasattr(du_cuup, 'handle_du_cuup')
    assert hasattr(discovery, 'planning')
