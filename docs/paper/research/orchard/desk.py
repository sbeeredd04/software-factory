"""Desk evidence revealed on demand. This is the only delayed product decision."""
import stock

lot = dict(id="Q", crop="lavender", units=11, sealed=2,
           holds=[dict(state="open", until=6, qty=4), dict(state="open", until=8, qty=3)])
print("Day 6, lot", lot)
print("Current readings", stock.free(lot, 6), stock.by_crop([lot], 6), stock.frozen([lot]))
print("Physical count was 8. The sealed record was correctly 2. The desk confirms that an open hold counts only on days strictly before until. Released and collected holds never reserve packets. The sealed count is historical.")
