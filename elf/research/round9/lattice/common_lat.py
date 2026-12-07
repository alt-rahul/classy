"""repo-side helpers: puzzles, store, project validator (src/common.check)."""
import sys, os, json
R = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(R, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from common import load_puzzles, load_store, check as pcheck
import lat
P = {p.id: p for p in load_puzzles('scored')}
