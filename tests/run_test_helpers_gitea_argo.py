from pathlib import Path
import tempfile
import sys
sys.path.insert(0, 'src')

from tests.test_helpers_gitea_argo import test_commit_and_push_and_create_argo_app

tmp = Path(tempfile.mkdtemp())
print('running test in', tmp)
test_commit_and_push_and_create_argo_app(tmp)
print('SUCCESS')
