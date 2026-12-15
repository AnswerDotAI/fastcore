"""Text, file, cell, and notebook editing from `fastcore.tools` and `fastcore.nbio`, plus conventions shared across the fastai editing toolkit. Read before using editing tools in any package that shares them.

- `import *`: `fastcore.tools` (text/file editors; `lnhash` without exhash), `fastcore.nbio` (notebooks/cells; `Notebook`, `NbCell` session objects)
- notation: /why
- prefer where installed: `exhash.skill` (verified edits), `rgapi.skill` (search), `aidialog.dlgskill` or `dialoghelper` (Solveit dialogs); cell tools here handle any notebook/dialog structure; `remold` powers `ast_replace`
- `Notebook` `nb[k]`: `k` = position, cell id, or unique id prefix; get, assign source, `del`

### Naming and conventions

- text primitives (`str_replace`, `del_lines`, `ast_replace`, `exhash`, ...) act on `str`; `file_`, `cell_`, `msg_` prefix acts on that target, address args first
- other ops: `verb_target` (`view_file`, `read_nb`, `summary_nb`, `lnhashview_cell`); dialog/notebook defaults omit target (`find_msgs`, `add_msg`, `del_msgs`, `find_cells`); `msg` = dialog message, `cell` = notebook cell, plural = several (`lnhashview_cells`), `x2y`/`to_y` = converter; `str_replace` matches Anthropic editor arg order
- arg order: address (`text`; `path`; `path, cell_id`; `msg_id`), new text, keyword-only context (dialog)
- search: regex by default; editors: literal unless `use_regex=True`; `only_*` narrows, `incl_*` widens; `context=`: file lines (summary: blocks), cells, or messages
- editors return a diff: read it, don't re-view
- functions vs methods: functions take path, save each call, return diff (reads return snapshot rows); methods act on held `Notebook`/`NbCell` with target/address dropped and explicit `save()` (reads return objects); one style per file (save before functions, reopen before methods)

### Addresses and edit journal

- orient first: `rg(summary=True)`, `nbrg`, `summary_dlg`, `open_doc` outline; copy addresses from view (`nums=True`, `lnhashs=True`, `rg(lnhashs=True)`); prefer lnhash where exhash installed    /stale ones rejected
- plain line numbers shift: re-view after each edit; several edits: bottom-to-top
- `EDIT_JOURNAL` dir: file/notebook writers (`create_file`, `file_*`, `write_nb`, `cell_*`, `aidialog`, `exhash`) append `<dir>/<author>.jsonl` before writing (`EDIT_AUTHOR`, default `unknown`); `init_journal()` defaults both from harness/`jupygate` env vars; `journal(path=None, author=None, since=None)` reads oldest first (`j.stat()`, `j.stat(count=f)`, `j.diff()`)

Docs: https://fastcore.fast.ai/tools.html.md and https://fastcore.fast.ai/nbio.html.md
"""

from fastcore.tools import (insert_line, str_replace, strs_replace, replace_lines, del_lines, ast_replace,
    file_insert_line, file_str_replace, file_strs_replace, file_replace_lines, file_del_lines, file_ast_replace,
    view_file, create_file, line_hash, lnhash, lnhash_at, journal, init_journal)
from fastcore.nbio import (read_nb, write_nb, new_nb, mk_cell, validate_nb, validate_cell, repair_nb, repair_cell,
    view_cell, cell_insert_line, cell_str_replace, cell_strs_replace, cell_replace_lines, cell_del_lines, cell_ast_replace,
    Notebook, NbCell, find_cells, summary_nb)

__all__ = ['insert_line', 'str_replace', 'strs_replace', 'replace_lines', 'del_lines', 'ast_replace',
    'file_insert_line', 'file_str_replace', 'file_strs_replace', 'file_replace_lines', 'file_del_lines', 'file_ast_replace',
    'view_file', 'create_file', 'line_hash', 'lnhash', 'lnhash_at', 'journal', 'init_journal',
    'read_nb', 'write_nb', 'new_nb', 'mk_cell', 'validate_nb', 'validate_cell', 'repair_nb', 'repair_cell',
    'view_cell', 'cell_insert_line', 'cell_str_replace', 'cell_strs_replace', 'cell_replace_lines', 'cell_del_lines', 'cell_ast_replace', 'Notebook', 'NbCell', 'find_cells', 'summary_nb']

__pyskill_params__ = {'replace_params': ('start_line', 'end_line', 'n_matches', 're_filter', 'invert_filter', 'use_regex')}
