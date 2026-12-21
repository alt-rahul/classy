"""python3 research/round16/r8fresh/scripts/mkprofile.py  ->  profile_tasks_slowcool_p16.json
The rep64 profile with seeds 16, keep 2, per_kernel 5 and the r8 queue file; the gate stays off."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
p = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/profile_tasks_slowcool_rep64.json')))['tasks_slowcool_rep64']
p['slowcool']['queue_file'] = 'kaggle/slowcool/queue_r8_p16.json'; p['slowcool']['per_kernel'] = 5
e = p['engines'][0]; e['seeds'] = 16; e['keep'] = 2
assert e['seeds_first'] is None and e['gate_above'] is None
with open(os.path.join(H, '..', 'profile_tasks_slowcool_p16.json'), 'w') as f: json.dump({'tasks_slowcool_p16': p}, f, indent=1); f.write('\n')
