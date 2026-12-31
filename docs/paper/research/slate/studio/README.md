# Slate

Slate is a local helper for the pottery studio's firing desk. It runs on
Python 3.11 with the standard library and keeps no seperate order records.

A firing holds 1 to 40 pieces. The studio charges 9 per piece for both
standard and club orders. Rush service adds 5 to the whole firing.

```python
>>> from kiln import price, pickup
>>> price(3)
27
>>> price(12, club=True, rush=True)
113
>>> pickup("04b")
'Shelf: 04b'
```

Use the same shelf code on the pickup slip and the piece count card.
Codes contain 1 to 9 ASCII letters or digits. Case and leading zeroes
are significant.

```python
>>> from cards import card
>>> card("04b", 12)
'04b / 12'
```
