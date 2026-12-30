# The three lines

What [section 5.5 of the paper](intent-study.md#55-three-lines-instead-of-a-system) tested instead of sstack. Copy them into the `CLAUDE.md` of your project, or of your home folder.

```markdown
# Working with me

- Before the first edit for a request, list the choices it leaves open that I would notice, numbered, each with your pick, and wait for my answer. No such choice: build at once. If I tell you to go on alone, build, and end with that list.
- End with a numbered list of what you decided that I did not agree to: assumptions, limits you added, earlier tests that no longer hold.
- When I state a rule that will still hold after this request, write it into RULES.md in general words before you build. Read RULES.md before you change behaviour: it wins over existing code.
```

Measured on 24 one-line requests in small Python projects, with a simulated person who knew what they wanted: 22 sessions stopped with a list, 18 first deliveries were right, against 0 and 3 without the lines. In a repeat, without a larger model that the first runs could ask, it was the same with the lines, and 6 and 7 without. On 12 pairs of tickets a rule said in passing in the first was on file after 12 and followed in 12, against 6 without.

Not measured: a large project, a real person, another family of models.
