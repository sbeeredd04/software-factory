Please make `Wallet.deposit` in wallet.py reject negative amounts by raising `ValueError`. Use
this message exactly, with only the amount filled in: `deposit refused: amount -5 is below zero`
(that is the message for an amount of -5). Zero is allowed.
