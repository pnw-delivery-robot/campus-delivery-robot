"""Fast ray and distance queries against a fixed triangle mesh, for the drive exam's simulated sensors.

The work is done by rays.c, which is compiled with the system gcc the first time it is needed. Nothing has to be installed.
"""
from __future__ import annotations

import ctypes
import functools
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SOURCE = Path(__file__).with_name("rays.c")
FLAGS = ("-O3", "-march=native", "-fPIC", "-shared", "-ffp-contract=off")  # the last one keeps shared edges closed, see rays.c
LARGEST_COORDINATE = 1e9  # metres; same limit as FAR_AWAY in rays.c


def _cpu_features() -> str:
    """The processor's feature list. A library built with -march=native crashes on a processor that lacks one of them."""
    try:
        lines = Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    return next((line for line in lines if line.lower().startswith(("flags", "features"))), "")


def _compiled_library() -> Path:
    """Compile rays.c unless this exact source was already compiled for this processor."""
    key = hashlib.sha256(SOURCE.read_bytes() + " ".join(FLAGS).encode() + _cpu_features().encode()).hexdigest()[:16]
    folder = Path.home() / ".cache" / "cart-exam"
    library = folder / f"rays-{key}.so"
    if library.exists():
        return library
    folder.mkdir(parents=True, exist_ok=True)
    # Each process compiles into a folder of its own and moves the result into place in one step, so nobody loads half a file.
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        fresh = Path(scratch) / "rays.so"
        built = subprocess.run(["gcc", *FLAGS, str(SOURCE), "-o", str(fresh), "-lm"], capture_output=True, text=True, check=False)
        if built.returncode:
            raise RuntimeError(f"gcc could not compile {SOURCE}:\n{built.stderr}")
        os.replace(fresh, library)
    return library


@functools.cache
def _library() -> ctypes.CDLL:
    """The loaded C library. CDLL lets other Python threads run during a call."""
    library = ctypes.CDLL(str(_compiled_library()))
    pointer, number = ctypes.c_void_p, ctypes.c_int64
    library.rays_build.argtypes = [pointer, pointer, number]
    library.rays_build.restype = pointer
    library.rays_cast.argtypes = [pointer, pointer, pointer, number, pointer, pointer, pointer]
    library.rays_cast.restype = None
    library.rays_distance.argtypes = [pointer, pointer, number, pointer]
    library.rays_distance.restype = None
    library.rays_free.argtypes = [pointer]
    library.rays_free.restype = None
    return library


def _rows_of_three(values: np.ndarray, name: str, dtype: type) -> np.ndarray:
    """A packed (N, 3) array, which is what the C code reads. Anything else is refused, because C would read past its end."""
    array = np.ascontiguousarray(values, dtype=dtype)
    if array.ndim != 2 or array.shape[1] != 3:
        raise ValueError(f"{name} must have shape (N, 3), not {array.shape}")
    return array


class Mesh:
    """A triangle mesh that does not change. Several threads may query it at the same time."""

    def __init__(self, vertices: np.ndarray, triangles: np.ndarray) -> None:
        """Copy the mesh and sort it into a tree. Triangles without area are left out of every query."""
        self._handle: int | None = None  # set first, so that __del__ works when a check below fails
        vertices = _rows_of_three(vertices, "vertices", np.float64)
        triangles = _rows_of_three(triangles, "triangles", np.int64)
        if not np.all(np.abs(vertices) < LARGEST_COORDINATE):
            raise ValueError(f"vertices must be finite and within {LARGEST_COORDINATE:g} m of the origin")
        if triangles.size and (triangles.min() < 0 or triangles.max() >= len(vertices)):
            raise ValueError("triangles name a vertex that does not exist")
        if len(triangles) >= 2**31:
            raise ValueError("too many triangles for 32-bit numbering")
        self._library = _library()
        self._handle = self._library.rays_build(vertices.ctypes.data, triangles.ctypes.data, len(triangles))
        if not self._handle:
            raise MemoryError("no memory for the ray tree")

    def __del__(self) -> None:
        """Give the C memory back."""
        if self._handle:
            self._library.rays_free(self._handle)
            self._handle = None

    def cast(self, origins: np.ndarray, directions: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """First hit of each ray, from either side of a triangle. Directions are unit vectors.

        Returns the distance (inf for no hit), the triangle's number (-1), and |cos| of the angle to its normal (1.0).
        Hits closer than 0.1 mm are ignored. A ray with NaN in it hits nothing.
        """
        origins = _rows_of_three(origins, "origins", np.float64)
        directions = _rows_of_three(directions, "directions", np.float64)
        if origins.shape != directions.shape:
            raise ValueError(f"{len(origins)} origins but {len(directions)} directions")
        count = len(origins)
        distances, indices, cosines = np.empty(count), np.empty(count, dtype=np.int64), np.empty(count)
        self._library.rays_cast(self._handle, origins.ctypes.data, directions.ctypes.data, count,
                                distances.ctypes.data, indices.ctypes.data, cosines.ctypes.data)
        return distances, indices, cosines

    def distance(self, points: np.ndarray) -> np.ndarray:
        """Distance from each point to the nearest triangle, without a sign. A point with NaN in it gets inf."""
        points = _rows_of_three(points, "points", np.float64)
        distances = np.empty(len(points))
        self._library.rays_distance(self._handle, points.ctypes.data, len(points), distances.ctypes.data)
        return distances
