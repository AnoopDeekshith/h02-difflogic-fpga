"""CPU implementation of the factored DLGN relaxation, with PyTorch autograd."""
import ctypes
from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile

import torch

from .mnist_baseline import BaselineDLGN, FactoredLogicLayer


@lru_cache(maxsize=1)
def library():
    source = Path(__file__).with_suffix(".cpp")
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "gates.so"
        subprocess.run(["g++", "-std=c++17", "-O3", "-march=native", "-ffp-contract=off",
                        "-fPIC", "-shared", str(source), "-o", str(target)], check=True)
        lib = ctypes.CDLL(str(target))
    for function, count in ((lib.forward_gates, 5), (lib.backward_gates, 7)):
        function.argtypes = [ctypes.c_int, ctypes.c_int] + [ctypes.c_void_p] * count
        function.restype = None
    return lib


class Gates(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, ia, ib, q):
        if (x.device.type != "cpu" or x.dtype != torch.float32 or x.ndim != 2
                or q.dtype != x.dtype or q.device != x.device or q.shape != (ia.numel(), 4)
                or any(i.dtype != torch.int64 or i.device != x.device or i.shape != ia.shape
                       or i.ndim != 1 or not i.is_contiguous() or i.min() < 0 or i.max() >= x.shape[1]
                       for i in (ia, ib))):
            raise ValueError("Invalid CPU gate tensors")
        x = x.T.contiguous()
        q = q.contiguous()
        y = x.new_empty((len(ia), x.shape[1]))
        library().forward_gates(*y.shape, ia.data_ptr(), ib.data_ptr(), x.data_ptr(),
                                q.data_ptr(), y.data_ptr())
        ctx.save_for_backward(x, ia, ib, q)
        return y.T

    @staticmethod
    def backward(ctx, grad):
        x, ia, ib, q = ctx.saved_tensors
        dy = grad.T.contiguous()
        dx = torch.zeros_like(x) if ctx.needs_input_grad[0] else None
        dq = torch.empty_like(q)
        library().backward_gates(*dy.shape, ia.data_ptr(), ib.data_ptr(), x.data_ptr(),
                                q.data_ptr(), dy.data_ptr(), dx.data_ptr() if dx is not None else None,
                                dq.data_ptr())
        return dx.T if dx is not None else None, None, None, dq


class CpuLayer(FactoredLogicLayer):
    def forward(self, x):
        if self.hard:
            return super().forward(x)
        corners = ((torch.arange(16)[:, None] >> torch.tensor([3, 2, 1, 0])) & 1).float()
        q = self.weights.softmax(dim=-1) @ corners
        self.last_out = Gates.apply(x, self.ia, self.ib, q)
        return self.last_out


class CpuDLGN(BaselineDLGN):
    def __init__(self, in_dim, width, depth, n_classes, tau, seed=0):
        super().__init__(in_dim, width, depth, n_classes, tau, seed)
        generator = torch.Generator().manual_seed(seed)
        self.layers = torch.nn.ModuleList(
            CpuLayer(in_dim if i == 0 else width, width, generator) for i in range(depth))
