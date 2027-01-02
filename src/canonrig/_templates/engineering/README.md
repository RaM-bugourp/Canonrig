# @@DIST@@

A minimal installable stdlib Python CLI. Requires CPython **3.11.9** and Git.
This scaffold demonstrates packaging and repeatable verification for a small CLI.

From this directory, using CPython 3.11.9:

```text
python scripts/bootstrap.py
python scripts/test.py
python scripts/verify.py
```

Bootstrap creates a new `.venv`, installs the hash-locked build requirements,
builds a real wheel without build isolation or further dependency resolution,
and installs that wheel. Runtime dependencies are empty. Network access to the
Python package index is needed for locked build requirements unless cached.
An existing venv is refused: remove your disposable venv deliberately, or pass
`--venv /path/to/new-venv` to bootstrap, test, and verify.

Try the installed CLI:

```text
.venv/Scripts/python.exe -I -m @@PACKAGE@@ --name reader
```

On Linux use `.venv/bin/python` instead. The installed `@@DIST@@` command is
also available in the venv's Scripts/bin directory. Verify runs from a temporary
outside directory with `python -I`, checks the import came from the venv,
compares module and console output to fixed bytes (native platform line ending),
and runs tests against the installed package.

To prove a committed revision works from a clean Git checkout:

```text
git init
git add .
git commit -m "Initial CLI"
python scripts/fresh.py
```

Configure your own Git identity before committing. Fresh refuses a dirty working
tree, clones the Git repository into a temporary directory without local hardlink
shortcuts, checks out the selected commit, creates a fresh venv, and runs verify.
Use `--ref COMMIT` to select another committed revision. Temporary checkouts are
removed on success or failure. CI runs on Windows and Linux with CPython 3.11.9.
Exact interpreter and build dependency pins are intentional; update their
versions, lock hashes, checks and CI together when maintaining the scaffold.

Before publishing, choose your license and confirm copyright ownership.
`LICENSE.example` contains MIT text with `YEAR` and `COPYRIGHT_HOLDER`
placeholders; it does not select a license for your project. Review and complete
CONTRIBUTING.md, SECURITY.md, and CODE_OF_CONDUCT.md for your project.
