#!/usr/bin/env bash
set -euo pipefail
python3 tests/run_test_helpers_gitea_argo.py
python3 tests/test_controller_tools.py
python3 tests/test_reconcile_integration.py
python3 tests/test_argo_shared.py

echo 'ALL TESTS PASSED'
