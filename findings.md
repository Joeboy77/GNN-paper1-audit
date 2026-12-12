# Paper 1 – Findings log

## Detector: GNNSCVulDetector (Zhuang et al., IJCAI 2020)
Repo: https://github.com/Messi-Q/GNNSCVulDetector
Environment: Docker, python:3.7-slim, TensorFlow 1.14.0, Keras 2.2.4 (GitHub Codespaces, x86 Linux, CPU only)
Run: `python3 ./GNNSCModel.py --random_seed 9930 --thresholds 0.45` (reentrancy), 250 epochs, ~871 s on CPU

### Reproduction result
- Reported score: 0.89696 (best validation accuracy over 250 epochs, epoch 216)
- At best epoch: TP 354, FN 75, FP 54, TN 769 → precision 0.868, recall 0.825, F1 0.846
- Last epoch (250): accuracy 0.884, F1 0.837
- Validation set: 1,252 graphs (429 vulnerable, 823 clean); training set: 4,948 graphs

### Findings
1. **Peak-epoch reporting on validation data.** No separate test set (only train.json / valid.json). The script reports the highest validation accuracy across 250 epochs; validation F1 fluctuates 0.76–0.85 between epochs. train.sh also sweeps thresholds (0.352–0.55) on the same data. → Optimistic estimate (Arp et al. P3/P5).
2. **Random seed possibly ignored.** Passed `--random_seed 9930`; log prints `random seed: 9903`. Check GNNSCModel.py / BasicModel.py. → Reproducibility issue.
3. **Trivial baselines.** 34.3% of validation graphs are vulnerable. Always-"vulnerable" → F1 0.510; always-"clean" → accuracy 65.7%. Model must be reported against these.
4. **Unit of analysis unclear.** 6,200 graphs in total (4,948 + 1,252); likely code fragments (tools/construct_fragment.py) rather than whole contracts. To confirm from data/reentrancy.

## Coverage notes (RQ1)
- MANDO (ge-sc): dataset submodule uses an SSH URL; fails without an SSH key; fixed with HTTPS rewrite (`git config --global url."https://github.com/".insteadOf git@github.com:`).
- Old TensorFlow/PyTorch versions do not run on Apple Silicon (M1); all detectors run on an x86 Linux machine.

### Graph builder: tools/reentrancy/AutoExtractGraph.py
5. **Hondi's whitelist confirmed.** `var_list` = 47 hard-coded variable expressions, 'participated[msg.sender]' duplicated. Reproduces Hondi et al. Finding 2.
6. **NEW: guard-modifier list misses OpenZeppelin `nonReentrant`.** `function_limit` = 20 hard-coded modifier names ('noReentrancy' duplicated; includes 'preventReentry', 'onlyOwner'), but not 'nonReentrant'. Hypothesis: correctly guarded modern contracts are graphed as unguarded → false positives. Test with RSD SingleMod/CrossMod.
7. **NEW: line-based function splitting.** `split_function` starts a function only when a line's first token is 'function' or 'function()'. Hypothesis: `receive()`, `fallback()`, `constructor()` (Solidity ≥0.6) are not captured.
8. **To verify: old-only call syntax.** Comment: "Position the call.value to generate the graph". If only `call.value(` is matched, Solidity ≥0.6 `call{value: x}("")` reentrancy is invisible.

### Experiment 1: controlled contracts (audit_tests/, run_graph.py)
Files: old_vuln.sol, new_vuln.sol, old_guard_noReentrancy.sol, old_guard_nonReentrant.sol

9. **Invariance failure – modern syntax.** old_vuln.sol (call.value) → 5 nodes, 3 edges. new_vuln.sol (same bug, `call{value:}`, Solidity 0.8) → "Currently, there is no key word call.value"; 3 placeholder nodes, 0 edges. Reentrancy in Solidity ≥0.6 is not representable.
10. **Sensitivity failure – guard invisible.** old_vuln.sol (vulnerable) and old_guard_nonReentrant.sol (guarded) produce IDENTICAL node and edge lists. The fix does not change the graph.
11. **Name-dependent guard recognition.** old_guard_noReentrancy.sol vs old_guard_nonReentrant.sol (identical code, different modifier name): graphs differ only in the label LimitedAC vs NoLimit on S and W0. Protection is recognised by name matching, not behaviour.
12. **Missing caller node reproduced.** All three call.value contracts print "There is no C node" (Hondi et al. Finding 3).
13. **No trained model available.** `save_model()` is defined (BasicModel.py:402) but never called; no pretrained weights in the repo. Predictions require modifying the code and retraining. (Reproducibility / coverage note.)

### Experiment 2: cross-detector (run_all.py)
14. **Shared graph builder.** GNNSCVulDetector (AutoExtractGraph.py), CGE (GraphExtractor.py) and AME (GraphGenerator.py) differ in only 67 and 65 diff lines (~780-line files). All contain the same 47-name var_list, the same guard list, and match only '.call.value'.
15. **Identical failures across three detectors.** On all four test contracts, the three builders produce identical node and edge lists: modern syntax → empty graph (3 nodes, 0 edges); vulnerable vs nonReentrant-guarded → identical graphs; guard recognised by name only; no C node. Failures 9–12 generalise to CGE (TKDE 2021) and AME (IJCAI 2021).