# droid-demo

A repo displaying works for Guildmas.

## Stop D: 'Twas the Night

This repository contains a working Factory Automation that runs a scheduled **Naughty-or-Nice Repository Sweep**. It scans source files for unfinished-work markers and produces a festive, actionable Markdown report.

- [Automation setup and proof](AUTOMATION.md)
- [Scanner](scripts/naughty_or_nice.py)
- [Sample report](reports/naughty-or-nice.md)
- [Tests](tests/test_naughty_or_nice.py)

Run it with:

```bash
python3 scripts/naughty_or_nice.py --repo .
```

Run the tests with:

```bash
python3 -m unittest discover -s tests -v
```
