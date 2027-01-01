#!/usr/bin/env python3
"""Tests for p0b_stageB.py on made-up names. Run: python3 run_tests_b.py | tee TESTS_B_OUTPUT.txt"""
import sys; sys.argv = ["x"]
import p0b_stageB as b
F = []
def check(n, c):
    print(("PASS " if c else "FAIL ") + n); 
    if not c: F.append(n)
names = ["flask-cachelib-x", "Django-Cache-Thing", "cache", "fastapi-cache-plus", "plain-flask", "redis-caching-for-starlette", "CachetoolsDjango"]
got = b.filter_pypi_names(names)
check("filter keeps cache+framework names", got == ["Django-Cache-Thing", "CachetoolsDjango", "fastapi-cache-plus", "flask-cachelib-x", "redis-caching-for-starlette"] or set(got) == {"flask-cachelib-x", "Django-Cache-Thing", "fastapi-cache-plus", "redis-caching-for-starlette", "CachetoolsDjango"})
check("filter drops names with no framework", "cache" not in got and "plain-flask" not in got)
infos = [("a", "2020-12-31"), ("b", "2024-01-01"), ("c", "2026-06-01"), ("d", ""), ("e", "2026-06-01")]
o = b.order_pypi(infos)
check("order drops stale and unreleased", [n for n, _ in o] == ["c", "e", "b"])
check("order newest first, ties by name", o[0][0] == "c" and o[1][0] == "e")
check("order respects take", len(b.order_pypi([("n%d" % i, "2026-01-01") for i in range(40)])) == 25)
check("queries fixed at 5 + 5", len(b.NPM_B) == 5 and len(b.CRATES_B) == 5)
print("ALL PASSED" if not F else "FAILED " + str(F)); sys.exit(1 if F else 0)
