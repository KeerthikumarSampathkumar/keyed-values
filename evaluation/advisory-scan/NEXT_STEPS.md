# Next steps for the advisory scan (parked 2026-12-28, updated the same day)

Status: the scan is complete and published (DOI 10.5281/zenodo.25708309). Two follow-ups are also published: the recall check (10.5281/zenodo.25712628: the filter's recall is about 64%, so the 122 advisories are a floor that may be 1.5 to 2 times too low) and the npm static-rule test (10.5281/zenodo.25719473: negative result, usability bar failed).

Open item: an independent person has not yet labelled `results/reviewer_sample.csv` (20 advisories). Reminder set for 2027-01-04.

Where to find a reviewer (pick one or two; do not spam):
- A colleague or friend who is a developer or does security work (best: quick and personal).
- Your own LinkedIn or X post: "Looking for one developer to label 20 short security advisories (about 45 minutes) for an independent research study. Instructions and credit in the acknowledgements."
- One post on a relevant forum at most (an earlier forum post was flagged as spam).

Message to send with `REVIEWER_INSTRUCTIONS.md` and `reviewer_sheet.csv`:
"Hi, I am an independent researcher studying cache bugs in published security advisories (the study is public: https://doi.org/10.5281/zenodo.25708309). Could you label 20 advisories for me, about 45 minutes, following the attached instructions? Please do not look at the study's results first. I will credit you in the write-up if you agree, and report where we disagree."

When the file comes back: send it to Claude. Agreement (percent and Cohen's kappa) is computed against `reviewer_answer_key.csv`, written up as an addendum, and added to the repo and Zenodo as a new version. Keep `reviewer_answer_key.csv` private until then; do not share results with the reviewer first.

Possible later studies (each needs its own new plan first):
- A rule that follows the cache key through helper functions, or one narrow pattern (for example Vary handling in HTTP cache middleware), for npm.
- Keyed Values 0.10.0: Django `cache_page` (coordinate with the other chat working on the same repo).
- A broader filter for the advisory scan using the recall check's gaps (cacheability terms, "key that omits", "cached ... variables").
