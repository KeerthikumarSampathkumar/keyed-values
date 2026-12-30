"""B2 for GHSA-42cr-w2gr-m54q on the latest wger release on PyPI (2.1): is the code the advisory describes present in the released sdist?
usage: python3 wger_presence_check.py   (needs pip and PyPI access; downloads wger==2.1 sdist to a temp directory)"""
import glob
import os
import subprocess
import sys
import tarfile
import tempfile

d = tempfile.mkdtemp()
subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--no-binary", ":all:", "wger==2.1", "-d", d], check=True)
tf = glob.glob(os.path.join(d, "wger-2.1.tar.gz"))[0]
t = tarfile.open(tf)
needles = ["make_routine_api_date_sequence_display_cache_key", "routine-api-date-sequence-display", "date_sequence_display_mode",
           "def structure", "routine-api"]
hits = {n: 0 for n in needles}
files = 0
for m in t.getmembers():
    if m.isfile() and m.name.endswith(".py"):
        files += 1
        text = t.extractfile(m).read().decode("utf8", "ignore")
        for n in needles:
            if n in text:
                hits[n] += 1
print({"sdist": "wger-2.1.tar.gz", "python_files": files, "files_containing": hits,
       "scenario_code_present": any(hits[n] for n in needles[:3])})
