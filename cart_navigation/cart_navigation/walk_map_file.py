"""The file that says what is walkway. ROS-free, tested in test/test_walk_map_file.py.

tools/walk_map.py writes it on a laptop, walk_maps.py reads it on the cart. An .npz with two pictures, one bit a cell, and a page of text (JSON):
  walk   where the cart may be, wide   the same with the walkway's edge WIDER further out, for Nav2's planner
Rows go north from the south edge, columns east from the west edge: the order of nav_msgs/OccupancyGrid."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import NamedTuple

import numpy as np

FORMAT, FRAME = "walk map 1", "map"
CELL, WIDER = 0.05, 0.10                               # m: a cell, that of Nav2's costmaps; how much wider `wide` is on each side
MOST_CELLS = 60_000_000                                # each is a byte in five programs' memory: more does not fit beside the rest on a 4 GB Pi
LEAST_WALK = 50.0                                      # m2: a map with less walkway than this is a mistake


class WalkMaps(NamedTuple):
    walk: np.ndarray                                   # bool, (rows, columns): True where the cart may be
    wide: np.ndarray
    info: dict                                         # west_m, south_m: the outer corner of cell (0, 0) in campus metres; what else tools/walk_map.py writes


def _checksum(text: str, *bits: np.ndarray) -> str:
    h = hashlib.sha256(text.encode())
    for b in bits:
        h.update(b.tobytes())
    return h.hexdigest()


def save(path: Path, maps: WalkMaps) -> None:
    rows, columns = maps.walk.shape
    text = json.dumps({**maps.info, "format": FORMAT, "frame": FRAME, "cell_m": CELL, "wider_m": WIDER, "rows": rows, "columns": columns})
    walk, wide = np.packbits(maps.walk), np.packbits(maps.wide)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, walk=walk, wide=wide, info=np.array(text), sha256=np.array(_checksum(text, walk, wide)))


def _wrong(info: dict, sizes: tuple[int, int]) -> str:
    """What is wrong with the page of text, or nothing. sizes: bytes of the two pictures"""
    if (info.get("format"), info.get("frame"), info.get("cell_m")) != (FORMAT, FRAME, CELL):
        return f"it is {info.get('format')!r} in frame {info.get('frame')!r} with cells of {info.get('cell_m')} m, not {FORMAT!r}, {FRAME!r}, {CELL}"
    rows, columns = info.get("rows"), info.get("columns")
    if not (isinstance(rows, int) and isinstance(columns, int) and rows > 0 and columns > 0 and rows * columns <= MOST_CELLS):
        return f"{rows} by {columns} cells"
    if sizes != ((rows * columns + 7) // 8,) * 2:
        return "the pictures do not have the size the text says"
    if not all(isinstance(info.get(k), (int, float)) and abs(info[k]) < 1e5 for k in ("west_m", "south_m")):
        return "it does not say where it lies"
    return ""


def fingerprint(graph: Path) -> str:
    """Of the route graph a map was made from: a map and a graph that are not of one campus must not drive together."""
    return hashlib.sha256(graph.read_bytes()).hexdigest()


def occupancy(free: np.ndarray) -> np.ndarray:
    """The cells as nav_msgs/OccupancyGrid wants them: 0 walkway, 100 not."""
    return np.where(free, np.int8(0), np.int8(100))


def load(path: Path, graph: Path | None = None) -> WalkMaps:
    """ValueError with the reason in plain words when the file is missing, anything in it is not as it should be, or it was made from another route
    graph than `graph`."""
    try:
        with np.load(path, allow_pickle=False) as f:
            walk, wide, text, said = f["walk"], f["wide"], str(f["info"]), str(f["sha256"])
        info = json.loads(text)
    except FileNotFoundError:
        raise ValueError(f"there is no file {path}") from None
    except Exception as e:  # noqa: BLE001 - a damaged zip fails in a dozen ways, and each of them means the same
        raise ValueError(f"{path} cannot be read: {e}") from None
    if _checksum(text, walk, wide) != said:
        raise ValueError(f"{path} is damaged: its checksum does not fit")
    wrong = _wrong(info, (walk.size, wide.size))
    if wrong:
        raise ValueError(f"{path} is not our walk map: {wrong}")
    n, shape = info["rows"] * info["columns"], (info["rows"], info["columns"])
    a, b = (np.unpackbits(q, count=n).view(bool).reshape(shape) for q in (walk, wide))
    if a.sum() * CELL ** 2 < LEAST_WALK or not b[a].all():
        raise ValueError(f"{path} is not our walk map: " + ("the wide map leaves out walkway" if a.any() else "no walkway in it"))
    if graph is not None and (not graph.exists() or fingerprint(graph) != info.get("graph_sha256")):
        raise ValueError(f"{path} is stale: it was made from another route graph than {graph}")
    return WalkMaps(a, b, info)
