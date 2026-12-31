"Filters for processing ANSI colors."

# Copyright (c) IPython Development Team.
# Modifications by Jeremy Howard.

import re

__all__ = ["strip_ansi", "ansi2html", "ansi2latex"]

_ANSI_RE = re.compile("\x1b\\[(.*?)([@-~])")
_OSC_RE = re.compile(r'\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)')
_ANSI_COLORS = ( "ansi-black", "ansi-red", "ansi-green", "ansi-yellow", "ansi-blue", "ansi-magenta", "ansi-cyan", "ansi-white", "ansi-black-intense",
    "ansi-red-intense", "ansi-green-intense", "ansi-yellow-intense", "ansi-blue-intense", "ansi-magenta-intense", "ansi-cyan-intense", "ansi-white-intense")

def strip_terminal_queries(text):
    # Remove OSC sequences, such as hyperlinks and background color queries
    text = _OSC_RE.sub('', text)
    # Remove DSR sequences (device status reports)
    return re.sub(r'\x1b\[[0-9]*n', '', text)


def strip_ansi(source, term_queries:bool=False):
    "Remove ANSI escape codes, including OSC sequences such as hyperlinks, from text."
    if term_queries: source = strip_terminal_queries(source)
    return _ANSI_RE.sub("", _OSC_RE.sub("", source))


class _AnsiState:
    def __init__(self): self.reset()

    def reset(self):
        self.fg = self.bg = None
        self.bold = self.underline = self.inverse = False

    def is_default(self): return (self.fg, self.bg, self.bold, self.underline, self.inverse) == (None, None, False, False, False)

    def resolved(self):
        fg = self.fg + 8 if self.bold and self.fg in range(8) else self.fg
        return (self.bg, fg) if self.inverse else (fg, self.bg)

    def apply(self, numbers):
        for n in numbers:
            if n == 0: self.reset()
            elif n in (1, 5): self.bold = True
            elif n == 4: self.underline = True
            elif n == 7: self.inverse = True
            elif n in (21, 22): self.bold = False
            elif n == 24: self.underline = False
            elif n == 27: self.inverse = False
            elif 30 <= n <= 37: self.fg = n - 30
            elif n in (38, 48):
                try: color = _get_extended_color(numbers)
                except (ValueError, StopIteration): break
                if n == 38: self.fg = color
                else: self.bg = color
            elif n == 39: self.fg = None
            elif 40 <= n <= 47: self.bg = n - 40
            elif n == 49: self.bg = None
            elif 90 <= n <= 97: self.fg = n - 90 + 8
            elif 100 <= n <= 107: self.bg = n - 100 + 8


def _htmlconverter(s):
    "Return start and end tags for ANSI state `s`."
    if s.is_default(): return "", ""
    fg, bg = s.resolved()
    classes, styles = [], []
    for color, kind, prop in ((fg, "fg", "color"), (bg, "bg", "background-color")):
        if isinstance(color, int): classes.append(f"{_ANSI_COLORS[color]}-{kind}")
        elif color: styles.append(f"{prop}: rgb({color[0]},{color[1]},{color[2]})")
        elif s.inverse: classes.append(f"ansi-default-inverse-{kind}")
    if s.bold: classes.append("ansi-bold")
    if s.underline: classes.append("ansi-underline")
    attrs = []
    if classes: attrs.append('class="' + " ".join(classes) + '"')
    if styles: attrs.append('style="' + "; ".join(styles) + '"')
    return ("<span " + " ".join(attrs) + ">" if attrs else "<span>"), "</span>"


def _latexconverter(s):
    "Return start and end markup for ANSI state `s`."
    if s.is_default(): return "", ""
    fg, bg = s.resolved()
    starttag, endtag = "", ""
    if isinstance(fg, int): starttag, endtag = rf"\textcolor{{{_ANSI_COLORS[fg]}}}{{", "}"
    elif fg:
        # See http://tex.stackexchange.com/a/291102/13684
        starttag = r"\def\tcRGB{\textcolor[RGB]}\expandafter" + r"\tcRGB\expandafter{{\detokenize{{{},{},{}}}}}{{".format(*fg)
        endtag = "}"
    elif s.inverse: starttag, endtag = r"\textcolor{ansi-default-inverse-fg}{", "}"

    if isinstance(bg, int): starttag, endtag = starttag + r"\setlength{\fboxsep}{0pt}\colorbox{" + _ANSI_COLORS[bg] + "}{", r"\strut}" + endtag
    elif bg:
        # See http://tex.stackexchange.com/a/291102/13684
        starttag += r"\setlength{\fboxsep}{0pt}\def\cbRGB{\colorbox[RGB]}\expandafter" + r"\cbRGB\expandafter{{\detokenize{{{},{},{}}}}}{{".format(*bg)
        endtag = r"\strut}" + endtag
    elif s.inverse: starttag, endtag = starttag + r"\setlength{\fboxsep}{0pt}\colorbox{ansi-default-inverse-bg}{", r"\strut}" + endtag

    if s.bold: starttag, endtag = starttag + r"\textbf{", "}" + endtag
    if s.underline: starttag, endtag = starttag + r"\underline{", "}" + endtag
    return starttag, endtag


def _get_extended_color(numbers):
    mode = next(numbers)
    if mode == 2:
        rgb = next(numbers), next(numbers), next(numbers)
        if not all(0 <= c <= 255 for c in rgb): raise ValueError()
        return rgb
    if mode != 5: raise ValueError()
    idx = next(numbers)
    if not 0 <= idx < 256: raise ValueError()
    if idx < 16: return idx
    if idx >= 232: return ((idx-232)*10+8,)*3  # grayscale
    # 6x6x6 color cube
    r,gb = divmod(idx-16, 36)
    g,b = divmod(gb, 6)
    levels = (0, 95, 135, 175, 215, 255)
    return levels[r], levels[g], levels[b]


def _ansi2anything(text, converter):
    "Convert ANSI colors to HTML or LaTeX."
    state, out, pos = _AnsiState(), [], 0
    def write(chunk):
        if not chunk: return
        start, end = converter(state)
        out.extend((start, chunk, end))

    for m in _ANSI_RE.finditer(text):
        write(text[pos:m.start()])
        pos = m.end()
        if m[2] != 'm': continue
        # Validate the whole sequence before applying any codes.
        try: numbers = iter([int(n or 0) for n in m[1].split(';')])
        except ValueError: continue
        state.apply(numbers)
    write(text[pos:])
    return "".join(out)


def ansi2html(text):
    "Convert ANSI colors to HTML colors."
    from html import escape
    text = escape(strip_terminal_queries(text))
    return _ansi2anything(text, _htmlconverter)


def ansi2latex(text):
    "Convert ANSI colors to LaTeX colors."
    return _ansi2anything(text, _latexconverter)

