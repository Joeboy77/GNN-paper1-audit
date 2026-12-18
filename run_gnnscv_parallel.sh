#!/usr/bin/env bash
# Parallel, resumable version of run_gnnscv_splits.sh: P jobs, 3 CPUs each, mode b first.
P=${1:-4}; mkdir -p results/gnnscv_splits
ls -d GNNSCV_grouped/splits/b* GNNSCV_grouped/splits/a* | xargs -n1 basename | xargs -P $P -I{} bash -c '
  [ -f results/gnnscv_splits/{}.done ] && exit 0
  echo "start {} $(date +%H:%M)"
  docker run --rm --cpus=3 -v $PWD/GNNSCV_grouped:/work -w /work gnnscv python3 ./GNNSCModel.py --random_seed 9930 --thresholds 0.45 \
    --config "{\"train_file\": \"splits/{}/train.json\", \"valid_file\": \"splits/{}/valid.json\"}" > results/gnnscv_splits/{}.log 2>&1 \
    && touch results/gnnscv_splits/{}.done && echo "done {} $(date +%H:%M)"'
echo "all done $(date +%H:%M)"
