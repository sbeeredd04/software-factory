"""The waiting list for plots."""

from __future__ import annotations

from plotshare.model import Application, Member, Plot


def ordered(applications: list[Application]) -> list[Application]:
    """Applications in the order plots are offered: earliest application first, and on
    the same day the lower member number first."""
    return sorted(applications, key=lambda app: (app.applied, app.member))


def suits(app: Application, plot: Plot) -> bool:
    """Someone who asked for raised beds only gets a raised plot; anyone else takes any plot."""
    return plot.raised or not app.wants_raised


def offer(applications: list[Application], plot: Plot,
          members: dict[int, Member]) -> Application | None:
    """The application that is offered plot: the first suitable one in waiting-list order."""
    for app in ordered(applications):
        if app.member not in members or members[app.member].holds_plot:
            continue
        if suits(app, plot):
            return app
    return None
