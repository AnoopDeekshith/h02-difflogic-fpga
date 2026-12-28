"""CIFAR-10 training partition and three-threshold binary encoding."""
import hashlib
from pathlib import Path
import pickle
import tarfile

import numpy as np

ARCHIVE = "cifar-10-python.tar.gz"
MD5 = "c58f30108f718f92721af3b95e74349a"
URL = "https://www.cs.toronto.edu/~kriz/" + ARCHIVE
ENCODING = "rgb-channel-major-uint8-ge64-128-192-9216"


def encode(images):
    """Three bits per channel value, in the archive's planar RGB order."""
    if images.dtype != np.uint8 or images.ndim != 2 or images.shape[1] != 3072:
        raise ValueError("Expected uint8 RGB rows of length 3072")
    bits = np.empty((len(images), 9216), dtype=bool)
    for i, threshold in enumerate((64, 128, 192)):
        bits[:, i::3] = images >= threshold
    return bits


def load_training(root, download=False):
    """Verify the official archive before unpickling only its five training files."""
    path = Path(root) / ARCHIVE
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "md5").hexdigest() != MD5:
            raise ValueError("CIFAR-10 archive checksum mismatch")
        stream.seek(0)
        sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    images = np.empty((50000, 3072), dtype=np.uint8)
    labels = np.empty(50000, dtype=np.int64)
    with tarfile.open(path, "r:gz") as archive:
        for i in range(5):
            name = f"cifar-10-batches-py/data_batch_{i+1}"
            with archive.extractfile(name) as stream:
                batch = pickle.load(stream, encoding="bytes")
            data = batch[b"data"]
            if data.shape != (10000, 3072) or data.dtype != np.uint8:
                raise ValueError(f"Invalid training data in {name}")
            rows = slice(i*10000, (i+1)*10000)
            images[rows] = data
            labels[rows] = batch[b"labels"]
    if not np.array_equal(np.bincount(labels), np.full(10, 5000)):
        raise ValueError("Invalid CIFAR-10 training class counts")
    return images, labels, dict(url=URL, md5=MD5, sha256=sha256)
