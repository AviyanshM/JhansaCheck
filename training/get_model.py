"""Download the optional embedding model (about 135 MB, needs npm). Author: Aviyansh Manchanda."""
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

target = Path(__file__).resolve().parent.parent / "models" / "e5"
target.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    npm = shutil.which("npm") or "npm"
    subprocess.run([npm, "pack", "researchbook-e5-multi@1.0.0"], cwd=tmp, check=True)
    with tarfile.open(next(Path(tmp).glob("*.tgz"))) as tar:
        for name in ("model_quantized.onnx", "tokenizer.json"):
            (target / name).write_bytes(tar.extractfile(f"package/{name}").read())
print("Saved to", target)
