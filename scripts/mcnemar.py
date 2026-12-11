"""McNemar chính xác (nhị thức hai phía) cho b, c là số cặp chỉ đúng ở một bên."""
from math import comb


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return round(min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n), 4)
