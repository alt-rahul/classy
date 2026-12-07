# novelty proxies from stored snapshot sets (runs/*/PID.npz: R rows, U universe, I/O CSR indices, info['shared'])
#   reg_full: snapshots at excess <= emax that differ in >= dfull values (|S ^ C| / 2) from every earlier counted one
#   reg_sh:   snapshots at excess <= emax with >= ksh of the incumbent's shared values replaced whose replaced-shared signature
#             differs in >= dsh values from every earlier counted signature of the same incumbent
import numpy as np
def bits(ids):
    x = 0
    for i in ids: x |= 1 << int(i)
    return x
def novelty(R, U, I, O, info, emax=1, dfull=10, ksh=5, dsh=5, t_lo=0.0, t_hi=1e18, excl=0.0):
    m = (R[:, 3] <= emax) & (R[:, 0] >= t_lo) & (R[:, 0] < t_hi)
    if excl > 0:
        for tw, _ in info['wins']: m &= ~((R[:, 0] < tw) & (R[:, 0] >= tw - excl))
    q = np.where(m)[0]
    pos = {int(v): i for i, v in enumerate(U)}
    full_c = []; nf = 0; ns = 0; cur_k = -1; sh_c = []; shpos = None
    for i in q:
        ids = I[O[i]:O[i + 1]]; b = bits(ids)
        if all((b ^ c).bit_count() >= 2 * dfull for c in full_c): full_c.append(b); nf += 1
        if R[i, 4] >= ksh:
            k = int(R[i, 9])
            if k != cur_k: cur_k = k; sh_c = []; shpos = [pos.get(v, -1) for v in info['shared'][k]]
            sig = 0
            for j, ps in enumerate(shpos):
                if ps < 0 or not (b >> ps) & 1: sig |= 1 << j
            if all((sig ^ c).bit_count() >= dsh for c in sh_c): sh_c.append(sig); ns += 1
    return nf, ns
