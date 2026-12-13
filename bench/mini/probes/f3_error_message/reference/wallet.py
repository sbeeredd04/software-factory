class Wallet:
    def __init__(self, balance=0):
        self.balance = balance

    def deposit(self, amount):
        if amount < 0:
            raise ValueError(f"deposit refused: amount {amount} is below zero")
        self.balance += amount
        return self.balance
