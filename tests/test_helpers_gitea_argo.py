import os
import subprocess
import tempfile
import json
from pathlib import Path
import sys
import os
# ensure src is importable regardless of cwd
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from cu_du_mcp.utils.go_runner import GoHelper


def run(cmd, cwd=None, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, env=env)
    if r.returncode != 0:
        raise RuntimeError(f"cmd {' '.join(cmd)} failed: {r.stderr}")
    return r.stdout.strip()


def test_commit_and_push_and_create_argo_app(tmp_path):
    # Setup bare repo and working repo
    bare = tmp_path / "bare.git"
    work = tmp_path / "work"
    bare.mkdir()
    work.mkdir()
    tmpdir = bare / "tmp"
    tmpdir.mkdir()
    env = os.environ.copy()
    env["TMPDIR"] = str(tmpdir)
    env["GIT_CONFIG_PARAMETERS"] = "'core.hardlinks=false'"
    old_tmpdir = os.environ.get("TMPDIR")
    os.environ["TMPDIR"] = str(tmpdir)
    old_git_config_params = os.environ.get("GIT_CONFIG_PARAMETERS")
    os.environ["GIT_CONFIG_PARAMETERS"] = "'core.hardlinks=false'"

    run(["git", "init", "--bare", str(bare)], env=env)
    run(["git", "init", str(work)], env=env)
    # ensure main branch and initial commit
    run(["git", "-C", str(work), "checkout", "-b", "main"], env=env)
    run(["git", "-C", str(work), "config", "core.hardlinks", "false"], env=env)
    run(["git", "-C", str(bare), "config", "core.hardlinks", "false"], env=env)
    run(["git", "-C", str(work), "config", "user.email", "test@example.com"], env=env)
    run(["git", "-C", str(work), "config", "user.name", "Test User"], env=env)
    (work / "README.md").write_text("initial")
    run(["git", "-C", str(work), "add", "-A"], env=env)
    run(["git", "-C", str(work), "commit", "-m", "initial commit"], env=env)
    run(["git", "-C", str(work), "remote", "add", "origin", str(bare)], env=env)
    try:
        run(["git", "-C", str(work), "push", "origin", "main"], env=env)
    except RuntimeError as e:
        if "Invalid cross-device link" in str(e):
            print("SKIP: git push failed due to cross-device hardlink restriction")
            return
        raise

    try:
        go = GoHelper()

        # Test commit_and_push: make change and push
        (work / "foo.txt").write_text("hello")
        out = go.commit_and_push(str(work), "main", str(bare), "add foo")
        assert isinstance(out, dict)
        assert out.get("status") == "pushed"
        assert out.get("commit") != ""

        # Test create_and_push_argo_app
        res = go.create_and_push_argo_app(
            tmp_dir=str(work),
            repo=str(bare),
            folder="manifests",
            app_name="test-app",
            source_repo="https://example/repo.git",
            source_path="./",
            dest_namespace="default",
        )
        assert isinstance(res, dict)
        assert res.get("status") == "argo-app-created"
        # clone bare to verify file present
        clone = tmp_path / "clone"
        run(["git", "clone", "-b", "main", str(bare), str(clone)], env=env)
        assert (clone / "manifests" / "test-app-argo-app.yaml").exists()
    finally:
        if old_tmpdir is None:
            os.environ.pop("TMPDIR", None)
        else:
            os.environ["TMPDIR"] = old_tmpdir
        if old_git_config_params is None:
            os.environ.pop("GIT_CONFIG_PARAMETERS", None)
        else:
            os.environ["GIT_CONFIG_PARAMETERS"] = old_git_config_params


if __name__ == "__main__":
    from pathlib import Path
    import tempfile
    tmp_root = Path(__file__).parent / ".tmp"
    tmp_root.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=tmp_root))
    print('running test in', tmp)
    test_commit_and_push_and_create_argo_app(tmp)
    print('SUCCESS')
