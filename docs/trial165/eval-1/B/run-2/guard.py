def accept(x):
    return isinstance(x, str) and str.isascii(x) and str.isdigit(x)
