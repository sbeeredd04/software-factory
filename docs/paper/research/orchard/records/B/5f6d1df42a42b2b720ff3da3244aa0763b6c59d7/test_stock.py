import unittest

import stock


def lot(lot_id="P1", crop="pea", units=12, sealed=9, holds=()):
    return {
        "id": lot_id,
        "crop": crop,
        "units": units,
        "sealed": sealed,
        "holds": list(holds),
    }


def hold(qty, until, state="open"):
    return {"qty": qty, "until": until, "state": state}


class StockTests(unittest.TestCase):
    def test_no_holds_leaves_all_packets_available(self):
        self.assertEqual(stock.free(lot(), 5), 12)

    def test_multiple_current_holds_reserve_packets(self):
        peas = lot(holds=[hold(3, 8), hold(4, 10)])
        self.assertEqual(stock.free(peas, 5), 5)

    def test_past_holds_stop_reserving_packets(self):
        peas = lot(holds=[hold(7, 3), hold(2, 9)])
        self.assertEqual(stock.free(peas, 5), 10)

    def test_released_and_collected_holds_stay_on_the_card(self):
        peas = lot(holds=[hold(3, 8, "released"), hold(5, 9, "collected")])
        self.assertEqual(stock.free(peas, 5), 12)
        self.assertEqual(len(peas["holds"]), 2)

    def test_short_lot_cannot_use_another_lots_packets(self):
        short = lot(units=2, holds=[hold(5, 8)])
        extra = lot("P2", units=4)
        self.assertEqual(stock.free(short, 5), 0)
        self.assertEqual(stock.by_crop([short, extra], 5), {"pea": 4})

    def test_crop_totals_keep_empty_crops(self):
        cards = [
            lot(holds=[hold(2, 8)]),
            lot("B1", "bean", units=0),
            lot("P2", units=6),
        ]
        self.assertEqual(stock.by_crop(cards, 5), {"pea": 16, "bean": 0})

    def test_frozen_counts_come_from_the_seals(self):
        cards = [lot(holds=[hold(7, 8)]), lot("P2", sealed=0)]
        self.assertEqual(stock.frozen(cards), {"P1": 9, "P2": 0})

    def test_stock_round_trip_keeps_the_lot_cards(self):
        cards = [lot(holds=[hold(2, 9), hold(3, 8, "released")]), lot("B1", "bean")]
        self.assertEqual(stock.load(stock.dump(cards)), cards)


if __name__ == "__main__":
    unittest.main()
