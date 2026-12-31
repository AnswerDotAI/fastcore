"""Line and word differences between plain-text sources.

`diff_lines` pairs similar changed lines and identifies the words removed or inserted. `render_source_diff` formats terminal output, using paired excerpts for long changes. `source_diff` returns an ordinary unified diff with missing-final-newline markers.
"""
# - order: 3d
# - title: Text diffs

from difflib import unified_diff, SequenceMatcher
from os.path import commonprefix
from pathlib import Path
import re
from .ansi import strip_ansi
from .basics import humanize
from .xtras import truncstr

__all__ = ['MIN_RATIO', 'diff_lines', 'source_diff', 'MAXLEN', 'truncate', 'render_line', 'render_source_diff', 'render_file_diff']

_MAX_TOKENS = 1000
_tok_re = re.compile(r'(?P<word>\w+)|\s+|[^\w\s]')


def _source_lines(old, new, context, final_newline, names=None):
    def lines(s): return s.splitlines(keepends=True) if final_newline else [l+'\n' for l in s.splitlines()]
    a,b = lines(old),lines(new)
    diff = list(unified_diff(a, b, *(names or ()), n=max(len(a), len(b)) if context is None else context))
    return diff if names else diff[2:]


def _tokens(line):
    parts,words = [],[]
    for m in _tok_re.finditer(line.removesuffix('\n')):
        if len(parts)==_MAX_TOKENS: return
        parts.append(m[0])
        if word := m['word']: words.append(word)
    return parts,words


def _word_diff(a, b, min_ratio):
    if a==b or not (left := _tokens(a)) or not (right := _tokens(b)): return
    (ta,wa),(tb,wb) = left,right
    if SequenceMatcher(None, wa, wb).ratio()<min_ratio: return
    a_nl,b_nl = a.endswith('\n'),b.endswith('\n')
    ops = SequenceMatcher(str.isspace, ta, tb).get_opcodes()
    def width(op): return max(sum(map(len, ta[op[1]:op[2]])), sum(map(len, tb[op[3]:op[4]])))
    res = []
    a0 = b0 = 0
    def changes(i,j):
        if a0<i: res.append(('-', ''.join(ta[a0:i])))
        if b0<j: res.append(('+', ''.join(tb[b0:j])))
    for i,(tag,i1,i2,j1,j2) in enumerate(ops):
        if tag!='equal': continue
        same = ''.join(ta[i1:i2])
        if 0<i<len(ops)-1 and (same.isspace() or len(same)<min(width(ops[i-1]),width(ops[i+1]))): continue
        changes(i1,j1)
        res.append((' ', same))
        a0,b0 = i2,j2
    changes(len(ta),len(tb))
    if a_nl!=b_nl: res.append(('-' if a_nl else '+', '\n'))
    return res


def _line_row(line): return line[0], [(' ', line[1:].removesuffix('\n'))]


def _refine(lines, row, pair):
    i = 0
    while i<len(lines):
        if not lines[i].startswith('-'):
            yield row(lines[i])
            i += 1
            continue
        j = i
        while j<len(lines) and lines[j].startswith('-'): j += 1
        k = j
        while k<len(lines) and lines[k].startswith('+'): k += 1
        olds,news = lines[i:j],lines[j:k]
        start = 0
        for p,(o,n) in enumerate(zip(olds,news)):
            change = pair(o[1:], n[1:])
            if change is None: continue
            yield from map(row, olds[start:p]+news[start:p])
            yield change
            start = p+1
        yield from map(row, olds[start:]+news[start:])
        i = k


"## Structured changes"

MIN_RATIO = .5


def diff_lines(
    old, # Original source string
    new, # New source string
    context=3, # Unchanged lines shown either side of a change; None shows the full source
    final_newline=True, # Distinguish a missing final newline (unnecessary for notebook cells)?
    min_ratio=MIN_RATIO # Minimum shared-word similarity for refining a changed line pair
): # List of (line marker, [(span marker, text), ...]) pairs
    r"""Line diffs with word-level replacements for similar changed lines.

    Each row is a `(marker, spans)` pair. Row markers are `' '` for unchanged context, `'-'` for a deleted line, `'+'` for an added line, `'!'` for a refined replacement, and `'@'` for a hunk header. Prepending the row marker to its spans reconstructs an ordinary unified-diff line; replacement spans combine old and new text.

    Spans use `' '` for unchanged text, `'-'` for removed text, and `'+'` for inserted text. When a paired line gains or loses its final newline, that change is a separate `('+', '\n')` or `('-', '\n')` span. Span strings contain no display markup. Pass `final_newline=False` to ignore missing final newlines in notebook cells.

    ```{python}
    rows = diff_lines('x=1\ny=2\nz=3\nk=4', 'x = 100\ny=2\nw=5\nq=6', context=None, final_newline=False)
    assert [kind for kind, _ in rows] == ['@', '!', ' ', '-', '-', '+', '+']
    mixed = diff_lines('apple\nx = 1', 'pear\nx = 2\nextra', final_newline=False)[1:]
    assert [kind for kind, _ in mixed] == ['-', '+', '!', '+']
    assert diff_lines('hello\n', 'hello')[1:] == [('!', [(' ', 'hello'), ('-', '\n')])]
    assert diff_lines('hello', 'hello\n')[1:] == [('!', [(' ', 'hello'), ('+', '\n')])]
    assert diff_lines('hello\n', 'hello', final_newline=False) == []
    ```

    A line pair is refined when its shared-word similarity reaches `min_ratio` (default `MIN_RATIO = 0.5`). Unrelated lines and lines exceeding 1000 tokens remain separate deletions and additions. Words, punctuation, and whitespace are tokenized separately, and whitespace never anchors a match. Short coincidental matches inside a larger rewrite are absorbed into the replaced phrase; longer unchanged text separates independent edits.

    ```{python}
    before = 'selects the fields, shown by the vectors'
    after = 'reverses the coordinates, arranged in two columns'
    suffix = '. Dragging either point redraws both points.'
    phrase = diff_lines('The model '+before+suffix, 'The model '+after+suffix, final_newline=False)[1]
    assert phrase == ('!', [(' ', 'The model '), ('-', before), ('+', after), (' ', suffix)])

    shared = ' while both points retain their positions '
    separate = diff_lines('We select fields'+shared+'using the old formula.',
        'We reverse coordinates'+shared+'using the new expression.', final_newline=False)[1]
    assert separate == ('!', [(' ', 'We '), ('-', 'select fields'), ('+', 'reverse coordinates'),
        (' ', shared+'using the '), ('-', 'old formula'), ('+', 'new expression'), (' ', '.')])
    ```

    ```{python}
    #| hide
    assert diff_lines('a b c d e', 'a x y d e', final_newline=False)[1] == ('!', [(' ', 'a '), ('-', 'b c'), ('+', 'x y'), (' ', ' d e')])
    long = ' '.join(map(str, range(600)))
    assert [k for k, _ in diff_lines(long, long+' x', final_newline=False)[1:]] == ['-', '+']
    ```
    """
    lines = _source_lines(old, new, context, final_newline)
    def pair(a,b):
        if spans := _word_diff(a,b,min_ratio): return '!',spans
    rows = list(_refine(lines, _line_row, pair))
    if final_newline and old.endswith('\n')!=new.endswith('\n'):
        tag = '-' if old.endswith('\n') else '+'
        for kind,spans in reversed(rows):
            if kind==tag: spans.append((tag, '\n'))
            if kind in (tag, '!', ' ', '@'): break
    return rows


"## Unified text"


def source_diff(
    old_source, # Original source string
    new_source, # New source string
    context=3, # Unchanged lines shown either side of a change
    final_newline=True, # Distinguish a missing final newline (unnecessary for notebook cells)?
    names=('', ''), # File labels (old, new); None omits both file headers
):
    r"""Unified source diff, including missing-final-newline markers.

    Returns an ordinary unified diff rather than inline word spans. Marks a missing final newline with `\ No newline at end of file`; pass `final_newline=False` to ignore that distinction for notebook cells.

    ```{python}
    patch = source_diff('hello\n', 'hello')
    assert r'\ No newline at end of file' in patch
    assert source_diff('hello\n', 'hello', final_newline=False) == ''
    ```
    """
    lines = _source_lines(old_source, new_source, context, final_newline, names)
    return '\n'.join(l.removesuffix('\n') + ('' if l.endswith('\n') else '\n\\ No newline at end of file') for l in lines)


"## Terminal output"

MAXLEN = 180 # Most visible characters per displayed line; 0 means unlimited
_dcolors = {'## …':'\x1b[34m', '# ':'\x1b[1;7m', '#':'\x1b[1m', '-':'\x1b[31m', '+':'\x1b[32m', '@':'\x1b[36m'}
_wcolors = {' ':'{}', '-':'\x1b[31;9m{}\x1b[0m', '+':'\x1b[32m{}\x1b[0m'}
_wmarks = {' ':'{}', '-':'[-{}-]', '+':'{{+{}+}}'}


def truncate(s, maxlen):
    "Cut `s` to `maxlen`, marking the number of omitted characters; 0 means unlimited."
    return truncstr(s, maxlen or None, suf=lambda n: f'…[{humanize(n)}]')


def render_line(
    line, # A display line, including its diff or heading marker
    maxlen=MAXLEN, # Maximum visible length; 0 means unlimited
    color=False # Add ANSI colors?
):
    "Truncate and optionally color a line by its leading display marker."
    line = truncate(line, maxlen)
    c = next((v for k,v in _dcolors.items() if line.startswith(k)), '') if color else ''
    return f'{c}{line}\x1b[0m' if c else line


def render_source_diff(
    old_source, # Original source string
    new_source, # New source string
    maxlen=MAXLEN, # Maximum visible length; 0 means unlimited
    color=False, # Add ANSI colors instead of [-removed-]/{+added+} markers?
    context=3, # Unchanged lines shown either side of a change
    final_newline=True # Distinguish a missing final newline (unnecessary for notebook cells)?
):
    "Render short replacements inline and long ones on two lines starting just before the first difference."
    lines = _source_lines(old_source, new_source, context, final_newline)
    if not lines: return ''
    marks = _wcolors if color else _wmarks
    def row(s): return render_line(s.removesuffix('\n'), maxlen, color)
    def pair(a,b):
        if maxlen and max(len(a.removesuffix('\n')), len(b.removesuffix('\n'))) >= maxlen:
            cut = len(commonprefix((a,b))) - min(20, maxlen//4)
            if cut>0: return row(f'-…[{cut}]{a[cut:]}')+'\n'+row(f'+…[{cut}]{b[cut:]}')
        elif spans := _word_diff(a,b,MIN_RATIO):
            line = '!' + ''.join(marks[k].format(t) for k,t in spans if t!='\n')
            if not maxlen or len(strip_ansi(line) if color else line)<=maxlen: return line
    res = list(_refine(lines, row, pair))
    if final_newline:
        for name,text in (('old',old_source), ('new',new_source)):
            if text and not text.endswith('\n'): res.append(render_line(fr'\ No newline at end of {name} file', maxlen, color))
    return '\n'.join(res)


def render_file_diff(
    old_file, # Path to original file (or `/dev/null`)
    new_file, # Path to new file (or `/dev/null`)
    maxlen=MAXLEN, # Maximum visible length; 0 means unlimited
    color=False, # Add ANSI colors instead of [-removed-]/{+added+} markers?
    context=3 # Unchanged lines shown either side of a change
):
    "Render diff between two files, skipping identical content and reporting binary files."
    old,new = Path(old_file).read_bytes(),Path(new_file).read_bytes()
    if old==new: return ''
    if b'\0' in old or b'\0' in new: return 'Binary files differ'
    try: return render_source_diff(old.decode('utf-8'), new.decode('utf-8'), maxlen=maxlen, color=color, context=context)
    except UnicodeDecodeError: return 'Binary files differ'
