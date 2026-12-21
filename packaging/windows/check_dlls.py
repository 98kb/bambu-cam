"""Stop the build unless the packaged Python and OpenSSL DLLs are those of the pinned Python.

Run it with the build's Python. Usage: check_dlls.py <_internal folder>
"""
import filecmp
import sys
from pathlib import Path

base, app = Path(sys.base_prefix), Path(sys.argv[1])
pinned = [base / "python312.dll", *base.glob("DLLs/libcrypto-*.dll"), *base.glob("DLLs/libssl-*.dll")]
if len(pinned) != 3:
    sys.exit(f"expected 3 pinned DLLs, found {[p.name for p in pinned]}")
packaged = {p.name for pattern in ("python3??.dll", "libcrypto*.dll", "libssl*.dll") for p in app.rglob(pattern)}
if packaged != {p.name for p in pinned}:
    sys.exit(f"unexpected packaged DLLs: {sorted(packaged)}")
for dll in pinned:
    if not filecmp.cmp(dll, app / dll.name, shallow=False):
        sys.exit(f"{dll.name} is not from the pinned Python")
