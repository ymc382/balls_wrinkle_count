"""Trace the center lines of a binary skeleton."""

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from itertools import combinations, pairwise
from math import dist, hypot

Point = tuple[int, int]


@dataclass
class Trace:
    """Groups of segments that form individual estimated wrinkles."""

    lines: list[list[list[Point]]]
    endpoints: list[Point]
    junctions: list[Point]
    ambiguous: bool


def _neighbors(p: Point, pixels: set[Point], connectivity: int) -> list[Point]:
    y, x = p
    result = []
    for dy, dx in (
        (-1, 0),
        (0, -1),
        (0, 1),
        (1, 0),
        (-1, -1),
        (-1, 1),
        (1, -1),
        (1, 1),
    ):
        if (
            dy
            and dx
            and (connectivity == 4 or (y + dy, x) in pixels or (y, x + dx) in pixels)
        ):
            continue
        q = (y + dy, x + dx)
        if q in pixels:
            result.append(q)
    return result


def _direction(path: list[Point], reverse: bool) -> tuple[float, float]:
    i, j = (
        (len(path) - 1, max(0, len(path) - 5))
        if reverse
        else (0, min(4, len(path) - 1))
    )
    dy, dx = path[j][0] - path[i][0], path[j][1] - path[i][1]
    length = hypot(dy, dx) or 1
    return dy / length, dx / length


def trace_lines(
    foreground: Iterable[Point],
    *,
    connectivity: int = 8,
    min_length: float = 12,
    min_branch: float = 5,
    max_gap: float = 5,
    direction_cos: float = 0.7,
    gap_allowed: Callable[[Point, Point], bool] | None = None,
) -> Trace:
    """Join skeleton segments by tangent direction and count the surviving groups."""
    pixels = set(foreground)
    graph = {p: _neighbors(p, pixels, connectivity) for p in sorted(pixels)}
    junctions = {p for p, adjacent in graph.items() if len(adjacent) >= 3}
    endpoints = [p for p, adjacent in graph.items() if len(adjacent) == 1]
    clusters: dict[Point, Point] = {}
    for root in sorted(junctions):
        if root in clusters:
            continue
        pending = [root]
        clusters[root] = root
        while pending:
            for q in graph[pending.pop()]:
                if q in junctions and q not in clusters:
                    clusters[q] = root
                    pending.append(q)

    paths: list[list[Point]] = []
    seen: set[tuple[Point, Point]] = set()

    def walk(start: Point, next_point: Point) -> None:
        path = [start]
        p, q = start, next_point
        while True:
            edge = (min(p, q), max(p, q))
            if edge in seen:
                break
            seen.add(edge)
            path.append(q)
            if len(graph[q]) != 2 or q == start:
                break
            p, q = q, next(r for r in graph[q] if r != p)
        if len(path) > 1:
            paths.append(path)

    for p in [*endpoints, *sorted(junctions)]:
        for q in graph[p]:
            if p not in clusters or clusters[p] != clusters.get(q):
                walk(p, q)
    for p, neighbors in graph.items():
        if len(neighbors) == 2:
            for q in neighbors:
                walk(p, q)

    lengths = [sum(dist(p, q) for p, q in pairwise(path)) for path in paths]
    active = {
        i
        for i, path in enumerate(paths)
        if not (
            lengths[i] < min_branch
            and ((path[0] in junctions) != (path[-1] in junctions))
        )
    }
    parent = list(range(len(paths)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i: int, j: int) -> None:
        parent[find(j)] = find(i)

    arms = defaultdict(list)
    ends = []
    for i in sorted(active):
        for reverse, p in ((False, paths[i][0]), (True, paths[i][-1])):
            ty, tx = _direction(paths[i], reverse)
            if p in clusters:
                arms[clusters[p]].append((i, ty, tx))
            elif len(graph[p]) == 1:
                ends.append((i, p, ty, tx))

    ambiguous = False
    for group in arms.values():
        pairs = sorted(
            (-(ay * by + ax * bx), a, b)
            for a, (_, ay, ax) in enumerate(group)
            for b, (_, by, bx) in enumerate(group[a + 1 :], a + 1)
        )
        used: set[int] = set()
        for alignment, a, b in reversed(pairs):
            if alignment < direction_cos or a in used or b in used:
                continue
            ambiguous |= any(
                abs(alignment - score) < 0.1 and (a in (c, d) or b in (c, d))
                for score, c, d in pairs
                if (c, d) != (a, b) and c not in used and d not in used
            )
            used.update((a, b))
            join(group[a][0], group[b][0])
        # A Y has one continuation and one side branch, even when every angle is sharp.
        if len(group) == 3 and not used:
            for _, a, b in reversed(pairs):
                if group[a][0] != group[b][0]:
                    join(group[a][0], group[b][0])
                    used.update((a, b))
                    ambiguous = True
                    break
        ambiguous |= len(group) > 2 and len(group) - len(used) > len(group) % 2

    candidates = []
    for a, b in combinations(range(len(ends)), 2) if max_gap else ():
        _, p, ay, ax = ends[a]
        _, q, by, bx = ends[b]
        distance = dist(p, q)
        if not 1 < distance <= max_gap:
            continue
        dy, dx = (q[0] - p[0]) / distance, (q[1] - p[1]) / distance
        if min(-ay * dy - ax * dx, by * dy + bx * dx) >= direction_cos and (
            gap_allowed is None or gap_allowed(p, q)
        ):
            candidates.append((distance, a, b))
    used = set()
    bridges = []
    for _, a, b in sorted(candidates):
        if a not in used and b not in used:
            ambiguous |= any(
                (c, d) != (a, b)
                and (a in (c, d) or b in (c, d))
                and c not in used
                and d not in used
                for _, c, d in candidates
            )
            used.update((a, b))
            join(ends[a][0], ends[b][0])
            bridges.append((ends[a][0], [ends[a][1], ends[b][1]]))

    groups = defaultdict(list)
    totals = defaultdict(float)
    for i in sorted(active):
        groups[find(i)].append(paths[i])
        totals[find(i)] += lengths[i]
    for i, bridge in bridges:
        groups[find(i)].append(bridge)
        totals[find(i)] += dist(*bridge)
    return Trace(
        [segments for root, segments in groups.items() if totals[root] >= min_length],
        endpoints,
        sorted(set(clusters.values())),
        ambiguous,
    )
