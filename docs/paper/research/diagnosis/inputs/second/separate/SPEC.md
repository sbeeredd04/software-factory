# Notebook export

`app.render(field, value)` returns the plain-text representation of one field.
Both arguments are strings. Field names are case-sensitive. An unknown field
raises `KeyError`. Preserve the public interface and all six field types.

| Field | Output |
| --- | --- |
| heading | `## ` followed by the inline text |
| credit | `By ` followed by the inline text |
| excerpt | `> ` followed by the inline text |
| keyword | Inline text converted to lowercase |
| sample | Original text with only its leading and trailing whitespace stripped |
| tag | Strip surrounding whitespace, lowercase the name, convert each underscore to a hyphen and prepend `#` |

Inline text strips surrounding whitespace and replaces each internal run of
whitespace with one ordinary space. Use Python's Unicode whitespace rules.
Keep punctuation and case unless the table calls for a change. Prefixes include
one trailing space even when the inline text is empty. Tag names are nonempty
and contain only ASCII letters, digits and underscores.

Run `python3 check.py` to check examples. The table defines the behavior for
other inputs as well.
