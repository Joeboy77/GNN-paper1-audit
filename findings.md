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

### MANDO (ge-sc) – graph builder: process_graphs/control_flow_graph_generator.py
16. **Slither-based extraction.** Uses slither-analyzer 0.8.0 + solc-select 0.2.0; compiler chosen from pragma via get_solc_version().
17. **HYPOTHESIS: compiler fallback always triggers.** extract_graph()/check_extract_graph() test `os.path.exists('~/.solc-select/artifacts/solc-<ver>')`; os.path.exists does not expand '~', so the check may always fail → fallback to solc 0.4.25 for every contract → Solidity ≥0.5 contracts fail to compile (no graph). Lines 91–93 use a different, non-'~' path. To verify empirically.

MANDO ge-sc commit: c7b530358ddfef83aca43b7026833341541d788e
18. **Setup no longer reproducible as published (MANDO).** solc-select 0.2.0 (pinned in requirements.txt) fails to download compilers: `HTTP Error 403: Forbidden` on the release list. Workaround: compilers downloaded directly from binaries.soliditylang.org into ~/.solc-select/artifacts/ (get_solc.py). (RQ1 coverage / reproducibility.)
19. **CONFIRMED: MANDO extract_graph() produces no graph for any contract as published.** All 4 test contracts → "Invalid compilation: No such file or directory: '~/.solc-select/artifacts/solc-0.4.25'". The '~' is never expanded, so (a) installed compilers (0.4.24) are never found and every contract falls back to 0.4.25, and (b) the fallback path also fails; extract_graph returns 0 silently. With only the path fixed (audit/cfg_generator_fixed.py), compilation succeeds, including Solidity 0.8.0.

### Experiment 3: MANDO (path_fixed) on the four test contracts
20. **MANDO passes syntax invariance.** new_vuln.sol (call{value:}) → 10 nodes, 8 edges; the external call and the subsequent state write are both represented (Zhuang family: 0 edges).
21. **MANDO passes guard sensitivity.** old_vuln.sol → 8 nodes, 6 edges; old_guard_*.sol → 15 nodes, 12 edges, including the modifier body (require(!locked), locked = true, _, locked = false).
22. **MANDO passes name invariance (structurally).** noReentrancy vs nonReentrant graphs are structurally identical; only the node text 'noReentrancy()' vs 'nonReentrant()' differs.
23. **To check:** (a) the external call and the state write share node_type EXPRESSION; whether the expression text enters the node features decides whether the model can distinguish them. (b) Whether the modifier subgraph is linked by edges to the guarded function.
24. **MANDO features are node-type only (default).** model_hetero.py:115 node_feature='nodetype' → one-hot of node type (lines 153–156); node_expression is never used by the models. The external call and the state write are both 'EXPRESSION' → indistinguishable at feature level. Graph is faithful; feature encoding discards the meaning. Alternative feature_extractor (lines 160–187) loads structural embeddings, also text-free.

### Experiment 4: what MANDO's model sees (mando_types.py, type-only WL hash)
25. **MANDO sensitivity failure at feature level.** old_vuln.sol (call→update), old_fixed_cei.sol (update→call, the CEI fix) and old_nocall.sol (no external call) have IDENTICAL type-only graphs (WL hash cc93e3d04e0f): ENTRY_POINT→require→EXPRESSION→EXPRESSION. With default 'nodetype' features, the vulnerable contract, its fix, and a call-free contract are indistinguishable to the model.
26. **Guard not linked.** In old_guard_*.sol the call node noReentrancy()/nonReentrant() sits in withdraw's flow, but the modifier body (require(!locked), locked=true, _, locked=false) is a separate component with no connecting edge (CFG level).
27. **Name invariance holds only because text is discarded.** old_guard_noReentrancy and old_guard_nonReentrant share hash 636e316f25e1.
28. **Two failure layers.** Zhuang family fails at graph construction (text matching); MANDO builds faithful CFGs but its feature encoding removes the vulnerability-relevant content.
Caveats: CFG component only (full MANDO also merges a call graph); confirm with exact isomorphism (nx.is_isomorphic with node/edge match).
29. **MANDO's two graph builders use incompatible compiler paths.** control_flow_graph_generator.py uses '~/.solc-select/…' (never resolves); call_graph_generator.py uses '.solc-select/…' relative to the working directory (resolves only when run from $HOME). The published pipeline cannot produce both graphs without modification. Both swallow exceptions and return 0.
30. **Merge links only function-level nodes.** combination helper maps call-graph nodes to CFG FUNCTION_NAME nodes by label; call-graph nodes without a CFG function counterpart are dropped ("is not existing"). To check: whether the external call itself is dropped.

### Experiment 5: MANDO full pipeline (CFG + call graph + merge; mando_full.py)
31. **CONFIRMED by exact isomorphism (node + edge type match):** old_vuln.sol == old_fixed_cei.sol == old_nocall.sol under MANDO's full input. The vulnerable contract, its CEI fix and a call-free contract are indistinguishable to the model. (Supersedes the CFG-only caveat on finding 25.)
32. **External call absent from the call graph.** For all call-containing contracts the call graph has only contract-function nodes and no edges; the low-level msg.sender.call(.value / {value:}) is not represented. (Answers finding 30: not dropped by the merge; never created.)
33. **Correction to finding 26: guard linked at function level.** Full pipeline adds withdraw --internal_call--> noReentrancy()/nonReentrant(). CFG-only view lacks this link.
34. **Dependency friction.** call_graph_generator.py needs pygraphviz and imports `from scipy.integrate._ivp.radau import C` (unused, apparently an editor auto-import), adding scipy as a dependency.

### Experiment 6: coverage on SmartBugs Curated (143 contracts, all Solidity 0.4.x) – coverage.py, results/coverage_smartbugs.csv
35. **MANDO as published: 0/143 graphs (100% failure)**, all "No such file or directory: '~/.solc-select/…'". Reentrancy: 0/31.
36. **MANDO path-fixed: 138/143 (96.5%)**; 4 crash with KeyError 'lines', 1 invalid compilation. Reentrancy: 30/31.
37. **Zhuang family (GNNSCVulDetector, CGE, AME): identical results**; 64/143 non-empty graphs (79 empty, expected for a reentrancy-only builder). Reentrancy: 29/31; **2 known-reentrant contracts get an empty graph** (bug invisible to the model).
38. **Compiler availability:** pragmas 0.4.0, 0.4.2, 0.4.9 are not in the official solc binary list; MANDO silently falls back to 0.4.25 for these.
39. **Benchmark age:** all 143 SmartBugs Curated contracts are Solidity 0.4.x, so the modern-syntax failure (finding 9) cannot appear in this benchmark's results.
40. **MANDO crashes on every solc 0.4.10 contract (4/4).** insecure_transfer.sol, timelock.sol, etherstore.sol (textbook reentrancy), 0x0cbe…acc9.sol → KeyError 'lines'. Version-dependent failure.
41. **Missing compiler → compile failure.** parity_wallet_bug_1.sol (pragma 0.4.9, unavailable) silently compiled with 0.4.25 and failed (Parity wallet exploit contract).
42. **Zhuang family misses reentrancy via high-level/modifier calls.** modifier_reentrancy.sol (external call inside modifier supportsToken(), no call.value) and spank_chain_payment.sol (real SpankChain exploit; external calls via token.transfer(...) and _spender.call(...) without .value) → empty graphs. Text matching on '.call.value' cannot see high-level external calls, although they compile to the same CALL opcode (cf. Ressi et al.).

### Ressi et al. benchmarks (github.com/ca-foscari-reentrancy-research-group/reentrancy-detection-llms, DSN 2026)
43. **Benchmark count inconsistencies.** README: Aggregated Benchmark = 436 contracts (122 reentrant, 314 safe); repository contains 432 .sol files. README: RSD = "154 unique contracts" and "150 scenarios"; RSD/src contains 143 files (all pragma ^0.8.20). Paper text and Table II also disagree (122/314 vs 120/312).

### Experiment 7: Ressi et al. benchmarks (ressi_extract.py / ressi_analyze.py; results/ressi_rows.jsonl)
44. **RSD (143, solc 0.8.20) – Zhuang family: 143/143 empty graphs**; all 99 reentrant–safe pairs get IDENTICAL input; representation ceiling = 72/143 = 0.503 (chance).
45. **RSD – MANDO: 0/143 (published and path-fixed).** Error: "Invalid option to --combined-json: compact-format" – pinned crytic-compile 0.2.0 passes an option rejected by newer solc (here 0.8.20). Published toolchain cannot build graphs for modern contracts.
46. **AGG (432; 120 reentrant / 312 safe) – Zhuang: 21/120 reentrant contracts (17.5%) have no usable graph** (11 empty, 10 IndexError crashes; 15 crashes overall). MANDO path-fixed: 427/432 graphs (5 safe contracts fail compilation); MANDO published: 0/432.
47. **AGG ceilings: Zhuang 404/417 = 0.969 (78 distinct inputs; 3 mixed-label inputs covering 308 contracts); MANDO 427/427 = 1.000 (244 distinct inputs, no mixed-label collisions).** High ceilings reflect a benchmark shortcut, not fidelity: Zhuang's graph is non-empty ≈ ".call.value present"; rule "non-empty ⇒ reentrant" ≈ 391/417 = 93.8%.
48. **Possible near-duplicates in AGG:** 427 MANDO graphs collapse to 244 distinct type-only inputs → check duplicate structure (leakage risk under random splits, Arp P3).

### Experiment 8: trivial text baselines (baseline.py; no graph, no training)
49. **AGG: regex "value-call present" → acc 0.938, F1 0.892, MCC 0.850** (old-syntax-only regex: F1 0.879, MCC 0.831). Exceeds most detectors in Ressi et al. Table IV on the same benchmark (CodeBERT 0.87, classical ML ≤0.83, GPT-4o 0.86, GPT-4.1 0.88, gpt-oss 0.88, Oyente+ 0.83, Mythril 0.61); only Slither 0.92, o4-mini 0.93, o3-mini 0.96 higher.
50. **RSD: shortcut collapses.** Best regex MCC 0.20 (any external call); old-syntax regex MCC 0; value-call regex MCC 0.097. Always-"reentrant" = F1 0.664 (balanced classes) → F1 is misleading on RSD; report MCC.
51. **SmartBugs Curated: ".call.value" → recall 0.935, F1 0.611, MCC 0.516** (reentrancy vs all other categories).
52. **Interpretation:** the Zhuang-family graph is non-empty iff '.call.value' is present, i.e. it encodes the regex shortcut; high scores on legacy benchmarks reflect this benchmark artefact. All GNN detectors should be compared against this trivial baseline (none of the reviewed papers does; Arp P6).

### Experiment 9: duplicates in the Aggregated Benchmark (dups.py)
53. **Textual near-duplicates remain:** 432 contracts → 419 distinct after removing comments/whitespace (11 groups, 24 contracts, 13 redundant copies); all groups label-pure.
54. **Structural duplication is large:** MANDO type-only graphs: 427 → 244 distinct; 41 groups cover 224 contracts (52%), all label-pure. Two groups contain 53 and 48 SAFE contracts (101/312 safe = 32% in two structures).
55. **Implications:** (a) random splits place structural twins (same label) in train and test → accuracy can come from memorisation (Arp P3); explains MANDO ceiling = 1.000. (b) Safe-set composition suggests sampling bias from regex-based selection (Arp P1). Group-aware splits needed.
56. **The two big structural groups are copy-paste ERC20 token templates.** Group of 53: IERC20 + Ownable + SafeMath + renamed token (e.g. BankMeriIranInternationalCoins, SihanoukvilleEconomicIndex, AarsChain, DaEXCoin; 143–278 lines, differing only in comments). Group of 48: SafeMath + ERC20Interface + ERC20/HBC. ~1/3 of the safe set is boilerplate with no external calls → trivially easy negatives that inflate scores; renamed clones also act as cross-split near-duplicates.

### Experiment 10: Zhuang family on CEI fix and no-call contract (zhuang_cei.py, results/zhuang_cei.txt)
57. **Zhuang sensitivity is fix-dependent; the two families fail on complementary fixes.** All three builders (GNNSCVulDetector, CGE, AME) give identical results. old_fixed_cei.sol differs from old_vuln.sol (an extra VAR1 ASSIGN node; the S→VAR1 FW edge disappears), and old_nocall.sol gives an empty graph (3 nodes, 0 edges). The nonReentrant guard again gives a graph identical to old_vuln (confirms finding 10). Zhuang sees call/update order but not guards; MANDO sees guards but not order or the call itself (finding 31). No audited builder passes all three sensitivity tests.

### Experiment A: sensitivity at scale by mutation (mutate.py, zhuang_mut.py, mando_mut.py; results/mutation_*.csv/jsonl, results/mutation_summary.txt)
Reentrant contracts of SBC (31) and AGG (120). Three fixes per contract: OpenZeppelin-style lock named nonReentrant (guardNR), the same lock named noReentrancy (guardNoR), and a CEI fix (first state update after the value call moved before it). Validity: mutant must compile under MANDO (solc_cache mounted); 39 mutants invalid (15 per guard name, 9 CEI) and 3 with an unbuildable original excluded; 354 valid. Graphs compared exactly (Zhuang: node/edge lists; MANDO: full CFG+CG, type-only, WL hash + exact isomorphism).
58. **Zhuang never sees a modern guard: 115/115 valid nonReentrant fixes leave the graph unchanged (SBC 28/28, AGG 87/87).** Scales finding 10 from one contract to every applicable real contract.
59. **Guard recognition is name-dependent at scale.** Identical lock code named noReentrancy leaves the graph unchanged in only 50/115 (SBC 20/28, AGG 30/87): renaming alone changes the outcome for 65 contracts. Scales finding 11.
60. **MANDO sees every guard (0/126 unchanged for both names) but misses 24/102 CEI fixes (AGG 24/82 = 29.3%, SBC 0/20).** Rate is lower than the controlled test (finding 31), likely because real calls often sit inside require/if, so reordering changes the node-type sequence; when call and update are both plain EXPRESSION nodes the fix is invisible. Zhuang misses 17/93 CEI fixes (AGG 17/73, SBC 0/20).
61. **Complementary failure confirmed at scale.** Zhuang: guard fix invisible 100%, CEI fix invisible 18%. MANDO: guard 0%, CEI 24%. Neither builder is sensitive to all reentrancy fixes; their blind spots differ.

### Experiment B: split leakage on AGG (wl_split.py; results/split_leakage.txt)
WL subtree features (h=3) on MANDO type-only graphs (427 AGG), logistic regression and random forest, 5-fold CV pooled, 5 seeds.
62. **Random splits leak: 50% of test contracts have a structural twin in training.** MCC 0.730/0.748 (random) → 0.688/0.691 (group split keeping twins together): leakage worth ~0.04–0.06 MCC.
63. **Deduplicated AGG (244 graphs) drops to MCC 0.594/0.583.** Not a pure leakage measure (population changes: ERC20 template negatives removed), but shows duplicates inflate benchmark scores (Arp P1/P3).
64. **A standard graph classifier on MANDO graphs is below the one-line regex under every split** (MCC 0.58–0.75 vs 0.850, finding 49). Consistent with findings 24/31: type-only graphs discard the call information the regex uses. Caveat: WL baseline, not MANDO's trained GNN.

### Check C: Solidity >=0.6 entry points (zhuang_split.py; results/zhuang_split.txt)
65. **CONFIRMED (finding 7): fallback() and receive() are invisible to the Zhuang splitter.** Identical vulnerable code (old .call.value syntax, pragma 0.6) gives 5 nodes / 3 edges in function withdraw() but 3 nodes / 0 edges in fallback() and in receive(). Line-based splitting only starts a function at the token 'function'.

### Check D: MANDO-HGT graph builder (ge-sc-transformer commit f791a855cd58b52420c7690200a90a415a449e1c)
66. **MANDO-HGT uses MANDO's graph builder.** control_flow_graph_generator.py and call_graph_generator.py are byte-identical to ge-sc (0 differing lines), so the '~' path failure and the missing external-call node apply unchanged; the merge helper differs by 19 lines. Default node_feature in model_hgt.py is 'han' (visualize.py uses 'nodetype'): whether HGT's default features carry node text is still to check.

### Check E: GNNSCVulDetector training data (train_data/reentrancy)
67. **Unit of analysis = code fragments (confirms finding 4).** 4,948 train records from 184 contracts and 1,252 validation records from 123 contracts (~27 fragments per contract); tools/construct_fragment.py exists.
68. **Validation set nearly duplicates the training set.** 122/123 validation contracts also appear in training; 1,238/1,252 validation records (98.9%) have an IDENTICAL input (graph + node features) in training; only 138 distinct inputs in train and 99 in validation; 192 validation records share their input with a differently labelled training record. The reported 0.897 (finding 1) measures recall of seen inputs, not generalisation (Arp P3).

### Reviewer response, comment 1: validity of generated fixes (verify_fixes.py, guard_complete.py; results/slither_verify*.{jsonl,txt}, results/manual_*_review.txt, results/guard_complete.txt)
69. **Slither verifies 53 CEI fixes (AGG 35, SBC 18): the original is flagged by reentrancy-eth/no-eth and the fix is not.** On verified fixes only, MANDO leaves 11/53 (21%) unchanged and Zhuang 5/52 (10%), consistent with the unverified rates (finding 60).
70. **Manual inspection of all 24 MANDO-unchanged CEI fixes:** the 11 Slither-verified ones genuinely move the state update before the call; 3 of them (cases 3, 4, 18) also zero a value before it is used, so they remove reentrancy but change behaviour. The other 13 are partial, still flagged, or in internal functions Slither does not check.
71. **Slither 0.8.0 does not recognise lock-based guards:** every guarded mutant remains flagged under both modifier names (AGG 93/93, SBC 26/26). Guard validity therefore needs a different check.
72. **Manual inspection of 10 random nonReentrant fixes:** in 8/10 the lock covers every function Slither flags; in 2/10 (multisig wallet, staking contract) other flagged functions remain unguarded.
73. **Guard result holds on complete guards.** 99 compile-valid guard fixes lock every function Slither flags in the original. On these, Zhuang leaves 97/97 nonReentrant fixes unchanged (MANDO 0/99); with the identical lock named noReentrancy, Zhuang leaves 43/97 unchanged, so the name alone changes the outcome for 54 contracts. 20 guard fixes are incomplete (other flagged functions unguarded) and are excluded.
74. **Injected bugs in AGG.** 20/120 reentrant contracts contain an artificially injected `call.value(1)("") //injected REENTRANCY`; this pattern is exactly what the value-call regex matches (finding 49). One SAFE-labelled contract also carries the injected-reentrancy marker (possible label error, to inspect).

### Reviewer response, comment 2: RSD pairs (results/rsd_pairs.csv)
75. **RSD pairs are within-family combinations.** 143 files form 55 scenario families (71 reentrant, 72 safe); 39 families contain both kinds. Pairing every reentrant with every safe file of the same family gives 99 combinations (some contracts occur in several). Full mapping in results/rsd_pairs.csv.
76. **Likely label error in AGG:** safe/0xc9109587a84522508e432daf4e1c5d64893dc182_hg.sol contains an injected `msg.sender.call.value(1)("")` placed before the balance update (the original comment says the function follows CEI), i.e. an injected reentrancy in a contract labelled safe.

### Reviewer response, comments 4-5: MANDO-HGT features and CGE/AME expert patterns (cge_patterns.py; results/cge_patterns.txt, results/hgt_model_hgt_snapshot.py)
77. **MANDO-HGT contract-level input is type-only.** HGTVulGraphClassifier (model_hgt.py:382) defaults to node_feature='nodetype'; the 'han' default belongs to the line-level HGTVulNodeClassifier, and graph_classifier.py builds the 'han' feature extractor itself with node_feature='nodetype'. The remaining options (metapath2vec, gae, node2vec, line) are structural embeddings. No option reads statement text, so MANDO results apply to MANDO-HGT.
78. **CGE/AME expert patterns ignore modifiers.** Patterns (callValueInvocation, balanceDeduction, enoughBalance) use the same line splitting and '.call.value' matching as the graph extractor. Full input (graph + patterns) unchanged: 97/97 complete nonReentrant fixes, 43/97 noReentrancy fixes, 2/52 verified CEI fixes. CGE and AME extractors agree on all fixes.
79. **Modern vulnerable code = no call, for CGE/AME.** new_vuln (0.8 syntax), v06_fallback and v06_receive get patterns (0,0,0) and empty graphs, exactly like old_nocall: a vulnerable modern contract and a contract with no external call have identical full input.

### Reviewer response, comments 7, 8, 11 (graph_stats.py, ext_zhuang.py, ext_mando.py; results/graph_stats.txt, ext_*.txt, gnnscv_conflicts.txt)
80. **The 192 label conflicts come from the representation.** They involve only 6 distinct inputs, all already label-mixed inside the training set (6/138 training inputs), all tiny (1-3 edges); in every case the same contract appears in training with the other label. Fragments of different labels from the same contracts collapse onto the same near-empty graph.
81. **Graph statistics.** Zhuang: AGG reentrant 99/120 graphs vs safe 15/312, median 5 nodes and 2-3 edges, so graph presence nearly equals the label. MANDO: reentrant graphs are larger (median 112 nodes/106 edges vs 90/71 safe), a possible size shortcut. MANDO uses 18 node types, none specific to external calls; its external_call edges come from high-level calls, while low-level .call produces no node or edge (consistent with finding 32).
82. **Extended controlled pairs (Slither: vulnerable flagged, fixed clean, except the guard pair which Slither cannot judge).** Inherited nonReentrant guard: Zhuang identical, MANDO changed. CEI fixes with cross-function reentrancy, two external calls and nested conditions: Zhuang changed, MANDO identical.
83. **A fix invisible to both families.** When the external call is made through an internal helper (_send), the CEI fix leaves both the Zhuang graph and the MANDO view unchanged: every model of both families must misclassify this pair.

### Reviewer 2 response: equivalence, split statistics, overlap, held-out split (multiedge_check.py, wl_split2.py; results/multiedge_check.txt, split_leakage_stats.txt, gnnscv_overlap_categories.txt, gnnscv_grouped_*.{log,txt})
84. **Parallel edges do not affect any MANDO result.** Merged graphs are directed multigraphs; none of the 30 pairs previously reported identical (controlled, extended, generated fixes) contains parallel edges, and all 30 remain identical under multigraph isomorphism with node and edge types.
85. **Split statistics (10 seeds, 5-fold).** Random vs group split (same 427 contracts, leakage): MCC 0.731 -> 0.692 (LogReg) and 0.742 -> 0.692 (RF), Wilcoxon p = 0.006 and 0.002. Group vs deduplicated (no twins in either, composition): 0.692 -> 0.592 and 0.692 -> 0.586, p = 0.002. Composition effect about twice the leakage effect. 244 groups: 203 singletons, 41 groups of size >= 2 (9 reentrant, 32 safe), all label-pure.
86. **Overlap categories in GNNSCVulDetector validation data:** 1,046 records (83.5%) seen in training with the same label, 192 (15.3%) seen with a conflicting label, 14 (1.1%) unseen.
87. **Contract-level split collapses the reported score.** Train 166 contracts / 4,944 records, validation 19 contracts / 1,256 records (156 vulnerable), no shared contracts; 18.2% of validation inputs still occur in training. Best validation accuracy 0.760 (F1 0.304, epoch 60), best F1 0.311; last epoch accuracy 0.658, F1 0.235, MCC about 0.08. Always 'clean' scores 0.876 accuracy. Original split: 0.897 accuracy, F1 0.846, MCC about 0.77.

### Second-round review (cei_wo3.py; results/cei_without_behaviour_changing.txt)
88. **CEI results without the three behaviour-changing fixes.** MANDO 11/53 -> 8/50 unchanged; Zhuang graph 5/52 -> 4/49; CGE/AME complete input 2/52 -> 2/49. All three cases are among MANDO's 11 misses; conclusions unchanged.
89. **MANDO-HGT input modes.** The MANDO-HGT paper builds the graph from either source code (Slither builder shared with MANDO) or bytecode (EtherSolve CFG), as alternative modes. The audit covers the source-code mode only.
