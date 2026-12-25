"""Sending drawings to pens, and measuring them."""

from fontTools.pens.boundsPen import BoundsPen


def trace(contours, pen, dx=0, sx=1, sy=1, y=lambda v: v):
    """Send a drawing to a pen, moved and scaled."""
    at = lambda q: (round(q[0] * sx + dx), round(y(q[1]) * sy))
    for contour in contours:
        pen.moveTo(at(contour[0][0]))
        for seg in contour:
            if len(seg) == 4:
                pen.curveTo(*map(at, seg[1:]))
            elif at(seg[0]) != at(seg[1]):
                pen.lineTo(at(seg[1]))
        pen.closePath()


def extent(contours):
    pen = BoundsPen(None)
    trace(contours, pen)
    return pen.bounds
