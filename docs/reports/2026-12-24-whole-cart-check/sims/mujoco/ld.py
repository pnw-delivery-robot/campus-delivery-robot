import csv, glob, collections, math
def load(pat):
    rows = []
    for fn in sorted(glob.glob(pat)):
        for r in csv.DictReader(open(fn)):
            for k, v in r.items():
                if k in ("set", "cart", "tag", "result"): continue
                try: r[k] = float(v)
                except (ValueError, TypeError): pass
            rows.append(r)
    return rows
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)
def tab(rows, key=lambda r: r["cart"]):
    t = collections.defaultdict(collections.Counter)
    for r in rows: t[key(r)][r["result"]] += 1
    return t
