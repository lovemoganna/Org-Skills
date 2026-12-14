def accept(x):
    return isinstance(x, str) and x.isascii() and x.isdigit()
