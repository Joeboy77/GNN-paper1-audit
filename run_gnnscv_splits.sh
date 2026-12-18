#!/usr/bin/env bash
# Train GNNSCVulDetector (original settings) on every split in GNNSCV_grouped/splits. Resumable.
mkdir -p results/gnnscv_splits
for d in GNNSCV_grouped/splits/*/; do
  k=$(basename $d); [ -f results/gnnscv_splits/$k.done ] && { echo "skip $k"; continue; }
  echo "start $k $(date +%H:%M)"
  docker run --rm -v $PWD/GNNSCV_grouped:/work -w /work gnnscv python3 ./GNNSCModel.py --random_seed 9930 --thresholds 0.45 \
    --config "{\"train_file\": \"splits/$k/train.json\", \"valid_file\": \"splits/$k/valid.json\"}" > results/gnnscv_splits/$k.log 2>&1 \
    && touch results/gnnscv_splits/$k.done
done
echo "all done $(date +%H:%M)"
