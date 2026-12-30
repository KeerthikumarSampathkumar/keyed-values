# Part A status
pairs: 102; classes: {'FIXED_LATEST': 99, 'OPEN_LATEST': 3}
classed (not UNKNOWN or WITHDRAWN): 102; OPEN_LATEST among classed: 3 (Wilson 95% 1.0%-8.3%; pairs in one package are not independent)
listed no-fixed-event advisories that are OPEN_LATEST: 2 of 6 (GHSA-42cr-w2gr-m54q, GHSA-m7hp-ffpv-6jhv)

| Expectation | Outcome |
|---|---|
| At least one OPEN_LATEST pair | hit |
| At least 3 OPEN_LATEST pairs | hit |
| At least 10 UNKNOWN pairs | miss |
| At least 4 of the six listed advisories OPEN_LATEST | miss |

Usability bar (>= 60 classed and UNKNOWN <= 40%): met

## OPEN_LATEST pairs

| advisory | package | latest | latest date | deprecated | inactive |
|---|---|---|---|---|---|
| GHSA-m7hp-ffpv-6jhv | PyPI:django-cms | 5.1.3 | 2026-09-23 |  |  |
| GHSA-ffp3-3562-8cv3 | PyPI:praisonaiagents | 1.12.0 | 2026-12-25 |  |  |
| GHSA-42cr-w2gr-m54q | PyPI:wger | 2.1 | 2022-10-11 |  |  |
