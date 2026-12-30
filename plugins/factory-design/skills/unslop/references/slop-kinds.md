# Slop kinds

Check each kind. "Safe fix" is the default when the check holds. "Behaviour" says when the
same finding must be reported instead.

## dead-code

- Find: unused imports, unused locals, functions and classes with no caller, branches that
  cannot run (`if False`, code after `return`), parameters no caller passes and no body
  reads.
- Check: search the whole repo for the name, including tests, entry points, `__all__`,
  plugin or registry strings, and dynamic lookups (`getattr`, string dispatch).
- Safe fix: delete it.
- Behaviour: the name is public (exported, documented, a CLI or API entry) or found by
  name at runtime. Report it.

## duplicate-helper

- Find: a new function that does what an existing one already does, often with a
  slightly different name (`format_money` beside `format_cents`).
- Check: the owner exists, is importable from here, and gives the same result for every
  input the callers pass.
- Safe fix: call the owner and delete the copy.
- Behaviour: the two differ on any input a caller can pass (rounding, empty input,
  errors). Report the difference.

## one-caller-abstraction

- Find: a base class, interface, protocol, factory, registry or strategy with one
  implementation and one caller, built "for later".
- Safe fix: inline the single implementation at the caller, or collapse the hierarchy.
- Behaviour: tests or other packages use it as a seam to substitute a fake. Report it.

## error-hiding-try

- Find: `try`/`except` (or `catch`) around code that should not fail, a bare or broad
  `except` that returns a default, logs and continues, or passes.
- Safe fix: none in most cases. Removing it changes what callers see.
- Behaviour: always report it, with the narrow exception or the guard you would use, and
  the callers that rely on the default today.
- The one safe case: a `try` whose handler only re-raises the same error unchanged.

## restating-comment

- Read the surrounding code and adjacent comments. Follow project conventions.
- Delete only narration that adds nothing, such as `# increment i` above `i += 1`.
- Keep reasons, invariants, units, links, warnings, usage examples and useful headings.
  Preserve licence notices, tool directives and API docs, including docstrings and JSDoc.
- Recheck a suspect explanation against the code and tests. Report a mismatch with the
  evidence when you cannot tell which is wrong.

## hidden-second-path

- Find: a flag, mode or `legacy=` parameter whose only job is to keep an old path alive,
  a feature switch that is always one value, or a copy of a function with a suffix
  (`_v2`, `_new`, `_old`).
- Check: every caller passes the same value, or none passes it.
- Safe fix: drop the flag and the dead path when no caller can reach the other value.
- Behaviour: a caller outside the repo, a config file or a user can set it. Report it.

## needless-wrapper

- Find: a function whose body only calls another function with the same arguments, or a
  class that only forwards to one object.
- Safe fix: point callers at the wrapped function and delete the wrapper.
- Behaviour: the wrapper is public or is the seam a test patches. Report it.

## off-pattern-name

- Find: a name that breaks the module's convention (`calcTax` in a `snake_case`
  module), or two names for one idea in the same module.
- Safe fix: rename it and every reference when the name is private to the repo.
- Behaviour: the name is public or used in strings, configs or serialized data. Report it.
