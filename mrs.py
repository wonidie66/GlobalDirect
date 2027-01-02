import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

def compile_all(tool):
    out = Path("mrs")
    out.mkdir(exist_ok=True)
    sums = []
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("ProxyExceptions", "Direct", "ChinaIP"):
            kind = "ipcidr" if name == "ChinaIP" else "domain"
            src = Path(name + ".list")
            binary = Path(tmp, name + ".mrs")
            check = Path(tmp, name + ".txt")
            for fmt, a, b in (("text", src, binary), ("mrs", binary, check)):
                subprocess.run([tool, "convert-ruleset", kind, fmt, a, b], check=True)
            original = set(src.read_text(encoding="utf8").splitlines())
            if not original or original != set(check.read_text(encoding="utf8").splitlines()):
                raise ValueError("MRS roundtrip mismatch: " + name)
            data = binary.read_bytes()
            (out / binary.name).write_bytes(data)
            sums.append(hashlib.sha256(data).hexdigest() + "  " + binary.name)
            print(name, len(original), len(data))
    (out / "SHA256SUMS").write_bytes(("\n".join(sums) + "\n").encode())

if __name__ == "__main__":
    compile_all(sys.argv[1])
