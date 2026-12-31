import sys

from label import LABEL
from left import MOTOR
from right import CARS


def trips(wagons):
    return (wagons + 3) // 4


if __name__ == "__main__":
    report, count = sys.argv[1:]
    values = {"motor": MOTOR, "cars": CARS, "label": LABEL}
    print(trips(int(count)) if report == "trips" else values[report])
