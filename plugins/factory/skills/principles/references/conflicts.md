# Principle conflicts

A conflict is two principles that cannot both hold for some change. Raise every one (factory
principles 1 and 7); the director decides.

## Kinds

- **Factory against project:** a candidate contradicts a principle in
  `../../../references/principles.md`.
- **Project against project:** a candidate contradicts an active `principle` entry.
- **Change against record:** a requested change hits a principle active specs cite. Name the specs.

## Raise it

One question per conflict: both sides by id or number, quoted, your recommendation and why.

## Director defers

Record it pending (a pending entry binds no run):

```bash
factory intent append --type principle --source developer --pending --text "<candidate>. Conflicts with <factory principle N or I<n>>; awaiting decision."
```

## Director answers

- Keep the candidate: append it active, superseding the pending entry and any project principle
  it overrides.
- Keep the factory principle: append a `decision` entry recording that, superseding the pending
  entry.
- A project cannot switch off a factory principle. An exception is a `decision` entry naming
  the factory principle and the scope of the exception.
