#!/usr/bin/env python3
"""Validate a non-HEAD candidate tree (default) or --ref HEAD without commits.

The real index and object store are never written. Candidate files enter a temporary
index/object store with git add + write-tree. Each independent repository checks
out that tree using git checkout with the selected core.autocrlf setting. Clean
means worktree == index == the recorded tree; it does not mean candidate == HEAD.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bootstrap import ROOT, clean_env, configure_temp, require_python, run, venv_python, write_json


def git(*args, cwd=ROOT, env=None, binary=False):
    cp = subprocess.run(["git", "-C", str(cwd), *map(str, args)], env=env or clean_env(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if cp.returncode:
        raise RuntimeError(f"git {' '.join(map(str, args))}: {cp.stderr.decode('utf-8', 'replace')}")
    return cp.stdout if binary else cp.stdout.decode("utf-8", "replace").strip()


def source_state():
    names = git("ls-files", "--cached", "--others", "--exclude-standard", "-z", binary=True).decode("utf-8").split("\0")
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() if (ROOT / name).is_file() else None for name in names if name}


def assert_clean(checkout, tree):
    git("diff-files", "--exit-code", cwd=checkout)
    git("diff", "--cached", "--exit-code", tree, "--", cwd=checkout)
    extras = git("ls-files", "--others", "--exclude-standard", cwd=checkout)
    if extras:
        raise RuntimeError(f"untracked source appeared in checkout: {extras}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", help="commit/tree to validate; --ref HEAD explicitly validates only the committed version")
    parser.add_argument("--output", type=Path, default=ROOT / ".venv/artifacts/fresh-checkout")
    parser.add_argument("--keep", action="store_true", help="retain temporary repositories and environments")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    summary = {"status": "FAIL", "stage": "python", "mode": "ref" if args.ref else "candidate-worktree", "ref": args.ref, "commits_created": False, "real_index_modified": False, "runs": []}
    temp = None
    original = None
    original_index = None
    index_path = None
    try:
        require_python()
        summary["stage"] = "snapshot"
        original = source_state()
        index_path = Path(git("rev-parse", "--path-format=absolute", "--git-path", "index"))
        original_index = index_path.read_bytes() if index_path.exists() else None
        objects = Path(git("rev-parse", "--path-format=absolute", "--git-path", "objects")).resolve()
        temp = Path(tempfile.mkdtemp(prefix="canonrig-fresh-", dir=configure_temp()))
        store = temp / "object-store"
        git("init", store)
        alt = store / ".git/objects/info/alternates"
        alt.write_text(objects.as_posix() + "\n", encoding="utf-8", newline="\n")
        env = clean_env()
        env.update(GIT_INDEX_FILE=str(temp / "candidate-index"), GIT_OBJECT_DIRECTORY=str(store / ".git/objects"), GIT_ALTERNATE_OBJECT_DIRECTORIES=str(objects))
        head_tree = git("rev-parse", "HEAD^{tree}")
        if args.ref:
            tree = git("rev-parse", f"{args.ref}^{{tree}}", env=env)
        else:
            git("read-tree", "HEAD", env=env)
            git("add", "--all", "--", ".", env=env)
            tree = git("write-tree", env=env)
        summary.update(tree=tree, head_tree=head_tree, candidate_equals_head=tree == head_tree, head_commit=git("rev-parse", "HEAD"), snapshot_files=len(original), tree_files=git("ls-tree", "-r", "--name-only", tree, cwd=store).splitlines())
        write_json(output / "summary.json", summary)
        zip_digests = []
        for autocrlf in ("false", "true"):
            summary["stage"] = f"checkout-autocrlf-{autocrlf}"
            checkout = temp / f"checkout-{autocrlf}"
            git("init", checkout)
            (checkout / ".git/objects/info/alternates").write_text((store / ".git/objects").as_posix() + "\n", encoding="utf-8", newline="\n")
            git("config", "core.autocrlf", autocrlf, cwd=checkout)
            git("config", "core.safecrlf", "false", cwd=checkout)
            git("checkout", tree, "--", ".", cwd=checkout)
            assert_clean(checkout, tree)
            record = {"autocrlf": autocrlf, "tree": tree, "clean_relative_to_tree": True, "status": "FAIL"}
            summary["runs"].append(record)
            runout = output / f"autocrlf-{autocrlf}"
            runout.mkdir(parents=True, exist_ok=True)
            summary["stage"] = f"bootstrap-autocrlf-{autocrlf}"
            if not (checkout / "scripts/bootstrap.py").exists():
                raise RuntimeError("selected ref has no engineering bootstrap; no fallback to the dirty working tree is permitted")
            run([sys.executable, "-I", checkout / "scripts/bootstrap.py"], cwd=checkout, log=runout / "bootstrap.log")
            python = venv_python(checkout / ".venv")
            summary["stage"] = f"tests-autocrlf-{autocrlf}"
            run([python, "-I", checkout / "scripts/test.py", "--coverage", "--output", checkout / ".venv/artifacts/tests"], cwd=checkout, log=runout / "tests.log")
            record["tests"] = json.loads((checkout / ".venv/artifacts/tests/summary.json").read_text(encoding="utf-8"))
            summary["stage"] = f"verify-autocrlf-{autocrlf}"
            run([python, "-I", checkout / "scripts/verify.py", "--output", checkout / ".venv/artifacts/verify"], cwd=checkout, log=runout / "verify.log")
            record["verify"] = json.loads((checkout / ".venv/artifacts/verify/summary.json").read_text(encoding="utf-8"))
            summary["stage"] = f"package-autocrlf-{autocrlf}"
            run([python, "-I", checkout / "scripts/package.py", "--check", "--output", checkout / ".venv/artifacts/package"], cwd=checkout, log=runout / "package.log")
            record["package"] = json.loads((checkout / ".venv/artifacts/package/summary.json").read_text(encoding="utf-8"))
            zip_digests.append(record["package"]["sha256"])
            assert_clean(checkout, tree)
            record.update(status="PASS", source_unchanged=True)
            write_json(runout / "summary.json", record)
            write_json(output / "summary.json", summary)
        if len(set(zip_digests)) != 1:
            raise RuntimeError("ZIP bytes differ between actual autocrlf=true and false checkouts")
        summary.update(status="PASS", stage="complete", zip_sha256=zip_digests[0], cross_autocrlf_zip_identical=True)
    except Exception as exc:
        summary["error"] = str(exc)
        traceback.print_exc()
        print(f"FRESH CHECKOUT FAIL [{summary['stage']}]: {exc}", file=sys.stderr)
    finally:
        try:
            if original is not None:
                unchanged = source_state() == original
                summary["original_source_unchanged"] = unchanged
                if not unchanged:
                    summary.update(status="FAIL", error="original source changed during validation (possibly concurrent edits)")
            if index_path is not None:
                same_index = (index_path.read_bytes() if index_path.exists() else None) == original_index
                summary["real_index_modified"] = not same_index
                if not same_index:
                    summary.update(status="FAIL", error="real Git index changed during validation")
        except Exception as exc:
            summary.update(status="FAIL", cleanup_error=str(exc))
        if temp:
            if args.keep:
                summary["retained_workspace"] = str(temp)
            else:
                try:
                    def remove_readonly(function, path, exc_info):
                        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
                        function(path)
                    shutil.rmtree(temp, onerror=remove_readonly)
                except OSError as exc:
                    summary["cleanup_warning"] = str(exc)
        write_json(output / "summary.json", summary)
        print(json.dumps({k: v for k, v in summary.items() if k not in {"tree_files", "runs"}}, sort_keys=True), flush=True)
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
