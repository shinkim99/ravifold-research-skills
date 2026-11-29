![Ravifold folded-paper cover](docs/ravifold-cover.webp)

# Ravifold Research Audit Skills

[한국어](README.ko.md) · [Download v0.2.0](https://github.com/shinkim99/ravifold-research-skills/releases/tag/v0.2.0) · [All Ravifold tools](https://github.com/shinkim99/ravifold-workflow-skills)

**A Ravifold project** · Codex + Claude Code

Two Python-backed Agent Skills for auditing battery rate reports and CNT conductivity measurements. Each ZIP includes the skill instructions, a command-line checker, and a runnable synthetic example.

| Skill | What it checks | Download |
| --- | --- | --- |
| [Cycle Rate Audit](skills/cycle-rate-audit/SKILL.md) | Completed cycles, discharge mapping, active-mass normalization, baseline rate and recovery | [ZIP](https://github.com/shinkim99/ravifold-research-skills/releases/latest/download/cycle-rate-audit.zip) |
| [CNT Percolation Audit](skills/cnt-percolation-audit/SKILL.md) | Direction, loading basis, independent specimen counts, and a declared conductivity crossover | [ZIP](https://github.com/shinkim99/ravifold-research-skills/releases/latest/download/cnt-percolation-audit.zip) |

## Install and try

Extract the ZIP and move its root skill folder to `~/.agents/skills/` for Codex or `~/.claude/skills/` for Claude Code. Python 3.10+ is sufficient. Invoke `$cycle-rate-audit` or `$cnt-percolation-audit` in Codex, or use the corresponding slash command in Claude Code.

Run the included example from within either skill directory.

```bash
python scripts/audit_cycle_rate.py references/sample.json
python scripts/audit_percolation.py references/sample.json
```

### Recovery from discharge capacity in mAh

For one cell, active mass cancels in the ratio of mean discharge capacities. Run the following command when the individual mass or a reported result is unavailable.

```sh
python scripts/audit_cycle_rate.py references/sample.json --calculate-recovery
```

The result gives both mean capacities in mAh and the cycle numbers used. On the same 0.5C baseline and return steps, the Cambridge full cell 3615 gave 98.34235% and half-cell 2365 gave 99.65738%. Ratios taken from cellpy-core 0.2.6 cycle summaries agreed within 0.0000000001 percentage points after the same direction and phase mapping. These are reconstructed values. The source provides no independent reported recovery for this check. [Cambridge](https://doi.org/10.17863/CAM.95738) · [cellpy-core](https://github.com/cellpy/cellpy-core)

## Validation evidence

- Battery examples cover missing cycles, denominator changes, and recovery at the wrong rate. Public measurements reproduced two same-rate recoveries and matched Warwick DD001 discharge capacities to its report. Complete audit inputs were unavailable for those measurements. [Cambridge data](https://doi.org/10.17863/CAM.95738) · [Warwick data](https://doi.org/10.17632/wwhm2frfmy.1)
- The CNT example returns separate crossover intervals by direction. In the public PC/MWCNT case, individual readings were available, but independent specimen IDs were unavailable and the thickness direction lacked measurements above the conductivity criterion. The checker returned inconclusive. [Open measurement data](https://doi.org/10.5281/zenodo.13309199)

The battery tool expects normalized data and evidence for the step mapping. The CNT tool reports a bounded observed crossover for the chosen criterion. Model-based threshold estimation is outside the checker’s scope.

## Development

Run `python -m unittest discover -s tests` from the repository root. Find the detached checksums in [Releases](https://github.com/shinkim99/ravifold-research-skills/releases/latest).

[MIT License](LICENSE).
