# Run Notes (new-13)

- **Model used**: Gemini 4 Neon (Medium)
- **Minutes per task**:
  - `click-help-theme-sgr-wrapping`: ~18 minutes (19:46–20:04)

## Ambiguous `TASK.md` sentences

1. > "Eight optional attributes, each `collections.abc.Mapping[str, typing.Any] | None = None`, holding keyword arguments for `click.style(...)` (`fg`, `bg`, `bold`, `dim`, `underline`, `overline`, `italic`, `blink`, `reverse`, `strikethrough`)."
   > "At `HelpTheme(...)` construction, each non-`None` slot must be a `Mapping` of valid `click.style` kwargs: non-mappings or unknown kwargs (including `"text"`) raise `TypeError`"
   - `click.style` also accepts `reset: bool = True`, which is omitted from the 10-key parenthetical list and not explicitly mentioned alongside `"text"`. Treated the 10 listed keys as the exact allowlist (rejecting `reset` with `TypeError` to prevent unclosed style bleed).

2. > "Empty lines (including paragraph separators under `preserve_paragraphs=True` and empty lines inside `\b` blocks) stay completely empty with zero ANSI codes."
   - In Click's `wrap_text(..., preserve_paragraphs=True)`, empty lines (`""`) split paragraphs (`if not line: _flush_par()`), so literal empty lines do not remain inside a single `\b` block unless `TextWrapper.indent_only` is called directly. Handled empty lines cleanly in both paragraph separators and `TextWrapper.indent_only_lines`.
