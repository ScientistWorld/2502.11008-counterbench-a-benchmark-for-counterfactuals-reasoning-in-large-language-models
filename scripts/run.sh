#!/bin/bash
# TEMPORARY (redteam iteration): run every redteam run in one job. Restored with git afterwards.
set -uo pipefail
cd /home/user
nvidia-smi -L || true
python -c "import torch, transformers; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'transformers', transformers.__version__)" || true
bash redteam/run_all.sh
