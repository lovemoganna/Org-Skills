def accept(x):
    return issubclass(type(x), str) and str.isascii(x) and str.isdigit(x)
