"""December 28 protocol: train-only MNIST and memory-efficient DLGN evaluation.

This module deliberately has no official-test loader. Historical data/model code
is unchanged. Dataset resource digests match torchvision's MNIST definition.
"""
import gzip
import hashlib
import struct
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from . import hard
from .experiment import array_identity
from .model import DLGN, GroupSum, LogicLayer

TRAIN_RESOURCES = {
    "train-images-idx3-ubyte.gz": "f68b3c2dcbeaaa9fbdd348bbdeb94873",
    "train-labels-idx1-ubyte.gz": "d53e105ee54ea40749a09fcbcd1e9432",
}
MIRROR = "https://ossci-datasets.s3.amazonaws.com/mnist/"


def read_idx(payload, shape):
    """Strict unsigned-byte IDX reader; reject malformed/trailing data."""
    dims = len(shape)
    header = 4 + 4 * dims
    if len(payload) < header:
        raise ValueError("Truncated IDX header")
    magic, *actual = struct.unpack(">" + "I" * (dims + 1), payload[:header])
    if magic != 0x800 + dims or tuple(actual) != tuple(shape):
        raise ValueError("Unexpected IDX type or dimensions")
    if len(payload) != header + int(np.prod(shape)):
        raise ValueError("Unexpected IDX payload length")
    return np.frombuffer(payload, dtype=np.uint8, offset=header).reshape(shape).copy()


def load_training(root, download=False):
    """Fetch/read exactly two training resources, never t10k files."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    arrays, manifest = [], {}
    for name, expected in TRAIN_RESOURCES.items():
        path = root / name
        if not path.exists():
            if not download:
                raise FileNotFoundError(f"Missing {path}; use --download")
            with urlopen(MIRROR + name, timeout=60) as response:
                payload = response.read()
            if hashlib.md5(payload).hexdigest() != expected:
                raise ValueError(f"MNIST checksum mismatch: {name}")
            temporary = path.with_suffix(path.suffix + ".partial")
            temporary.write_bytes(payload)
            temporary.replace(path)
        payload = path.read_bytes()
        if hashlib.md5(payload).hexdigest() != expected:
            raise ValueError(f"MNIST checksum mismatch: {name}")
        manifest[name] = dict(url=MIRROR + name, md5=expected,
                              sha256=hashlib.sha256(payload).hexdigest())
        shape = (60000, 28, 28) if "images" in name else (60000,)
        arrays.append(read_idx(gzip.decompress(payload), shape))
    images, labels = arrays
    if labels.max() > 9:
        raise ValueError("Invalid MNIST label")
    return images, labels.astype(np.int64), manifest


def encode(images):
    """Row-major 28x28; uint8 >=128 equals round(pixel/255) on MNIST."""
    if images.dtype != np.uint8 or images.ndim != 3 or images.shape[1:] != (28, 28):
        raise ValueError("Expected uint8 (N,28,28) MNIST images")
    return (images >= 128).reshape(len(images), 784)


class FactoredLogicLayer(LogicLayer):
    """Same relaxation, summing 16 gate weights into four truth-table corners.

    Avoids allocating B x width x 16 activations. Equivalent over real
    arithmetic; floating point operation order differs from historical code.
    """
    def forward(self, x):
        a, b = x[:, self.ia], x[:, self.ib]
        ids = torch.arange(16, device=x.device)
        if self.hard:
            shift = 3 - (2 * a.to(torch.int64) + b.to(torch.int64))
            y = ((self.gate_ids()[None, :] >> shift) & 1).to(x.dtype)
        else:
            corners = ((ids[:, None] >> torch.tensor([3, 2, 1, 0], device=x.device)) & 1).to(x.dtype)
            q = F.softmax(self.weights, dim=-1) @ corners
            q00, q01, q10, q11 = q.unbind(-1)
            y = q00 + a * (q10 - q00) + b * (q01 - q00) + a * b * (q11 - q10 - q01 + q00)
        self.last_out = y
        return y


class BaselineDLGN(DLGN):
    def __init__(self, in_dim, width, depth, n_classes, tau, seed=0):
        nn.Module.__init__(self)
        if width < 1 or depth < 1 or width % n_classes or tau <= 0:
            raise ValueError("Invalid DLGN dimensions or temperature")
        generator = torch.Generator().manual_seed(seed)
        dims = [in_dim] + [width] * depth
        self.layers = nn.ModuleList(FactoredLogicLayer(dims[i], dims[i+1], generator)
                                    for i in range(depth))
        self.head = GroupSum(n_classes, tau)
        self.cfg = dict(in_dim=in_dim, width=width, depth=depth,
                        n_classes=n_classes, tau=tau, seed=seed)


def evaluate(model, net, x, labels, batch_size=256):
    """Streaming validation: all examples, cross-batch pairs, exact hard scores."""
    if len(x) < 2 or len(x) != len(labels) or batch_size < 1:
        raise ValueError("Evaluation needs >=2 matching inputs/labels and a positive batch")
    correct_soft = changes = soft_loss = 0
    previous = None
    saved_scores = []
    per_layer = np.zeros(len(net["layers"]), dtype=np.int64)
    model.eval()
    try:
        with torch.no_grad():
            for start in range(0, len(x), batch_size):
                bits = x[start:start+batch_size]
                y = labels[start:start+batch_size]
                tensor = torch.from_numpy(bits.astype(np.float32))
                model.set_hard(False)
                logits = model(tensor)
                soft_loss += F.cross_entropy(logits, torch.from_numpy(y), reduction="sum").item()
                correct_soft += int((logits.argmax(1).numpy() == y).sum())
                states = hard.forward_bits(net, bits)
                scores = states[-1].reshape(len(bits), net["n_classes"], -1).sum(-1).astype(np.int64)
                model.set_hard(True)
                hard_logits = model(tensor)
                last = model.layers[-1].last_out
                torch_integer = last.reshape(len(bits), net["n_classes"], -1).sum(-1).to(torch.int64).numpy()
                if (not np.array_equal(torch_integer, scores)
                        or not np.array_equal(hard_logits.argmax(1).numpy(), scores.argmax(1))
                        or not np.allclose(hard_logits.numpy() * net["tau"], scores, rtol=0, atol=1e-3)):
                    raise ValueError("Hard PyTorch/NumPy score or class mismatch")
                for i, state in enumerate(states):
                    per_layer[i] += np.count_nonzero(state[1:] != state[:-1])
                    if previous is not None:
                        per_layer[i] += np.count_nonzero(state[0] != previous[i])
                previous = [state[-1].copy() for state in states]
                saved_scores.append(scores)
    finally:
        model.set_hard(False)
    scores = np.concatenate(saved_scores)
    changes = int(per_layer.sum())
    gates = sum(len(layer["gates"]) for layer in net["layers"])
    opportunities = gates * (len(x) - 1)
    return dict(eval_n=len(x), soft_correct=correct_soft,
                correct=int((scores.argmax(1) == labels).sum()),
                soft_accuracy_pct=100 * correct_soft / len(x),
                hard_accuracy_pct=100 * float((scores.argmax(1) == labels).mean()),
                validation_loss=soft_loss / len(x), num_gates=gates,
                hard_total_toggles=changes, opportunities=opportunities,
                hard_toggle_rate=changes / opportunities, toggles_per_pair=changes / (len(x)-1),
                per_layer_toggles=per_layer.tolist(), image_pairs=len(x)-1,
                scores_match=True, classes_match=True, test_evaluated=False,
                eval_order_id=array_identity(x)), scores
