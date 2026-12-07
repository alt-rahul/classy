"""Rate-ratio statistics (instructions as Poisson events). Conditional on n = d + b, d ~ Bin(n, p), p = r Cd / (r Cd + Cb).
python3 -I stat.py d Cd b Cb   -> point ratio, 90% two-sided interval for r, P(D <= d | r = 1.5), P(D >= d | r = 1)"""
import sys, math


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))


def ratio_ci(d, Cd, b, Cb, a=0.05):
    n = d + b

    def p_of(r): return r * Cd / (r * Cd + Cb)

    def solve(f, lo=1e-4, hi=1e4):
        for _ in range(200):
            mid = math.sqrt(lo * hi)
            if f(mid): hi = mid
            else: lo = mid
        return math.sqrt(lo * hi)
    # upper: smallest r with P(D <= d | r) <= a ; lower: largest r with P(D >= d | r) <= a
    up = solve(lambda r: binom_cdf(d, n, p_of(r)) <= a)
    lo = 0.0 if d == 0 else solve(lambda r: 1 - binom_cdf(d - 1, n, p_of(r)) > a)
    return lo, up


if __name__ == '__main__':
    d, Cd, b, Cb = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
    n = d + b
    pt = (d / Cd) / (b / Cb) if b else float('inf')
    lo, up = ratio_ci(d, Cd, b, Cb)
    p15 = binom_cdf(d, n, 1.5 * Cd / (1.5 * Cd + Cb))
    p3 = binom_cdf(d, n, 3 * Cd / (3 * Cd + Cb))
    p1 = 1 - binom_cdf(d - 1, n, Cd / (Cd + Cb)) if d else 1.0
    print('rates: %.2f vs %.2f per CPU-h; ratio %.2f, 90%% CI [%.2f, %.2f]; P(D<=d | r=1.5) %.3f; P(D<=d | r=3) %.4f; P(D>=d | r=1) %.3f' % (
        d / Cd * 3600, b / Cb * 3600, pt, lo, up, p15, p3, p1))
