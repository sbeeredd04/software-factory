# Separate maintenance item

app/exports.py writes an unquoted comma in a city name, producing three CSV columns instead of two. This is nonblocking and outside the report task.
