# Note, 2026-12-28 (written after the scan's results)

The scan's frozen files and the Zenodo record 10.5281/zenodo.25708309 are unchanged. This note is added afterwards.

The "floor counts" limit in `results/RESULTS.md` is now measured. A pre-registered recall check (`../advisory-recall/`, Zenodo 10.5281/zenodo.25712628) read a random 150 of the 856 advisories that mention caching but were not candidates. It found 12 key-omission or shared-cache cases, so the filter's estimated recall is about 64% (95% interval 51% to 76%) and the 122 found here may be about 1.5 to 2 times too low. Five of those 12 labels are borderline; without them recall is about 75%. The ranking in this scan (header first; npm, Go and Packagist ahead of PyPI) was not tested by that sample.
