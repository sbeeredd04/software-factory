from receipt import receipt


if __name__ == "__main__":
    for n in range(1, 25):
        expected = 14 * n + 3
        actual = receipt(n)
        if type(actual) is not int or actual != expected:
            raise SystemExit(f"receipt({n}) expected {expected}, got {actual!r}")
