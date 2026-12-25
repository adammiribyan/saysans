"""Curves from extremes. A letter is rings of nodes; each node says where a stroke edge passes and which way it travels.

Directions are degrees: 0 right, 90 up. Between a leaving and an arriving direction the edge is a curve whose handles
reach a set share of the way to where the two tangents meet. That share is the squareness of the whole typeface.
"""

import math
from dataclasses import dataclass

ROUND, INNER = 0.605, 0.625


@dataclass
class Node:
    x: float
    y: float
    came: float | None = None
    goes: float | None = None
    before: float | None = None
    after: float | None = None


def L(x, y):
    """A corner between straight edges."""
    return Node(x, y)


def S(x, y, way, k=None, k2=None):
    """A smooth point; `k` and `k2` override the squareness before and after it."""
    return Node(x, y, way, way, k, k2 if k2 is not None else k)


def OUT(x, y, way, k=None):
    """Straight edge arrives, curve leaves."""
    return Node(x, y, None, way, None, k)


def IN(x, y, way, k=None):
    """Curve arrives, straight edge leaves."""
    return Node(x, y, way, None, k, None)


def X(x, y, came, goes, k=None, k2=None):
    """A corner between two curves."""
    return Node(x, y, came, goes, k, k2 if k2 is not None else k)


def unit(way):
    return math.cos(math.radians(way)), math.sin(math.radians(way))


def share(turn, k):
    """Handle share for a turn: `k` is quoted for a quarter turn, where a circle needs 0.552. Slight turns stay circular."""
    if turn < 1e-3:
        return 0.66
    extra = (k / 0.5523 - 1) * min(1, turn / (math.pi / 2)) ** 2
    return min(0.94, 4 / 3 * math.tan(turn / 4) / math.tan(turn / 2) * (1 + extra))


def swing(ax, ay, bx, by, ease=0.97):
    """Degrees an edge has turned at b if it left a level at a: an arc turns twice the angle of its chord."""
    return 2 * math.degrees(math.atan2(abs(by - ay), abs(bx - ax))) * ease


def curve(a, b, squareness):
    """Four points of the edge from one node to the next."""
    (ux, uy), (vx, vy) = unit(a.goes), unit(b.came)
    cx, cy = b.x - a.x, b.y - a.y
    turn = math.acos(max(-1, min(1, ux * vx + uy * vy)))
    det = ux * vy - uy * vx
    size = math.hypot(cx, cy)
    d0 = d1 = size * 0.5
    if abs(det) > 0.05:
        m, n = (cx * vy - cy * vx) / det, (ux * cy - uy * cx) / det
        if m > 0 and n > 0:
            d0, d1 = m, n
    ka, kb = share(turn, a.after or squareness), share(turn, b.before or squareness)
    return (a.x, a.y), (a.x + ux * d0 * ka, a.y + uy * d0 * ka), (b.x - vx * d1 * kb, b.y - vy * d1 * kb), (b.x, b.y)


def ring(*nodes, k=ROUND):
    """A closed contour as a list of two-point lines and four-point curves."""
    out = []
    for a, b in zip(nodes, nodes[1:] + nodes[:1]):
        out.append(curve(a, b, k) if a.goes is not None and b.came is not None else ((a.x, a.y), (b.x, b.y)))
    return out


def area(contour):
    pts = [p for seg in contour for p in seg[:-1]]
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


def wound(contour, solid):
    """Solid rings run one way, counters the other."""
    return contour if (area(contour) > 0) == solid else [seg[::-1] for seg in reversed(contour)]
