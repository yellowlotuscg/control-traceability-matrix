# control-traceability-matrix

A small tool that builds a control traceability matrix for a NIST SP 800-53 Rev 5 subset, written in the shape of a FedRAMP Moderate review. It links each control to workpapers, findings, and a residual-risk register, then writes a CSV, a short Markdown matrix, and a gap report.

This is a portfolio project. The point is the traceability: a control was tested, or the gap is written down, and residual risk is either being worked or formally accepted. It does not certify FedRAMP compliance. It is not an official OSCAL implementation.

`examples/` is made up. The system, the borough, and the people are fictional. Nothing in this repo is a customer assessment.

## Quick start

Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
ctm build examples -o out
ctm validate examples
```

`ctm build` writes:

- `out/traceability-matrix.csv`
- `out/traceability-matrix.md`
- `out/gap-report.md`

`out/` is gitignored.

`ctm validate` prints the checks. It exits 0 when there is no error, which is the case for this example. Overdue milestones and expired acceptances are listed either way. Pass `--strict` to exit 1 on those. On this example, `--strict` exits 1: two milestones are past due as of 2026-06-01, and one acceptance expired in May.

`--as-of YYYY-MM-DD` reruns the date checks against another day without editing the YAML.

The example run ends with:

```text
10 controls, 0 errors, 2 overdue milestones, 1 expired acceptance
```

## Example matrix

Harborline Permits, system id HLS-PERMITS. Procedures ran in March 2026. The register is as of 1 June 2026. Catalog titles are paraphrases, not the NIST names.

| Control | Title | Workpapers | Findings | Residual risk | Acceptance | Overdue |
| --- | --- | --- | --- | --- | --- | --- |
| AC-2 | Account lifecycle | WP-AC-2-01, exception, Owen Blake, 2026-03-11 | F-AC2, open | R-AC2, moderate, mitigate | none | M-AC2-1 due 2026-04-30 Priya Raman |
| AC-6 | Limit access to the job | WP-AC-6-01, pass, Owen Blake, 2026-03-12 | none | none | none | none |
| AU-2 | Which events get logged | WP-AU-2-01, exception, Helen Brooks, 2026-03-13 | F-AU2, open | R-AU2, high, mitigate | none | none |
| AU-6 | Reviewing logs | WP-AU-6-01, pass, Helen Brooks, 2026-03-13 | none | none | none | none |
| CM-3 | Controlling changes | WP-CM-3-01, exception, Owen Blake, 2026-03-17 | F-CM3, closed | R-CM3, low, accept | R-CM3, expired, 2026-05-01 | none |
| CM-6 | Configuration baseline | WP-CM-6-01, pass, Owen Blake, 2026-03-17 | none | none | none | none |
| IA-2 | Authenticating organizational users | WP-IA-2-01, pass, Helen Brooks, 2026-03-19 | none | none | none | none |
| IR-4 | Handling incidents | WP-IR-4-01, pass, Dana Cho, 2026-03-18 | F-IR4, closed | R-IR4, low, accept | R-IR4, current, 2026-12-31 | none |
| RA-5 | Vulnerability scans | WP-RA-5-01, exception, Owen Blake, 2026-03-20 | F-RA5, open | R-RA5, high, mitigate | none | M-RA5-1 due 2026-05-15 Luis Ortega |
| SI-2 | Installing fixes | none | F-SI2, open | none | none | none |

The gap report from the same command calls out four things:

- SI-2 has open finding F-SI2 and no workpaper. The patch sample was not pulled, and it has no risk row yet.
- M-AC2-1, name an owner for svc-batch and svc-reports or disable them, was due 30 April and is still open.
- M-RA5-1, add the container registry to the monthly scan, was due 15 May and is still open.
- R-CM3 was accepted by Dana Cho through 1 May. The change-board milestone is already complete. The acceptance was never renewed or closed.

M-AC2-2, M-AU2-1, and M-RA5-2 are still open and not due yet. R-IR4 is accepted through 31 December 2026. AC-6, AU-6, CM-6, and IA-2 are passes with no finding.

The CSV has the same controls with the columns split out (owner, tested-by, dates, ratings). `open_milestones` in the CSV is every milestone still open, which includes the overdue ones. `overdue_milestones` is the subset.

## Files

`examples/` is one assessment:

- `assessment.yaml` — system, baseline, the procedure window, and `as_of` (the day the register is judged against).
- `catalog.yaml` — id, family, paraphrased title, one-line statement, and whether the control is in scope.
- `evidence.yaml` — workpapers. Each has an id, a control, an owner, who tested it, a date, and a result: `pass`, `exception`, or `not_tested`.
- `findings.yaml` — findings, each mapped to a control and, when there is one, to the workpaper.
- `risks.yaml` — likelihood, impact, treatment (`mitigate` or `accept`), an acceptance block when the treatment is accept, and milestones.

A workpaper result is what the test showed that day. Finding status is where the issue stands now. They can differ. CM-3 was an exception, and the finding is closed.

The command is `ctm`. The Python package is `control_traceability`. Tests call the checks directly.

## Checks

1. Every finding, workpaper, and risk names a control in the catalog. A finding's workpapers have to exist and sit on the same control. If a risk points at a finding, that finding is on the same control.
2. Every in-scope control has a workpaper that was performed (`pass` or `exception`), or an open finding that records the gap. A closed finding with no workpaper does not cover the control. `not_tested` does not count as performed. A control with neither is an error (`missing_coverage`), not a blank row.
3. A milestone with status `open` and a due date before `as_of` is overdue. Due on `as_of` is still in date. `complete` is never overdue.
4. Treatment `accept` needs an owner and an expiry. A date before `as_of` is expired. The expiry date itself is still current. Treatment `mitigate` cannot also have an acceptance block.

An exception with no finding on that control is an error. The loader rejects duplicate ids and fields it does not recognize, before these checks run.

Residual risk is a 3 by 3 table, not a formula. Likelihood and impact are low, moderate, or high.

| Likelihood \ Impact | low | moderate | high |
| --- | --- | --- | --- |
| low | low | low | moderate |
| moderate | low | moderate | high |
| high | moderate | high | high |

A high paired with a low is moderate. I did not multiply the two ranks. Moderate times moderate would then come out worse than high times low, which is not the judgment I wanted. This is not NIST SP 800-30. It is the scale these files use.

The milestones are the part of a POA&M kept here: an action, an owner, a due date, and open or complete. There is no FedRAMP POA&M template, no vendor-dependency flag, and no history of milestone changes.

## What this is not

OSCAL has a catalog, assessment results, and a POA&M. The YAML is loosely that shape, then cut down. This tool does not read or write OSCAL JSON or XML. It does not do profiles, resolved catalogs, or assessment plans.

The ten controls are base controls only: AC-2, AC-6, AU-2, AU-6, CM-3, CM-6, IA-2, IR-4, RA-5, SI-2. No enhancements, no inheritance, no customer responsibility matrix. A clean `ctm validate` means the files are consistent. It does not mean a system is authorized.

## Tests

```bash
ruff check .
pytest
```

GitHub Actions runs both on Python 3.12.

## Disclaimer

This is a learning and portfolio tool. It does not certify FedRAMP compliance, FISMA compliance, or any other authorization decision. It is not an official OSCAL implementation. The report is only as good as the YAML you feed it. The assessment in `examples/` is synthetic.
