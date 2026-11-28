`slugify("Hello,  World!")` in textutil.py returns `"hello---world-"`. It should return
`"hello-world"`: every run of characters that are not a-z or 0-9 becomes one hyphen, and
there is no hyphen at the start or end. Fix it and keep the existing tests passing.
