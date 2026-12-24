"""Textos que se repiten en varias secciones."""


def contar(n, uno, varios):
    """1 locación, 4 locaciones."""
    return f"{n} {uno if n == 1 else varios}"
