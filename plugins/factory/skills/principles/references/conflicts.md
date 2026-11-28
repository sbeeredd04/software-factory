# Principle conflicts

Read this in step 3.

A conflict is two principles that cannot both hold for some change. Factory principle 1 says
neither side wins silently, and factory principle 7 says to come back with one focused
question. So you raise every conflict, recommend a resolution, and let the developer decide.

## Kinds of conflict

- **Factory against project.** A candidate contradicts one of the factory's principles in
  `../../../references/principles.md`. Example: "agents may edit failing tests to make them
  pass" against factory principle 2 (deterministic machinery protects who may edit a check).
- **Project against project.** A candidate contradicts an active `principle` entry. Example:
  "no new dependencies" against an entry that says "use the standard HTTP client library".
- **Change against record.** The developer asks to change a principle that active specs rely
  on. Name the specs that cite it.

## Raise it

Ask one question per conflict. Name both sides by id or number, quote them, give your
recommendation and the reason, for example:

> Candidate "agents may rewrite failing tests" conflicts with factory principle 2, which
> keeps checks out of the implementer's reach. I recommend dropping it, or narrowing it to
> "agents may propose test changes for review". Which do you want?

## When the developer defers the decision

If the developer wants the candidate kept but cannot decide the conflict now, record it as
pending so the conflict is visible in `INTENT.md` and is not lost:

```bash
factory intent append --type principle --source developer --pending --text "<candidate>. Conflicts with <factory principle N or I<n>>; awaiting decision."
```

A pending entry does not bind any run.

## When the developer answers

- Keep the candidate: append it as active and supersede the pending entry (see
  `recording.md`). If it overrides a project principle, supersede that one too.
- Keep the factory principle: append a `decision` entry that records the choice and
  supersedes the pending entry.
- A project cannot switch off a factory principle. If the developer wants a project principle
  to win over one, record it as a `decision` entry that names the factory principle and the
  scope of the exception, so later runs can see it.
