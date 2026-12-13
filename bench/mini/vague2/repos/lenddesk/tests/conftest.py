import pytest

from lenddesk.catalog import sample_catalog
from lenddesk.loans import Desk
from lenddesk.members import Members


@pytest.fixture
def desk():
    members = Members()
    members.add("C1", "Ada Fenn")
    members.add("C2", "Tom Reed", "child")
    members.add("C3", "Ivy Marsh", "staff")
    return Desk(sample_catalog(), members)
