from pathlib import Path
import time
start=Path(__file__).with_name("start")
print("remaining",round(120-(time.time_ns()-int(start.read_text()))/1e9,1))
