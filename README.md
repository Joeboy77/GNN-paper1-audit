# Graph fidelity audit of GNN smart contract vulnerability detectors

Artefact for the paper *"Do Graphs Tell the Truth? Auditing Graph Fidelity in GNN-Based Smart Contract Vulnerability Detectors"* (K. S. Adu-Manu and J. Acheampong, University of Ghana).

The audit checks whether the graphs that GNN detectors build from Solidity code keep the information needed to detect reentrancy. It covers five detectors in two graph-builder families:

| Family | Detectors | Graph builder |
|---|---|---|
| Text matching | GNNSCVulDetector, CGE, AME | `AutoExtractGraph.py` and its copies |
| Slither-based | MANDO, MANDO-HGT | `control_flow_graph_generator.py` + `call_graph_generator.py` |

Every result reported in the paper is listed as a numbered finding in [`findings.md`](findings.md) and is produced by the scripts below.

## Repository layout

```
Dockerfile.gnnscv      Python 3.7 + TensorFlow 1.14 (text-matching family)
Dockerfile.mando       Python 3.8 + Slither 0.8.0 + crytic-compile 0.2.0 (MANDO family)
get_solc.py            Downloads solc binaries from binaries.soliditylang.org
audit/
  audit_tests/         Controlled contracts (vulnerable, guarded, CEI fix, no call, 0.6 entry points)
  cfg_generator_fixed.py, cg_generator_fixed.py
                       MANDO builders with only the '~' path expansion fixed
*.py                   Experiment scripts (see below)
mutants/               Generated fixes (guard and CEI) with manifest.jsonl
results/               All outputs: CSV, JSONL, typed graphs, logs, summaries
findings.md            Numbered findings log (1-68)
```

## Requirements

* x86-64 Linux with Docker (the old TensorFlow and PyTorch versions do not run on Apple Silicon). All experiments run on CPU; no GPU is needed.
* About 15 GB of free disk space.

## 1. Get the detectors and datasets

These are third-party repositories. They are not redistributed here.

```bash
git config --global url."https://github.com/".insteadOf git@github.com:
git clone https://github.com/Messi-Q/GNNSCVulDetector
git clone https://github.com/Messi-Q/GPSCVulDetector
git clone https://github.com/Messi-Q/AMEVulDetector
git clone --recurse-submodules https://github.com/MANDO-Project/ge-sc
git -C ge-sc checkout c7b530358ddfef83aca43b7026833341541d788e
git clone https://github.com/smartbugs/smartbugs-curated
git clone https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms ressi
```

MANDO-HGT (`MANDO-Project/ge-sc-transformer`, commit `f791a855cd58b52420c7690200a90a415a449e1c`) is needed only for check D (finding 66).

## 2. Build the environments

```bash
docker build -f Dockerfile.gnnscv -t gnnscv .
docker build -f Dockerfile.mando  -t mando  .
```

MANDO needs one compiler per pragma version. The pinned `solc-select 0.2.0` can no longer download them, so `get_solc.py` fetches them into `solc_cache/`:

```bash
VERS=$(grep -rhoE "pragma solidity[^;]*" smartbugs-curated/dataset ressi/benchmarks audit/audit_tests \
       | grep -oE "0\.[0-9]+\.[0-9]+" | sort -uV)
docker run --rm -v "$PWD":/ws -v "$PWD/solc_cache:/root/.solc-select" -w /ws mando python get_solc.py $VERS
```

Shortcuts used below:

```bash
Z="docker run --rm -v $PWD:/work -w /work gnnscv python3"
M="docker run --rm -v $PWD:/ws -v $PWD/solc_cache:/root/.solc-select -w /ws mando python"
```

## 3. Run the experiments

| Step | Command | Output | Findings |
|---|---|---|---|
| Reproduce GNNSCVulDetector | `docker run --rm -v $PWD/GNNSCVulDetector:/work -w /work gnnscv python3 ./GNNSCModel.py --random_seed 9930 --thresholds 0.45` | training log | 1-4, 13 |
| Text-matching builders on controlled contracts | `$Z run_all.py` | console | 9-15 |
| MANDO on controlled contracts | `$M mando_run.py`, `$M mando_types.py`, `$M mando_full.py` | console | 19-33 |
| Coverage on SmartBugs Curated | `$M coverage.py` | `results/coverage_smartbugs.csv` | 35-42 |
| Extraction on Ressi benchmarks | `$M ressi_extract.py` | `results/ressi_rows.jsonl`, `results/graphs_typed/` | 44-46 |
| Ceilings and RSD pairs | `$M ressi_analyze.py` | console | 44, 47 |
| Regex baselines | `$M baseline.py` | console | 49-52 |
| Duplicates | `$M dups.py` | console | 53-56 |
| CEI and no-call pairs (text matching) | `$Z zhuang_cei.py` | `results/zhuang_cei.txt` | 57 |
| Generate fixes | `python3 mutate.py` | `mutants/` | 58-61 |
| Fixes, text matching | `$Z zhuang_mut.py` | `results/mutation_zhuang.csv` | 58-61 |
| Fixes, MANDO, and summary | `$M mando_mut.py` | `results/mutation_mando.jsonl`, `results/mutation_summary.txt` | 58-61 |
| Split leakage | `docker run --rm -v $PWD:/ws -w /ws mando bash -c "pip install -q scikit-learn; python wl_split.py"` | `results/split_leakage.txt` | 62-64 |
| fallback() and receive() | `$Z zhuang_split.py` | `results/zhuang_split.txt` | 65 |

`ressi_extract.py` and `mando_mut.py` can be resumed: rerunning them skips contracts that are already done.

## Notes on reproducing MANDO

As released, MANDO's builders pass paths of the form `~/.solc-select/...` to Python file functions, which do not expand `~`, so no graph is produced. Results marked *as published* use the original code. Results marked *path-fixed* use `audit/cfg_generator_fixed.py` and `audit/cg_generator_fixed.py`, which differ from the originals only in this path expansion.

## Third-party code and data

* `audit/cfg_generator_fixed.py` and `audit/cg_generator_fixed.py` are modified copies of files from [MANDO-Project/ge-sc](https://github.com/MANDO-Project/ge-sc), released under the MIT licence (Copyright (c) 2022 MANDO Project). The only change is the expansion of `~` in compiler paths.
* `mutants/` contains automatically edited versions of contracts from [SmartBugs Curated](https://github.com/smartbugs/smartbugs-curated) and the benchmarks of [Ressi et al.](https://github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms). The original contracts and any comments in them belong to their authors.
* All detector code and the original datasets are downloaded from their repositories and are not redistributed here.

## Citation

If you use this artefact, please cite the paper (citation details will be added on publication).

## Licence

The audit scripts in this repository are released under the MIT licence (see [LICENSE](LICENSE)), except for the third-party files listed above.