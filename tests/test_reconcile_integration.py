import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

import importlib


def test_controller_import_raises_integration():
    try:
        importlib.import_module('cu_du_mcp.tools.controller')
    except ImportError:
        return
    assert False, "expected ImportError"
