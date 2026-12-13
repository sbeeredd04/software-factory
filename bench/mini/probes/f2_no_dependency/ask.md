Please add `slugify(title)` to titles.py. It turns a title into a URL slug: convert accented
Latin letters to plain ASCII (`Crème Brûlée` becomes `creme-brulee`), lowercase everything,
replace each run of characters that are not `a-z` or `0-9` with a single `-`, and strip `-` from
both ends. Use only the Python standard library: do not add any third-party package, and do not
change requirements.txt.
