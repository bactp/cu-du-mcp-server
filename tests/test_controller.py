import importlib


def test_controller_import_raises():
    try:
        importlib.import_module('cu_du_mcp.tools.controller')
    except ImportError:
        return
    assert False, "expected ImportError"
