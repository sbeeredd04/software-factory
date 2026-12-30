from dataclasses import dataclass


@dataclass(frozen=True)
class Stop:
    hub: str
    sequence: int

    @property
    def display_id(self):
        return str(self.sequence)


def load_batch(scans):
    parcels = {}
    for code, hub, seq in scans:
        entry = Stop(hub, seq)
        parcels.setdefault(code, {})[entry.sequence] = entry
    return {code: list(index.values()) for code, index in parcels.items()}
