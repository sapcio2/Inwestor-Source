#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
test "$(git merge-base --is-ancestor 3481899 HEAD; echo $?)" = "0" || { echo "WIN1.5 checkpoint is not an ancestor"; exit 1; }
OUT="$HOME/Pobrane/Inwestor_WIN16_Source.zip"
# Include tracked files plus new WIN1.6 tools, but never user database, tokens or .venv.
test ! -e "$OUT" || { echo "File already exists: $OUT"; exit 1; }
ROOT="$ROOT" OUT="$OUT" "$ROOT/.venv/bin/python" - <<'PY'
import os, pathlib, subprocess, zipfile, hashlib, re
root=pathlib.Path(os.environ["ROOT"])
out=pathlib.Path(os.environ["OUT"])
tracked=subprocess.check_output(["git","ls-files","-z"]).split(b"\0")
extras=[
"deployment/windows/prepare_win16_export.sh",
"deployment/windows/setup_win16.ps1",
"deployment/windows/smoke_win16.ps1",
"tests/test_win16_contract.py",
]
paths={os.fsdecode(x) for x in tracked if x}
paths.update(extras)
blocked = []
for rel in sorted(paths):
    norm = rel.replace("\\\\", "/")
    name = pathlib.PurePosixPath(norm).name.lower()
    parts = pathlib.PurePosixPath(norm).parts
    if (any(part in {".venv", "__pycache__", ".git"} for part in parts)
        or name in {".env", ".env.local", "id_rsa", "id_ed25519"}
        or name.endswith((".db", ".sqlite", ".sqlite3", ".pem", ".p12", ".pfx", ".key"))
        or name.startswith((".env.",))):
        blocked.append(rel)
if blocked:
    raise SystemExit("Potential private files in export; STOP and inspect: " + ", ".join(blocked))
# ZIP integrity and source manifest are verified before accepting the export.
manifest = []
with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
    for rel in sorted(paths):
        file=root/rel
        if not file.is_file() or file.is_symlink():
            raise RuntimeError(f"Missing or symlink: {rel}")
        data = file.read_bytes()
        z.writestr("Inwestor_WIN16_Source/"+rel, data)
        manifest.append(f"{hashlib.sha256(data).hexdigest()}  {rel}")
    z.writestr("Inwestor_WIN16_Source/WIN16_SHA256SUMS.txt", "\\n".join(manifest)+"\\n")
with zipfile.ZipFile(out) as check:
    bad = check.testzip()
    if bad:
        out.unlink(missing_ok=True)
        raise RuntimeError(f"Corrupt archive member: {bad}")
print("Created",out,"with",len(manifest),"files and SHA256 manifest")
print("WARNING: Filename checks cannot prove absence of embedded secrets; review source before external sharing.")
PY
