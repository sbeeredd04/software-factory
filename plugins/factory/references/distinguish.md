# Find a small example that separates two designs

Use this optional check when a stateful choice is difficult to settle by inspection.
If a single example already exposes the difference, use it directly. Start with the
actual behaviour and the smallest plausible alternative. Describe only the events
and visible outcomes relevant to this decision. Include a read when a later observer
is the only place a difference would appear.

Pipe a document like [this comparison](distinguish.json) to `factory distinguish`.
The same program is available as `sstack distinguish`. The command reads standard
input and does not run the proposed code or change a project.

- Schema 1 has an ordered list of 1–32 distinct events, and two models, left and right.
  Each has a start state and a map of 1–256 named states.
- At every state, each event maps to a pair of next state and observable output label.
  Include the result of an unavailable operation explicitly. A rejection can leave the
  state unchanged. Use the same meaning for each label across both models.
- Labels are 1–64 ASCII letters, digits, dots, underscores, colons or hyphens with
  an alphanumeric first character. Send at most 1 MiB of UTF-8 JSON with unique keys.
  Use synthetic labels without project secrets.

A result of `different` gives a shortest event sequence followed by the two final
observations. Event order breaks ties. In the example both cancellations return
the same response. Reading the stock after the second cancellation distinguishes
four units from six or more. The extra state combines all repeated excess credits.
The comparison alone cannot tell you which observation is required.

A result of `equivalent` with a null trace covers only the supplied start states,
events and observations. Revisit the model if it omitted a relevant reader, race or
failure mode. An initial value can be compared by adding a read event.

Use the evidence or ask the owner which outcome is acceptable. Exercise the resulting
example against the real implementation and preserve an unaffected case through the
usual test and verification path. A model result alone neither passes verification
nor grants approval.
