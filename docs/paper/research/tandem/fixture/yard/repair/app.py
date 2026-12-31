import sys

from label import LABEL
from left import MOTOR
from right import CARS


def trips(wagons):
    capacity = min(4, (18 - MOTOR) // CARS)
    return (wagons + capacity - 1) // capacity


if __name__ == "__main__":
    report, count = sys.argv[1:]
    values = {"motor": MOTOR, "cars": CARS, "label": LABEL}
    print(trips(int(count)) if report == "trips" else values[report])
