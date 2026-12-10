# Factory Automation: Naughty-or-Nice Repository Sweep

A scheduled Droid scans this repository for unfinished-work markers and returns a festive Markdown report. Urgent markers are sorted to the top, owners are recognized with `TODO(name):` syntax, and clean files make the nice list.

## Trigger and behavior

- **Trigger:** remote Factory schedule, `0 9 * * *` (daily at 09:00, using the automation runner's configured timezone).
- **Runner:** fresh Factory Environment named `droid-environment`.
- **Action:** clone the public repository, run `python3 scripts/naughty_or_nice.py --repo .`, read the generated report, and return it as the run result.
- **Side effects:** the automation does not commit or push changes. Its report is generated in the run workspace.
- **Model:** Factory's lowest-cost available model, because this is a mechanical scheduled job.

## Run it locally

```bash
python3 scripts/naughty_or_nice.py --repo .
open reports/naughty-or-nice.md
```

The scanner recognizes `TODO`, `FIXME`, `HACK`, and `XXX` in common source formats. Add `naughty-or-nice:ignore` to a source line to exclude it. Markdown, binary files, files over 1 MB, dependencies, and build outputs are skipped.

## Recreate the Factory Automation

Create a remote scheduled automation in Factory with the settings above and this prompt:

```text
Build and run the Guildmas Naughty-or-Nice repository sweep.

Start with a fresh workspace at /tmp/guildmas-naughty-or-nice. Remove only that generated directory if it exists, then clone https://github.com/HaishenTangsan258/droid-demo.git into it with git clone --depth 1. Change into the cloned repository and run:

python3 scripts/naughty_or_nice.py --repo . --output reports/naughty-or-nice.md

Read reports/naughty-or-nice.md and return the complete report in your final message. State the number of open markers and source files scanned. Do not edit, commit, or push the repository. This run is the proof of execution for Guildmas Stop D.
```

## Proof of execution

- **Live automation:** [Guildmas Naughty-or-Nice Sweep](https://app.factory.ai/automations/887dd28e-184e-41ac-a98f-18f29baf8046)
- **Automation ID:** `887dd28e-184e-41ac-a98f-18f29baf8046`
- **First run:** [run session](https://app.factory.ai/sessions/1431b460-f0c2-4185-8538-bd7522c00250), observed as **success** at 2026-12-10 04:25 UTC.
- **Fresh-clone verification:** all 5 tests passed; the scanner generated a report with 3 open markers across 3 source files.
- **Checked-in sample:** [reports/naughty-or-nice.md](reports/naughty-or-nice.md).

The live automation and its run sessions are private to the repository owner. The GitHub repository and checked-in sample are the public submission artifacts.
