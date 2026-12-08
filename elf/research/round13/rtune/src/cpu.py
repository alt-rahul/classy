# total CPU of all engine jobs (out/*.cpu: user sys wall status)
import glob
t = sum(sum(map(float, open(f).read().split()[:2])) for f in glob.glob('/home/user/classy/elf/research/round13/rtune/out/*.cpu'))
print('engine jobs: %.0f CPU-s = %.2f CPU-h (+ ~0.06 CPU-h identity tests)' % (t, t / 3600))
