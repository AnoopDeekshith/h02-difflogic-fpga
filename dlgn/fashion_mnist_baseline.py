"""Step 1.2: verified Fashion-MNIST training archives; no test-set access.

Same binary encoding, model and evaluation as the frozen MNIST baseline.
Resource digests are published by Zalando and torchvision's FashionMNIST.
"""
import gzip
import hashlib
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from .mnist_baseline import read_idx


TRAIN_RESOURCES = {
    "train-images-idx3-ubyte.gz": "8d4fb7e6c68d591d4c3dfef9ec88bf0d",
    "train-labels-idx1-ubyte.gz": "25c81989df183df01b3e8a0aad5dffbe",
}
MIRROR = "https://raw.githubusercontent.com/zalandoresearch/fashion-mnist/master/data/fashion/"


def load_training(root, download=False):
    """Read exactly the two official training archives, rejecting MNIST files."""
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
                raise ValueError(f"Fashion-MNIST checksum mismatch: {name}")
            temporary = path.with_suffix(path.suffix + ".partial")
            temporary.write_bytes(payload)
            temporary.replace(path)
        payload = path.read_bytes()
        if hashlib.md5(payload).hexdigest() != expected:
            raise ValueError(f"Fashion-MNIST checksum mismatch: {name}")
        manifest[name] = dict(url=MIRROR + name, md5=expected,
                              sha256=hashlib.sha256(payload).hexdigest())
        shape = (60000, 28, 28) if "images" in name else (60000,)
        arrays.append(read_idx(gzip.decompress(payload), shape))
    images, labels = arrays
    if labels.max() > 9:
        raise ValueError("Invalid Fashion-MNIST label")
    return images, labels.astype(np.int64), manifest
