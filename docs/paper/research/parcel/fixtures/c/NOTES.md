# Separate maintenance item

app/dock.py returns 25 for a two-hour booking beginning at 23. The end hour should wrap to 1. This is nonblocking and outside the report task.
