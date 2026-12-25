"""Pytest plugin for Keyed Values.

Run your normal test suite with the cache-key checks turned on:

    pytest --keyed-values=strict            # fail a test if the key leaks
    pytest --keyed-values=warn              # report leaks, don't fail
    pytest --keyed-values=strict --keyed-values-cost   # also report over-keying

Any test that exercises a @kv.cached function is checked. In strict mode a leak
fails that test and prints the witness pair (the two inputs that collide). Over-keying
findings (cache inputs that never change the result) are printed in a summary at the
end; they are advisory and never fail the build.

Installed automatically as a pytest plugin when the keyed-values package is installed.
"""
import pytest

from . import core as kv


def pytest_addoption(parser):
    group = parser.getgroup("keyed-values", "Keyed Values cache-key checks")
    group.addoption(
        "--keyed-values", action="store", dest="keyed_values", default="off",
        choices=["off", "warn", "strict", "deferred"],
        help="Run Keyed Values cache-key checks during tests (default: off).")
    group.addoption(
        "--keyed-values-cost", action="store_true", dest="keyed_values_cost", default=False,
        help="Also report over-keying: cache-key inputs that never change the result.")
    group.addoption(
        "--keyed-values-report", action="store", dest="keyed_values_report", default=None,
        metavar="FILE",
        help="Write a Markdown summary of the findings to FILE (for posting as a PR comment).")


def pytest_configure(config):
    mode = config.getoption("keyed_values")
    config._kv_enabled = mode != "off"
    config._kv_strict = mode in ("strict", "deferred")
    config._kv_deferred = mode == "deferred"
    config._kv_overs = []
    config._kv_leaks = []
    if config._kv_enabled:
        # Collect in 'warn' internally so findings never raise mid-test; the plugin
        # decides pass/fail at teardown, giving a clean pytest failure message.
        kv.configure(mode="deferred" if config._kv_deferred else "warn",
                     overkeying=config.getoption("keyed_values_cost"))
        kv.clear_inventory()        # start a fresh inventory for this run


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item):
    """Clears findings before each test and, in strict mode, fails the test on a leak -
    attributed to the test call itself, with the witness pair in the message."""
    config = item.config
    if not getattr(config, "_kv_enabled", False):
        return (yield)
    kv.clear_violations()
    try:
        result = yield
    finally:
        if getattr(config, "_kv_deferred", False):
            kv.flush(raise_on_violation=False)      # after the test body, so call counts asserted in it are unaffected
        for o in kv.over_keys():                 # stash before the next test clears them
            if str(o) not in {str(x) for x in config._kv_overs}:
                config._kv_overs.append(o)
        for v in kv.violations():
            if str(v) not in {str(x) for x in config._kv_leaks}:
                config._kv_leaks.append(v)
    leaks = kv.violations()
    if leaks and config._kv_strict:
        lines = "\n".join("  - " + str(v) for v in leaks)
        raise AssertionError("Keyed Values found cache-key leak(s):\n" + lines)
    return result


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    if not getattr(config, "_kv_enabled", False):
        return
    overs = getattr(config, "_kv_overs", [])
    leaks = getattr(config, "_kv_leaks", [])
    if overs:
        terminalreporter.section("Keyed Values: over-keying (cost)")
        terminalreporter.write_line(
            "These cache-key inputs never changed the result in the values tested. "
            "Dropping them would raise the cache hit rate. Review before removing.")
        for o in overs:
            terminalreporter.write_line("  - " + str(o))

    path = config.getoption("keyed_values_report")
    if path:
        _write_report(path, leaks, overs)


def _write_report(path, leaks, overs):
    lines = ["## Keyed Values cache-key report", ""]
    if not leaks and not overs:
        lines.append("No cache-key leaks or over-keying found in the checked tests. :white_check_mark:")
    if leaks:
        lines += [f"### Cache-key leaks ({len(leaks)}) :rotating_light:",
                  "One caller could be served another's cached result. Add the missing input to the key.",
                  ""]
        lines += [f"- {v}" for v in leaks] + [""]
    if overs:
        lines += [f"### Over-keying - cost ({len(overs)}) :moneybag:",
                  "These inputs never changed the result in the values tested. Dropping them raises the "
                  "cache hit rate and lowers cost. Review before removing.",
                  ""]
        lines += [f"- {o}" for o in overs] + [""]
    inv = kv.inventory()
    if inv:
        lines += [f"### Cache inventory ({len(inv)})",
                  "Every cache exercised by the tests, and what each key covers.",
                  "", kv.inventory_markdown(), ""]
    lines.append("<sub>Reported by [Keyed Values](https://github.com/KeerthikumarSampathkumar/keyed-values).</sub>")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
