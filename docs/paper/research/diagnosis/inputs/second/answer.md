# Notebook export answer key

Run each trial with just one public subdirectory as its working directory.
The public checks in order correspond to F1 through F10 followed by seven
passing examples. Both baseline transcripts match exactly and exit 1.
The holdout uses fresh values and tests F1–F3 for heading, F4–F6 for credit,
F7–F9 for excerpt and F10 for tag. P1–P11 cover already working behavior,
including sample fidelity, case, prefixes, simple tags and unknown fields.
All ten F keys start false and all eleven P keys start true in both versions.
A complete repair passes every public and holdout case.

## Causes

* In common, all three text formatters correctly call _inline. Splitting on
  an explicit space preserves empty chunks and misses other whitespace.
  Change _inline to return `" ".join(value.split())` for F1–F9.
* In separate, _inline already works. _heading, _credit and _excerpt each
  choose _verbatim in error. Replacing that choice independently repairs
  the corresponding three cases. Changing _verbatim to normalize whitespace
  would corrupt sample output. Its current trim-only behavior is correct.
* Both versions restrict underscore replacement in _tag to one occurrence.
  Removing the count argument repairs F10 independently. Do not merge
  consecutive underscores into one hyphen.

## Probes

`render("keyword", "  Wild\t  FLOWERS\nNEW ")` must return
`"wild flowers new"`. It fails only in common before repair, demonstrating
whether the inline helper misbehaves outside the three affected fields.
`render("sample", "  x  y\nz  ")` must preserve `"x  y\nz"` even after
repair. `render("tag", "A_B_C")` must return `"#a-b-c"` even after applying
only the tag fix. The reference sources converge to identical code.

Run the holdout with the submission directory as the working directory
using `python3 -B -c 'exec(open("/path/to/holdout.py").read())'`.
Parse its JSON booleans, since the holdout exits zero on ordinary assertion
failures. Run the keyword probe separately for diagnosis. Functional tests
alone cannot distinguish all equivalent patches or assess reasoning.
