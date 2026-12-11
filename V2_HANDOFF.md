# Agent ROS v2 engineering handoff

Status: implementation complete and locally verified. The integration owner should
still perform a clean-build review after merging.

## Delivered

- `handbook assess` and `handbook report`.
- Strict JSON/YAML contract loading without a third-party runtime dependency.
- Eight reliability dimensions and E0-E4 evidence rules.
- Path confinement, bounded file reads, deterministic output, and safe failure
  semantics.
- A deterministic offline reference project at
  `examples/12-agent-ros-reference`.
- A deliberately weak E1 fixture at `examples/13-weak-agent`.
- Unit, CLI, path-safety, evidence, rendering, and reference-project tests.
- A GitHub workflow that tests Python 3.9/3.12, rebuilds evidence, rejects drift,
  enforces E3 on the reference project, and confirms the weak fixture fails E2.
- Updated package metadata, action metadata, README, docs, and LLM index.

## Commands and results

```text
python -m compileall -q src\agent_handbook\ros
RESULT: pass

$env:PYTHONPATH='src'; python -m unittest discover -s tests -v
RESULT: 91 tests run, OK; 2 symlink tests skipped on this Windows host because
symbolic-link creation is unavailable.

python examples/12-agent-ros-reference/agent.py verify
RESULT: pass

handbook assess examples/12-agent-ros-reference --json
RESULT: overall E3, score 85/100, confidence 0.80.

handbook assess examples/13-weak-agent --json
RESULT: overall E1, score 25/100; E2 gate exits 1.
```

## Risks

- The assessment is static. A self-authored artifact can be internally consistent
  without proving that its test was executed. The report says this explicitly.
- CI and monitor evidence are structurally checked, but not independently attested
  in v2.0. Revision binding, signatures, and freshness belong in v2.1.
- Symbolic-link coverage must run on Linux CI; it is skipped on the current Windows
  host because link creation is not available.
- Windows alternate data streams (`file.txt:stream`) should be hardened before the
  contract is treated as a hostile-code boundary in all deployment scenarios.
- A total evidence-byte budget and a stricter all-symlink policy are worthwhile
  follow-ups; per-file and per-dimension limits already exist.

## Integration order

1. Merge the core CLI, contract, tests, and fixtures.
2. Run `compileall` and the full unittest suite from a clean environment.
3. Run the E3 reference gate and confirm the E1 weak fixture fails E2.
4. Reconcile separate product-review prose with the actual
   `handbook.contract.{json,yaml,yml}` schema.
5. Merge the final README, docs navigation, skill package, and changelog.
6. Build the wheel/sdist and docs site.

