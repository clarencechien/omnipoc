#!/bin/bash
# usage: runbatch.sh clip1 clip2 ...
L=$(printf '"%s",' "$@")
echo "BATCH=[${L%,}]; exec(open('/content/worker.py').read())" | colab --auth adc exec -s esr --timeout 400 2>&1 | grep -E "frames|BATCHDONE|Error" 
for c in "$@"; do colab --auth adc download -s esr /content/out/$c /home/user/mv/v2/video/v1080/$c 2>&1 | tail -1; done
