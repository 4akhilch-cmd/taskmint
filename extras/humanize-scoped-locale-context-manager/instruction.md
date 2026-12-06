# Add `override` Context Manager and `get_locale` Helper to `humanize.i18n`

Multi-tenant services and test suites frequently need to switch `humanize` locales for a single block without leaking thread-local state or manually tracking prior locales. Adding `humanize.i18n.override` and `humanize.i18n.get_locale` provides exception-safe, nestable, thread-local locale scoping and inspection.

## Public interface

Defined in `humanize.i18n` and included in `humanize.i18n.__all__`:

- `humanize.i18n.get_locale() -> str | None`:
  - Returns the active locale name for the current thread, or `None` when no non-English translation is active.
- `humanize.i18n.override(locale: str | None, path: str | os.PathLike[str] | None = None) -> AbstractContextManager[gettext.NullTranslations]`:
  - Context manager that temporarily activates `locale` (searching `path` if given, or deactivating when `locale` is `None` or starts with `"en"`) for the current thread and restores the previous locale upon exit.

## Requirements

**R1. Inspecting the active locale with `get_locale()`.**
- In a fresh thread and after `humanize.i18n.deactivate()`, `get_locale()` returns `None`.
- After `humanize.i18n.activate(locale, path=...)` succeeds for a non-English locale (e.g. `"fr_FR"`), `get_locale()` returns that exact locale string (`"fr_FR"`).
- Calling `activate(None)` or `activate("en")` / `activate("en_US")` leaves `get_locale()` returning `None`, matching existing English/default deactivation semantics.

**R2. Scoped activation and yielded translation.**
- Entering `with humanize.i18n.override(locale, path=path) as trans:` activates `locale` using the same lookup semantics as `activate(locale, path=path)` and binds `trans` to the active translation object (`gettext.NullTranslations` or `gettext.GNUTranslations`, identical to `humanize.i18n.get_translation()`).
- Inside the block, `get_locale()`, `get_translation()`, `decimal_separator()`, `thousands_separator()`, and formatting functions reflect the overridden locale.
- Passing `locale=None` (or an `"en"`-prefixed locale) temporarily deactivates translations inside the block (`get_locale() is None`, `decimal_separator() == "."`, `thousands_separator() == ","`).

**R3. Restoration on normal exit and manual inner changes.**
- Exiting an `override()` block restores the exact locale that was active immediately before entering that block, including restoring the deactivated state (`None`) if no locale was active beforehand, and restoring a previously active non-English locale (including one originally loaded from a custom `path`).
- Even if code inside the `with` block calls `activate(...)` or `deactivate()` directly, exiting the `with` block still restores the pre-entry locale.

**R4. Arbitrary nesting and exception safety.**
- Nested `override()` blocks restore each enclosing locale in strict LIFO order as each inner block exits.
- If an exception is raised inside an `override()` block (at any nesting depth), the exception propagates unchanged while the pre-entry locale is still restored.

**R5. Thread isolation.**
- `get_locale()` and `override()` operate strictly on thread-local state: entering or exiting `override()` in one thread never changes `get_locale()`, `get_translation()`, or separator values observed in another thread.

**R6. Error handling on invalid locales.**
- If activating `locale` inside `override(locale, path=path)` fails (for example, an unavailable locale raises `FileNotFoundError`), the error propagates without entering the `with` body and without altering or corrupting the previously active locale in the calling thread.

## Examples

```python
import humanize
from humanize import i18n

assert i18n.get_locale() is None

with i18n.override("fr_FR", path=locale_dir) as trans:
    assert i18n.get_locale() == "fr_FR"
    assert i18n.decimal_separator() == ","
    assert i18n.thousands_separator() == " "
    with i18n.override(None):
        assert i18n.get_locale() is None
        assert i18n.decimal_separator() == "."
    assert i18n.get_locale() == "fr_FR"

assert i18n.get_locale() is None
```

## Constraints

- Existing public behavior must not change except as specified above.
- All existing tests must continue to pass without modifying any existing tests.
- Introduce no new runtime dependencies.
