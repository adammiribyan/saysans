"""Ask Apple's text engine where it puts each hint. macOS only."""

import ctypes
from ctypes import POINTER, Structure, c_bool, c_char_p, c_double, c_long, c_uint16, c_uint32, c_void_p

from fontTools.ttLib import TTFont
from settle import MARK

V = c_void_p


class Point(Structure):
    _fields_ = [("x", c_double), ("y", c_double)]


class Range(Structure):
    _fields_ = [("start", c_long), ("size", c_long)]


CALLS = {
    "CoreFoundation": {
        "CFURLCreateFromFileSystemRepresentation": (V, V, c_char_p, c_long, c_bool), "CFArrayGetValueAtIndex": (V, V, c_long), "CFArrayGetCount": (c_long, V), "CFRelease": (None, V),
        "CFEqual": (c_bool, V, V), "CFDictionaryGetValue": (V, V, V), "CFDictionaryCreate": (V, V, V, V, c_long, V, V), "CFStringCreateWithBytes": (V, V, c_char_p, c_long, c_uint32, c_bool), "CFAttributedStringCreate": (V, V, V, V),
    },
    "CoreText": {
        "CTFontManagerCreateFontDescriptorsFromURL": (V, V), "CTFontCreateWithFontDescriptor": (V, V, c_double, V), "CTLineCreateWithAttributedString": (V, V), "CTLineGetGlyphRuns": (V, V),
        "CTRunGetAttributes": (V, V), "CTRunGetGlyphCount": (c_long, V), "CTRunGetGlyphs": (None, V, Range, POINTER(c_uint16)), "CTRunGetPositions": (None, V, Range, POINTER(Point)),
    },
}


def places(path):
    """A function from text to (hint, left edge) pairs in font units, for the font file at `path`. Letters our font lacks come from another font and are passed over."""
    call, libraries = {}, {}
    for library, functions in CALLS.items():
        libraries[library] = lib = ctypes.cdll.LoadLibrary(f"/System/Library/Frameworks/{library}.framework/{library}")
        for name, (gives, *takes) in functions.items():
            f = getattr(lib, name)
            f.restype, f.argtypes = gives, takes
            call[name] = f
    font_file, raw = TTFont(path), str(path).encode()
    names, size = font_file.getGlyphOrder(), font_file["head"].unitsPerEm
    found = call["CTFontManagerCreateFontDescriptorsFromURL"](call["CFURLCreateFromFileSystemRepresentation"](None, raw, len(raw), False))
    font = call["CTFontCreateWithFontDescriptor"](call["CFArrayGetValueAtIndex"](found, 0), size, None)
    core = libraries["CoreFoundation"]
    address = lambda name: ctypes.addressof(V.in_dll(core, name))
    keys, values = (V * 1)(V.in_dll(libraries["CoreText"], "kCTFontAttributeName")), (V * 1)(font)
    style = call["CFDictionaryCreate"](None, keys, values, 1, address("kCFTypeDictionaryKeyCallBacks"), address("kCFTypeDictionaryValueCallBacks"))

    def look(text):
        raw, out = text.encode(), []
        string = call["CFStringCreateWithBytes"](None, raw, len(raw), 0x08000100, False)
        styled = call["CFAttributedStringCreate"](None, string, style)
        line = call["CTLineCreateWithAttributedString"](styled)
        runs = call["CTLineGetGlyphRuns"](line)
        for r in range(call["CFArrayGetCount"](runs)):
            run = call["CFArrayGetValueAtIndex"](runs, r)
            if not call["CFEqual"](call["CFDictionaryGetValue"](call["CTRunGetAttributes"](run), keys[0]), font):
                continue
            n = call["CTRunGetGlyphCount"](run)
            glyphs, points = (c_uint16 * n)(), (Point * n)()
            call["CTRunGetGlyphs"](run, Range(0, 0), glyphs)
            call["CTRunGetPositions"](run, Range(0, 0), points)
            out += [(names[g], round(p.x)) for g, p in zip(glyphs, points) if g != 0xFFFF and names[g].startswith(MARK)]
        for thing in (line, styled, string):
            call["CFRelease"](thing)
        return out

    return look
