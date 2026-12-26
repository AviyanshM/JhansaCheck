"""multilingual-e5-small (MIT, intfloat) through ONNX Runtime. Author: Aviyansh Manchanda.

The model is fetched from the npm package researchbook-e5-multi by training/get_model.py.
"""
from pathlib import Path

import numpy as np

DIR = Path(__file__).resolve().parent.parent / "models" / "e5"


class Embedder:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tok = Tokenizer.from_file(str(DIR / "tokenizer.json"))
        self.net = ort.InferenceSession(str(DIR / "model_quantized.onnx"), providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.net.get_inputs()}

    def encode(self, texts, batch=32):
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        out = np.zeros((len(texts), 384), dtype=np.float32)
        for s in range(0, len(order), batch):
            idx = order[s:s + batch]
            rows = [e.ids for e in self.tok.encode_batch(["query: " + texts[i][:800] for i in idx])]
            rows = [r if len(r) <= 128 else r[:127] + r[-1:] for r in rows]  # truncate, keep end token
            width = max(map(len, rows))
            ids = np.array([r + [1] * (width - len(r)) for r in rows], dtype=np.int64)  # 1 = <pad>
            mask = np.array([[1] * len(r) + [0] * (width - len(r)) for r in rows], dtype=np.int64)
            feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
            hidden = self.net.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0]
            vec = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
            out[idx] = vec / np.linalg.norm(vec, axis=1, keepdims=True)
        return out
