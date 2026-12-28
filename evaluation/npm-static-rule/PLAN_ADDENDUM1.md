# Plan addendum 1 (written 2026-12-28, before any package was downloaded or any result)

Implementation choices that the plan left open. None changes a rule, a bar or an expectation.

1. **Case table.** One case per (advisory, package, fixed version). An advisory with several npm package names listed in `ks_advisories.csv` contributes cases for each affected package whose name is among them. A fixed event whose range has no vulnerable version on the registry makes an ineligible case with the reason logged. An advisory with no fixed event makes one ineligible case, "no fixed version".
2. **Affected range.** Evaluated with the OSV event rules (introduced, fixed, last_affected, explicit `versions` list) using semver. Registry versions come from `npm view <package> versions --json`.
3. **Diff set.** Files whose bytes differ between the V and F tarballs, or that exist in only one; then filtered as in `RULE.md` ("Files analysed"). Files only in F cannot be hits. A deleted file (only in V) can be a hit.
4. **Parse failure share.** Among diff-set files present in V; a case is ineligible when more than 30% of them fail to parse or exceed the size cap.
5. **Noise.** Flags in V files outside the diff set, counted per case. A package's noise is the median of its cases' noise; the headline is the median over packages.
6. **Noise sample.** All V flags outside the diff set, sorted by (case_id, file, line), sampled with `random.Random(20261228).sample(rows, 20)` (all of them if fewer than 20).
7. **Strong hit.** Among a hit case's files with V flags in the diff set, at least one has a smaller flag count in F than in V.
8. **Per-package view.** A package is a hit if any of its cases is a hit (likewise strong, right place).
9. **Right place.** `judgements.csv` (case_id, right_place yes or no, reason) is written after the run by hand and read by the tabulation script; until it exists, the bar is shown as "pending judgements".
10. **Tools.** TypeScript compiler API 5.9.3 as parser (also for plain JavaScript), semver 7.8.6, system `tar`, `npm pack` for tarballs. Only `npm view` and `npm pack` touch the network.
