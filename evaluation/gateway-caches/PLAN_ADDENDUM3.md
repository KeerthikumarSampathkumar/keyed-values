# Addendum 3 to PLAN.md (gateway and cache-library study): how the 382 are read

Written 2026-12-30, after the Stage 1a screen (382 qualifying out of 838, see results/STAGE1A_LOG.md) and before any qualifying project was read.
It is written after seeing the screen counts, which the plan expected to be about 30 (E1). It is not written after seeing any classification: only the 10 no-hint projects of the screen check have been read.
PLAN.md is not edited. The researcher chose to read all 382.

## 1. Order and batches

- All 382 qualifying projects are read. Order: sorted by owner then repo, case-insensitive. Batches of 25, numbered from 1 (15 batches of 25, and a 16th of 7).
- `s2_brief.py` writes a reading brief for a batch (file list and the lines around cache terms). The brief is an aid. The class is decided by reading the code.

## 2. Record

For each batch, a file `read_batchNN.csv` with one row per project:
owner, repo, language, cache_files (the files read), D (what the answer depends on), K (what goes in the key), O (D minus K), class, evidence (file:line), note.
Classes are those of PLAN.md section 5, plus `no_model_cache` for a project whose hint files turn out not to hold a model-request cache (PLAN_ADDENDUM2 B7). Those stay in the table with the files read.

## 3. Reading budget per project

The hint files listed by the screen (up to 5), plus up to 10 more files reached by following the key function and the request handler. If D and K cannot be established within that, the class is X with the reason. X is shown as a count, and counts toward E8.

## 4. Batch discipline

- A batch record is committed (hash and upload by the researcher) before the next batch is started.
- Rules, classes, expectations and this addendum do not change between batches. A mistake found in an earlier batch is corrected by a new dated row in a correction file, with the old row left in place.
- Results of earlier batches do not decide which projects are read later. The order is fixed above.

## 5. Candidates for a finding (U)

- Every U-read gets a second reading (start from the key function, trace back to the handler) and a written two-caller scenario before it is listed.
- A local run on made-up data (U-run) is tried only where a build is practical. No live service of anyone's is tested.
- Nothing is sent to any maintainer by me. Possible security issues go first to the project's private channel, from the researcher, with 90 days before any public mention, and only with a reproduction that does not use my tool. Cases already public (an advisory) are cited as such.

## 6. What is reported at the end

- Counts per class, overall and per dominant language (a per-language rate only with at least 3 qualifying projects in that language; a pooled rate only with at least 3 U cases).
- Projects found through the lists and projects found only through npm are also reported separately, because npm brings many small packages and the sources differ in kind. This is a sensitivity view, not a rule change.
- E1 to E8 are scored, including the misses. The six projects flagged in PLAN_ADDENDUM2 section A as possibly seen are shown with and without.

## 7. Limit stated in advance

With 382 projects the reading depth per project is shallow for large codebases (budget in section 3). A "C" means the key looked complete within that budget, not that the whole project was audited.

## 8. Unchanged

PLAN.md sections 1 to 12 except as amended by Addenda 1 to 3.
