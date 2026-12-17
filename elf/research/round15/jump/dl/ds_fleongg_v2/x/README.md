# Santa 2026: slow cooling engine, programs and experiment tables

Companion data of the notebook "Santa 2026 | Slow Cooling Engine + EDA | LB 124,331".

| file | content |
|---|---|
| `submission.csv` | one valid program per puzzle, 124,331 instructions in total (17 December 2026) |
| `credits.csv` | author, source and license of every program, and the best public length we knew |
| `starts.csv` | rough, independent programs from our own constructor, used as starting points |
| `engine/` | the C++ engine (header files around `gcg.cpp`) and its two settings files |
| `experiments/` | the numbers behind the charts of the notebook |

**943 of the 1,000 programs are public work of other participants; 57 are ours.** Please credit the original authors named in `credits.csv` when you reuse a program. If a name is wrong or missing, tell us in the comments.

## Build and run

```
g++ -O3 -march=x86-64-v3 -std=c++20 -pthread engine/gcg.cpp -o anneal
./anneal --puzzles puzzles.csv --best submission.csv --jobs jobs.txt --threads 4 --secs 1200 --cyc 1200 --rb 0.5 --cfg engine/anneal.cfg --out out.txt
```

`jobs.txt` holds blocks of one line `J <puzzle id> <seconds> <seed> <n>` followed by `n` lines `<op> <i> <j> <d>`. The output holds blocks `R <puzzle id> <start length> <new length>` with the program. Use `-march=x86-64-v4` on a CPU with AVX-512. With the environment variable `GC_CHECK=1` the engine compares its fast data structures with brute force; every result line must end with `miss 0`.

Developed together with an AI coding assistant (Claude).

## License

Engine, starts, tables and our 57 programs: Apache 2.0. Public programs keep the license of their authors (Apache 2.0 or CC0 as far as stated).
