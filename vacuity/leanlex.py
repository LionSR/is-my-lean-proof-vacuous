"""Lightweight, comment/string-aware lexing of Lean 4 source.

This is *not* a real Lean parser — it is a robust, dependency-free tokenizer that
masks comments and string literals (regular, raw, and interpolated) and then
extracts top-level declaration headers (their binders, type/conclusion, and the
right-hand side value). It is deliberately conservative: it would rather miss a
declaration than mis-attribute source it cannot confidently slice.

The masking primitives are ported from the user's battle-tested
``audit_conclusion_shaped_hypotheses.py`` / ``lean_header_utils.py`` in the
MIPStarRE project and extended to cover ``def``/``abbrev``/``axiom``/``opaque``/
``instance``/``example`` and to capture the value after ``:=``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

OPEN_TO_CLOSE = {"(": ")", "{": "}", "[": "]", "⦃": "⦄"}
CLOSE_TO_OPEN = {v: k for k, v in OPEN_TO_CLOSE.items()}


def line_number(text: str, offset: int) -> int:
    """One-based line number of ``offset`` in ``text``."""
    return text.count("\n", 0, offset) + 1


def identifier_char(ch: str) -> bool:
    """Whether ``ch`` can continue a Lean identifier-like token."""
    return ch.isalnum() or ch in "_?'!"


def starts_keyword(text: str, pos: int, keyword: str) -> bool:
    """Whether ``keyword`` starts at ``pos`` as a standalone token."""
    if not text.startswith(keyword, pos):
        return False
    before_ok = pos == 0 or not identifier_char(text[pos - 1])
    after = pos + len(keyword)
    after_ok = after >= len(text) or not identifier_char(text[after])
    return before_ok and after_ok


def advance_depth(ch: str, stack: list[str]) -> None:
    if ch in OPEN_TO_CLOSE:
        stack.append(ch)
    elif ch in CLOSE_TO_OPEN and stack and stack[-1] == CLOSE_TO_OPEN[ch]:
        stack.pop()


# --------------------------------------------------------------------------- #
# Comment / string masking
# --------------------------------------------------------------------------- #
def _skip_block_comment(text: str, start: int) -> int | None:
    depth = 1
    i = start + 2
    while i < len(text) - 1:
        if text.startswith("/-", i):
            depth += 1
            i += 2
            continue
        if text.startswith("-/", i):
            depth -= 1
            i += 2
            if depth == 0:
                return i
            continue
        i += 1
    return None


def _skip_string_literal(text: str, start: int) -> int:
    i = start + 1
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == '"':
            return i + 1
        i += 1
    return i


def _raw_string_hash_count(text: str, start: int) -> int | None:
    if start >= len(text) or text[start] != "r":
        return None
    if start > 0 and identifier_char(text[start - 1]):
        return None
    i = start + 1
    while i < len(text) and text[i] == "#":
        i += 1
    if i < len(text) and text[i] == '"':
        return i - start - 1
    return None


def _skip_raw_string_literal(text: str, start: int) -> int | None:
    hash_count = _raw_string_hash_count(text, start)
    if hash_count is None:
        return None
    closing = '"' + ("#" * hash_count)
    end = text.find(closing, start + 2 + hash_count)
    if end == -1:
        return None
    return end + len(closing)


def _is_interp_start(text: str, start: int) -> bool:
    if start > 0 and identifier_char(text[start - 1]):
        return False
    return any(text.startswith(p, start) for p in ('s!"', 'm!"', 'f!"'))


def _skip_interp_expr(text: str, start: int) -> int | None:
    depth = 1
    i = start + 1
    while i < len(text):
        if text.startswith("--", i):
            nl = text.find("\n", i + 2)
            if nl == -1:
                return None
            i = nl + 1
            continue
        if text.startswith("/-", i):
            end = _skip_block_comment(text, i)
            if end is None:
                return None
            i = end
            continue
        se = _skip_string_like(text, i)
        if se is not None:
            i = se
            continue
        if text[i] == "{":
            depth += 1
            i += 1
            continue
        if text[i] == "}":
            depth -= 1
            i += 1
            if depth == 0:
                return i
            continue
        i += 1
    return None


def _skip_interp_string(text: str, start: int) -> int | None:
    if not _is_interp_start(text, start):
        return None
    i = start + 3
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == "{":
            end = _skip_interp_expr(text, i)
            if end is None:
                return None
            i = end
            continue
        if text[i] == '"':
            return i + 1
        i += 1
    return None


def _skip_string_like(text: str, start: int) -> int | None:
    """Offset after a regular, raw, or interpolated Lean string starting at ``start``."""
    end = _skip_interp_string(text, start)
    if end is not None:
        return end
    end = _skip_raw_string_literal(text, start)
    if end is not None:
        return end
    if start < len(text) and text[start] == '"':
        return _skip_string_literal(text, start)
    return None


def _spaces_preserving_newlines(fragment: str) -> str:
    return "".join("\n" if ch == "\n" else " " for ch in fragment)


def mask_noncode(text: str) -> str:
    """Replace comments and string literals with spaces, preserving offsets/lines."""
    chunks: list[str] = []
    i = 0
    while i < len(text):
        se = _skip_string_like(text, i)
        if se is not None:
            chunks.append(_spaces_preserving_newlines(text[i:se]))
            i = se
            continue
        if text.startswith("--", i):
            nl = text.find("\n", i + 2)
            end = len(text) if nl == -1 else nl
            chunks.append(_spaces_preserving_newlines(text[i:end]))
            i = end
            continue
        if text.startswith("/-", i):
            end = _skip_block_comment(text, i)
            if end is None:
                chunks.append(_spaces_preserving_newlines(text[i:]))
                break
            chunks.append(_spaces_preserving_newlines(text[i:end]))
            i = end
            continue
        chunks.append(text[i])
        i += 1
    return "".join(chunks)


def _skip_attribute_block(text: str, start: int) -> int | None:
    if not text.startswith("@[", start):
        return None
    depth = 1
    i = start + 2
    while i < len(text):
        if text[i] == "[":
            depth += 1
        elif text[i] == "]":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return None


def mask_attributes(text: str) -> str:
    chunks: list[str] = []
    i = 0
    while i < len(text):
        if text.startswith("@[", i):
            end = _skip_attribute_block(text, i)
            if end is not None:
                chunks.append(_spaces_preserving_newlines(text[i:end]))
                i = end
                continue
        chunks.append(text[i])
        i += 1
    return "".join(chunks)


def find_top_level_char(text: str, target: str) -> int | None:
    """First top-level occurrence of single char ``target`` (comment/string aware)."""
    stack: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "-" and i + 1 < len(text) and text[i + 1] == "-":
            nl = text.find("\n", i + 2)
            if nl == -1:
                return None
            i = nl + 1
            continue
        if ch == "/" and i + 1 < len(text) and text[i + 1] == "-":
            end = _skip_block_comment(text, i)
            if end is None:
                return None
            i = end
            continue
        se = _skip_string_like(text, i)
        if se is not None:
            i = se
            continue
        if ch == target and not stack:
            return i
        advance_depth(ch, stack)
        i += 1
    return None


def find_top_level_token(text: str, token: str, start: int = 0) -> int | None:
    """First top-level occurrence of multi-char ``token`` (comment/string aware)."""
    stack: list[str] = []
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "-" and i + 1 < len(text) and text[i + 1] == "-":
            nl = text.find("\n", i + 2)
            if nl == -1:
                return None
            i = nl + 1
            continue
        if ch == "/" and i + 1 < len(text) and text[i + 1] == "-":
            end = _skip_block_comment(text, i)
            if end is None:
                return None
            i = end
            continue
        se = _skip_string_like(text, i)
        if se is not None:
            i = se
            continue
        if not stack and text.startswith(token, i):
            return i
        advance_depth(ch, stack)
        i += 1
    return None


_FORALL_RE = re.compile(r"^forall\b")


def _strip_foralls(text: str) -> str:
    """Strip leading ∀/`forall` binder prefixes from a conclusion."""
    s = text.strip()
    for _ in range(12):
        s = s.strip()
        if s.startswith("∀") or _FORALL_RE.match(s):
            comma = find_top_level_char(s, ",")
            if comma is None:
                break
            s = s[comma + 1:]
            continue
        break
    return s.strip()


def conclusion_after_arrows(text: str) -> str:
    """Return the final codomain after stripping leading ∀-binders and hypothesis arrows.

    A generic statement-parsing helper (used to split a theorem type into its
    conclusion). Comment/string aware via ``find_top_level_token``.
    """
    s = _strip_foralls(text)
    for _ in range(20):
        s = s.strip()
        arrow = find_top_level_token(s, "→")
        if arrow is None:
            arrow2 = find_top_level_token(s, "->")
            if arrow2 is None:
                break
            s = s[arrow2 + 2:]
            continue
        s = s[arrow + len("→"):]
    return s.strip()


def find_matching_group(text: str, start: int) -> int | None:
    """Closing offset for the bracket group opened at ``start`` (comment/string aware)."""
    opener = text[start]
    stack = [opener]
    i = start + 1
    while i < len(text):
        ch = text[i]
        if ch == "-" and i + 1 < len(text) and text[i + 1] == "-":
            nl = text.find("\n", i + 2)
            if nl == -1:
                return None
            i = nl + 1
            continue
        if ch == "/" and i + 1 < len(text) and text[i + 1] == "-":
            end = _skip_block_comment(text, i)
            if end is None:
                return None
            i = end
            continue
        se = _skip_string_like(text, i)
        if se is not None:
            i = se
            continue
        if ch in OPEN_TO_CLOSE:
            stack.append(ch)
        elif ch in CLOSE_TO_OPEN and stack and stack[-1] == CLOSE_TO_OPEN[ch]:
            stack.pop()
            if not stack:
                return i
        i += 1
    return None


# --------------------------------------------------------------------------- #
# Declaration extraction
# --------------------------------------------------------------------------- #
MODIFIER_RE = (
    r"(?:(?:@\[[^\]]*\]|private|protected|noncomputable|unsafe|partial|nonrec|"
    r"scoped|local|mutual)[ \t]+)*"
)
_DECL_RE = re.compile(
    r"(?m)^[ \t]*" + MODIFIER_RE +
    r"(theorem|lemma|def|abbrev|instance|example|axiom|constant|opaque|"
    r"structure|inductive|class)\b"
)
_NAME_RE = re.compile(r"[ \t]*([^\s:(){}\[\]⦃⦄]+)")
_BINDER_NAME_RE = re.compile(r"[^\s:,]+")


@dataclass(frozen=True)
class Binder:
    names: tuple[str, ...]
    delimiter: str  # one of ( { [ ⦃
    type_text: str
    line: int

    @property
    def name(self) -> str:
        return " ".join(self.names)


@dataclass(frozen=True)
class Decl:
    kind: str                 # theorem/lemma/def/abbrev/instance/example/axiom/...
    modifiers: tuple[str, ...]
    name: str                 # "" for anonymous example/instance
    binders: tuple[Binder, ...]
    type_text: str            # text after the top-level ':' (the conclusion / type)
    value_text: str           # text after the top-level ':=' (proof term / def body); "" if none
    file: str
    line: int
    doc: str = ""             # the `/-- … -/` docstring immediately preceding the decl

    @property
    def has_value(self) -> bool:
        return bool(self.value_text.strip())


def _extract_binders(prefix: str, *, file_text: str, file_start: int) -> tuple[Binder, ...]:
    binders: list[Binder] = []
    i = 0
    while i < len(prefix):
        if prefix.startswith("--", i):
            nl = prefix.find("\n", i + 2)
            if nl == -1:
                break
            i = nl + 1
            continue
        if prefix.startswith("/-", i):
            end = _skip_block_comment(prefix, i)
            if end is None:
                break
            i = end
            continue
        se = _skip_string_like(prefix, i)
        if se is not None:
            i = se
            continue
        if prefix[i] not in "({[⦃":
            i += 1
            continue
        end = find_matching_group(prefix, i)
        if end is None:
            break
        delimiter = prefix[i]
        body = prefix[i + 1:end].strip()
        if delimiter == "[":
            # instance-implicit: may be anonymous `[Foo X]`
            colon = find_top_level_char(body, ":")
            names = tuple(_BINDER_NAME_RE.findall(body[:colon])) if colon is not None else ()
            tt = body[colon + 1:].strip() if colon is not None else body
            binders.append(Binder(names, delimiter, tt, line_number(file_text, file_start + i)))
        else:
            colon = find_top_level_char(body, ":")
            if colon is not None:
                names = tuple(_BINDER_NAME_RE.findall(body[:colon].strip()))
                tt = body[colon + 1:].strip()
                if names and tt:
                    binders.append(Binder(names, delimiter, tt, line_number(file_text, file_start + i)))
        i = end + 1
    return tuple(binders)


def _find_header_end(text: str, start: int, limit: int) -> tuple[int, str]:
    """Return ``(offset, kind)`` of the header terminator within ``[start, limit)``.

    kind is "assign" if a top-level ``:=`` ends the header, or "decl"/"where"/"eof"
    if the region boundary / ``where`` ends it (axiom/opaque/structure or a `by`-less
    statement whose proof is elsewhere). ``let`` assignments are skipped so their
    inner ``:=`` does not terminate the header. Bounding by ``limit`` (the start of
    the next declaration) stops an axiom's value-less header from swallowing a later
    declaration's ``:=``.
    """
    stack: list[str] = []
    pending_let = False
    i = start
    limit = min(limit, len(text))
    while i < limit - 1:
        ch = text[i]
        if ch == "-" and text[i + 1] == "-":
            nl = text.find("\n", i + 2)
            if nl == -1:
                return len(text), "eof"
            i = nl + 1
            continue
        if ch == "/" and text[i + 1] == "-":
            end = _skip_block_comment(text, i)
            if end is None:
                return len(text), "eof"
            i = end
            continue
        se = _skip_string_like(text, i)
        if se is not None:
            i = se
            continue
        if not stack:
            if starts_keyword(text, i, "letI"):
                pending_let = True
                i += 4
                continue
            if starts_keyword(text, i, "let"):
                pending_let = True
                i += 3
                continue
            if starts_keyword(text, i, "where"):
                return i, "where"
            if text.startswith(":=", i):
                if pending_let:
                    pending_let = False
                    i += 2
                    continue
                return i, "assign"
        advance_depth(ch, stack)
        i += 1
    return limit, "decl"


_DOC_RE = re.compile(r"/--(.*?)-/", re.DOTALL)
_GAP_OK_RE = re.compile(r"^(?:\s|@\[[^\]]*\]|private|protected|noncomputable|unsafe|partial|nonrec|scoped|local)*$")


def _preceding_doc(text: str, doc_spans: list[tuple[int, int, str]], decl_start: int) -> str:
    """The `/-- … -/` docstring immediately preceding ``decl_start`` (only whitespace/
    attributes/modifiers may intervene), else ""."""
    best = ""
    for (s, e, body) in doc_spans:
        if e <= decl_start and _GAP_OK_RE.match(text[e:decl_start]):
            best = body.strip()
    return best


def parse_decls(text: str, *, file: str = "<memory>") -> list[Decl]:
    """Parse top-level declarations from Lean source text."""
    masked = mask_attributes(mask_noncode(text))
    doc_spans = [(m.start(), m.end(), m.group(1)) for m in _DOC_RE.finditer(text)]
    out: list[Decl] = []
    matches = list(_DECL_RE.finditer(masked))
    for mi, m in enumerate(matches):
        kind = m.group(1)
        region_end = matches[mi + 1].start() if mi + 1 < len(matches) else len(text)
        # Modifiers captured between line start and keyword.
        line_start = masked.rfind("\n", 0, m.start()) + 1
        mod_blob = masked[line_start:m.start()]
        modifiers = tuple(t for t in mod_blob.split() if t and not t.startswith("@["))

        after_kw = m.end()
        # Name (skip for `example`; optional for `instance`).
        name = ""
        name_end = after_kw
        if kind not in ("example",):
            nm = _NAME_RE.match(masked, after_kw)
            if nm and nm.group(1) not in (":", ":=", "(", "{", "[", "where"):
                name = nm.group(1)
                name_end = nm.end()

        header_end, end_kind = _find_header_end(text, name_end, region_end)
        # Split header into binders + type using top-level ':' located in the part
        # *after* the name. We slice from the MASKED text so trailing comments and
        # string literals never leak into the type/value passed to the analyzers.
        header_tail = masked[name_end:header_end]
        colon = find_top_level_char(header_tail, ":")
        if colon is not None:
            binders_text = header_tail[:colon]
            type_text = header_tail[colon + 1:].strip()
        else:
            binders_text = header_tail
            type_text = ""

        if end_kind == "assign":
            # value runs from after ':=' to the region boundary (next decl), trimmed
            # at any intervening section/namespace/command boundary.
            val_start = header_end + 2
            value_text = _value_until_next_decl(text, masked, val_start, region_end)
        else:
            value_text = ""

        binders = _extract_binders(binders_text, file_text=text, file_start=name_end)
        out.append(Decl(
            kind=kind,
            modifiers=modifiers,
            name=name,
            binders=binders,
            type_text=type_text,
            value_text=value_text,
            file=file,
            line=line_number(text, m.start()),
            doc=_preceding_doc(text, doc_spans, m.start()),
        ))
    return out


def _value_until_next_decl(text: str, masked: str, start: int, region_end: int) -> str:
    """Slice the value (RHS) from ``start`` to ``region_end``, trimmed at boundaries."""
    end_candidates = [region_end]
    for kw in ("\nsection", "\nnamespace", "\nend ", "\nend\n", "\n#", "\n@[", "\nopen ", "\nattribute "):
        idx = masked.find(kw, start)
        if idx != -1 and idx < region_end:
            end_candidates.append(idx + 1)
    end = min(end_candidates)
    return masked[start:end].strip()


def read_lean_files(root: Path, *, skip_dirs: tuple[str, ...] = (".lake", ".git", "build", ".worktrees")) -> list[Path]:
    """All ``*.lean`` files under ``root``, skipping build/vcs dirs."""
    out: list[Path] = []
    for p in sorted(root.rglob("*.lean")):
        if any(part in skip_dirs for part in p.parts):
            continue
        out.append(p)
    return out
