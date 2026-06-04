# Report LaTeX templates

Reusable LaTeX style for Lean-vacuity reports — the same look used by the project
paper and the per-repo reports, factored out so you can drop it into a new report or
project. The macros follow the `\leanid` idiom from TNLean / MIPStarRE.

## Files

| File | What it is |
|------|------------|
| `vacuity-colors.tex` | Palette colours: severity, confidence, and the `leanink`/`fileink`/link inks. |
| `vacuity-commands.tex` | The code macros: `\code{}`, `\leanid{}`, `\filename{}`, `\conftag{}{}`. |
| `vacuity-preamble.tex` | Packages + colored-link/cleveref/microtype setup; `\input`s the two above. |
| `report-template.tex` | A minimal report skeleton — copy this and fill it in. |
| `.chktexrc` | ChkTeX config (treats the code macros as verbatim) so a report lints clean. |

## The three code macros

- `\code{def NP := P}` — inline Lean expression or keyword.
- `\leanid{p\_equals\_np}` — a Lean **declaration** name (indigo).
- `\filename{vacuity/palette.py}` — a file name or path (teal).

## Use it

In a new document, after `\documentclass`:

```latex
\documentclass[11pt]{article}
\input{vacuity-preamble.tex}   % loads packages + vacuity-colors.tex + vacuity-commands.tex
\begin{document}
\leanid{p\_equals\_np} is \code{def P\_equals\_NP : Prop := True}.
\end{document}
```

Compile from this directory so the relative `\input`s and `.chktexrc` are found
(`pdflatex report-template.tex`; `chktex report-template.tex`). To use elsewhere, copy
the four `.tex` files (and `.chktexrc`) together, or add this directory to `TEXINPUTS`.

## Single source of truth

These files are **generated** by `scripts/make_templates.py` from
`vacuity/report_tex.py` (the `STYLE_*` pieces) and `vacuity/palette.py` (colours) — the
same source the report generator uses. To restyle, edit those and re-run the script;
do not hand-edit the generated `.tex` here (copy them out first if you want to fork).
