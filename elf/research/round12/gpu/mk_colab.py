# mk_colab.py - refresh the self-contained Colab/any-GPU bundle in colab/ (copies of the current sources and inputs)
import os, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '../../..'))
D = os.path.join(HERE, 'colab')
for src in ['gw.h', 'gwhost.h', 'gw_kern.cu', 'gw_gpu.cpp', 'build_run.sh', 'inputs/ctl20.txt', 'inputs/front24a.txt', 'inputs/front24b.txt']:
    shutil.copy(os.path.join(HERE, src), os.path.join(D, os.path.basename(src)))
shutil.copy(os.path.join(ROOT, 'kaggle/engines/tri/triwalk.cpp'), os.path.join(D, 'triwalk.cpp'))   # Apache 2.0 (goodpjw2008)
shutil.copy(os.path.join(ROOT, 'src/validate.py'), os.path.join(D, 'validate.py'))                   # the project's checker
print('bundle:', sorted(os.listdir(D)))
