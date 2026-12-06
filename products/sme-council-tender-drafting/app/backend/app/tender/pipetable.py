"""T-361: ONE structural reader for markdown pipe tables, shared by the plan / FY-column / thousands checks.

It reads structure, never words. The same result comes from a table written one row per line AND from the same table flattened by whitespace
(one line, rows split by blank lines, \\f, U+2028 ...), which is what the upload path (chunk_pages) and keep_lines' rare-separator fallback produce.

Grammar:   caption?  HEADER  SEP  BODY*  trailer?
  SEP     `|` (`:`? `--`+ `:`?) `|` ... : its cell count N is the table's width.
  HEADER  the N cells just before SEP (N + 1 pipes).
  BODY    rows of exactly N cells: the cell stream after SEP is cut every N cells, so an empty cell is a cell, never a row boundary.
          Between two rows only whitespace may sit (the trailing pipe of one row and the leading pipe of the next).
  caption the text before the header's first pipe: the last non-empty line of it, else its last 200 characters.
  trailer text after the last whole row.

A run that has a separator row but cannot be read (header narrower or wider than SEP, a row with a different cell count, a cell broken over lines,
pipes left over after the last whole row) is returned in `Read.unreadable`: never silently dropped. A pipe-led block of 2+ lines with no separator
row is read line by line as before (header = first line). Pure, linear time (one pass over the pipes, every gap looked at a constant number of
times), input capped at CAP characters.
"""
from __future__ import annotations

import re
from functools import lru_cache
from bisect import bisect_left
from dataclasses import dataclass, field

CAP = 12000
CAPTION_CHARS = 200
MAX_TABLES = 40

_SEP = re.compile(r"\|(?:[ \t]*(?::-+:?|-+:|-{2,})[ \t]*\|)+")
_BREAK = re.compile(r"[\n\r\v\f\x1c\x1d\x1e\x85  ]")
_SEP_LINE = re.compile(r"[\s|:\-]+")

Table = tuple[list[str], list[list[str]], str]


@dataclass
class Read:
    tables: list[Table] = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)   # text of each pipe run that could not be read
    prose: list[str] = field(default_factory=list)        # non-empty lines outside every pipe run (captions and trailers included)


def _caption(gap: str) -> str:
    if _BREAK.search(gap):
        for ln in reversed(re.split(r"[\n\r\v\f\x1c\x1d\x1e\x85  ]", gap)):
            if ln.strip():
                return " ".join(ln.split())[-CAPTION_CHARS:]
        return ""
    return " ".join(gap.split())[-CAPTION_CHARS:]


def _cells_of_line(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


@lru_cache(maxsize=128)
def read(text: str) -> Read:
    """Cached by text: callers must not mutate the result."""
    t = text[:CAP]
    out = Read()
    pipes = [m.start() for m in re.finditer(r"\|", t)]
    npipe = len(pipes)

    def gap(i: int) -> str:   # text between pipe i and pipe i+1
        return t[pipes[i] + 1:pipes[i + 1]]

    # candidate separator rows, in order
    cands = []
    for m in _SEP.finditer(t):
        n = m.group(0).count("|") - 1
        si = bisect_left(pipes, m.start())
        cands.append((si, n, m.start()))
    covered: list[tuple[int, int]] = []
    prev_end = 0          # character offset after the last pipe owned by the previous table
    prev_end_idx = -1     # index of that pipe
    ci = 0
    while ci < len(cands) and len(out.tables) + len(out.unreadable) < MAX_TABLES:
        si, n, spos = cands[ci]
        ci += 1
        if si <= prev_end_idx:
            continue   # a dashes row inside the previous table's body
        sep_last = si + n
        hi = si - (n + 1)
        # the next separator that starts after this one's own rows bounds this table's chain
        limit = npipe
        for sj, nj, _ in cands[ci:]:
            hj = sj - (nj + 1)
            if sj > sep_last and hj > sep_last:
                limit = max(hj, sep_last + 1)
                break
        header_ok = hi >= 0 and hi > prev_end_idx and not t[pipes[si - 1] + 1:pipes[si]].strip()
        if header_ok:
            header_ok = not any(_BREAK.search(gap(k)) for k in range(hi, si - 1))
        if header_ok and hi - 1 > prev_end_idx and not _BREAK.search(gap(hi - 1)) and _BREAK.search(t[pipes[si - 1] + 1:pipes[si]]):
            # line form (the header's own line ends before the separator): a cell sits left of its first pipe on that same line, so the header
            # is wider than the separator. In a flattened passage text before the header may hold pipes of its own prose, so it is not judged.
            header_ok = False
        start_idx = hi if header_ok else si
        # chain: pipes reachable from the separator's last pipe through cell-like gaps (whitespace anywhere, or text without a line break)
        j = sep_last
        while j + 1 < limit:
            g = gap(j)
            if not g.strip() or not _BREAK.search(g):
                j += 1
            else:
                break
        chain_end = j
        # rows of exactly n cells
        rows: list[list[str]] = []
        k = sep_last
        bad = not header_ok
        while k + 1 <= chain_end:
            if gap(k).strip():
                break                       # text between two pipes where a row boundary must be: the table ended
            if k + 1 + n > chain_end:
                bad = True                  # not enough pipes left for a whole row
                break
            cells = []
            for c in range(n):
                g = gap(k + 1 + c)
                if _BREAK.search(g):
                    bad = True
                    break
                cells.append(" ".join(g.split()))
            if bad:
                break
            rows.append(cells)
            k += 1 + n
        if k != chain_end:
            bad = True                      # pipes left over after the last whole row
        run_start, run_end = pipes[start_idx], pipes[chain_end] + 1
        if not bad and not rows:
            if chain_end == sep_last:
                prev_end, prev_end_idx = run_end, chain_end   # header and separator only: nothing to read, nothing lost
                covered.append((run_start, run_end))
                continue
            bad = True
        covered.append((run_start, run_end))
        if bad:
            out.unreadable.append(t[run_start:run_end])
        else:
            hdr = [" ".join(gap(x).split()) for x in range(hi, si - 1)]
            out.tables.append((hdr, rows, _caption(t[prev_end:pipes[hi]])))
        prev_end, prev_end_idx = run_end, chain_end

    # pipe-led blocks without a separator row (line form only): header = first line, as before T-361
    lines, off, pos = [], [], 0
    for ln in t.split("\n"):
        lines.append(ln)
        off.append(pos)
        pos += len(ln) + 1
    cov_i = 0

    def is_covered(o: int) -> bool:
        nonlocal cov_i
        while cov_i < len(covered) and covered[cov_i][1] <= o:
            cov_i += 1
        return cov_i < len(covered) and covered[cov_i][0] <= o
    covered.sort()
    i, extra = 0, []
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("|") and not is_covered(off[i] + (len(lines[i]) - len(lines[i].lstrip()))):
            j, blk = i, []
            while j < len(lines) and lines[j].strip().startswith("|") and not is_covered(off[j] + (len(lines[j]) - len(lines[j].lstrip()))):
                if not (_SEP_LINE.fullmatch(lines[j].strip()) and "-" in lines[j]):
                    blk.append(_cells_of_line(lines[j]))
                j += 1
            k = i - 1
            while k >= 0 and not lines[k].strip():
                k -= 1
            cap = lines[k] if k >= 0 and not lines[k].strip().startswith("|") else ""
            if len(blk) >= 2 and len(out.tables) < MAX_TABLES:
                out.tables.append((blk[0], blk[1:], cap))
            extra.append((off[i], off[j - 1] + len(lines[j - 1])))
            i = j
        else:
            i += 1
    # prose: the text outside every pipe run, by line
    spans = sorted(covered + extra)
    pieces, cur = [], 0
    for a, b in spans:
        if a > cur:
            pieces.append(t[cur:a])
        cur = max(cur, b)
    pieces.append(t[cur:])
    out.prose = [ln for ln in "\n".join(pieces).split("\n") if ln.strip() and not ln.strip().startswith("|")][:300]
    return out
