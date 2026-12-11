# v2 release checklist

Every item is a release gate. A skipped security test is not a pass.

## 1. Source and package

```bash
python -m compileall -q src scripts tests
python -m unittest discover -s tests -v
python scripts/check_docs_consistency.py
python -m build
python scripts/build_cli.py --verify-only
```

Confirm:

- [ ] The CLI has no third-party runtime dependency.
- [ ] Wheel and sdist contain chapters, data, `ros/`, and the examples needed by
      documented commands.
- [ ] `doctor`, `assess`, `report`, `search`, `new`, `list`, `open`, and `stars`
      all import and print help.
- [ ] `doctor` JSON retains its existing fields and adds `findings` without
      breaking consumers.
- [ ] Version strings agree in `pyproject.toml`, package metadata, action docs,
      changelog, and release tag.

## 2. Strong and weak evidence

```bash
PYTHONPATH=src python -m agent_handbook.cli assess examples/12-agent-ros-reference --json
PYTHONPATH=src python -m agent_handbook.cli assess examples/12-agent-ros-reference --min-level E3 --min-score 80 --exit-code
PYTHONPATH=src python -m agent_handbook.cli assess examples/13-weak-agent --min-level E2 --exit-code
```

Confirm:

- [ ] The reference project reports E3 and 85/100.
- [ ] All eight dimensions are reported separately.
- [ ] The weak project reports E1 and the E2 command exits `1`.
- [ ] JSON output contains no machine-specific absolute path.
- [ ] Two identical runs produce byte-identical JSON.

## 3. Reproducible evidence

```bash
python examples/12-agent-ros-reference/agent.py run
python examples/12-agent-ros-reference/agent.py verify
git diff --exit-code -- examples/12-agent-ros-reference/evidence
python -m unittest discover -s examples/12-agent-ros-reference/tests -v
```

Confirm:

- [ ] Evidence files use LF consistently on Windows and Linux.
- [ ] Running from the repository root writes to the reference project's own
      evidence directory.
- [ ] Regeneration does not depend on the current working directory.
- [ ] Committed evidence equals freshly generated evidence.

## 4. Threat model and malformed inputs

Run on Linux CI where symlinks, FIFOs, and junction-like behavior can be covered:

```bash
python -m unittest tests.test_paths tests.test_evidence tests.test_contract -v
python -m unittest tests.test_doctor_security_contract -v
```

Required cases:

- [ ] `..`, absolute paths, drive paths, and root-escaping symlinks fail closed.
- [ ] File/directory symlinks are not silently followed by the legacy scanner.
- [ ] Special files do not block scanning.
- [ ] Oversized contracts and evidence files fail deterministically.
- [ ] Malformed JSON/YAML, duplicate keys, tabs, and unsupported YAML constructs
      return stable errors.
- [ ] Untrusted `command` evidence is never executed.
- [ ] Comments, docstrings, and simple string constants do not earn doctor points.
- [ ] Evidence count and total bytes cannot create an unbounded scan.

## 5. Contract semantics

Confirm:

- [ ] The overall level is the minimum across eight dimensions.
- [ ] Static implementation files alone remain E1.
- [ ] A run artifact is required for E2.
- [ ] A test definition and a result artifact are both required for E3.
- [ ] CI evidence must invoke `handbook assess`; monitor/metric evidence is also
      required for E4.
- [ ] Invalid, missing, or failed evidence is reported with a reason and never
      silently ignored.
- [ ] `command` evidence is always `unsupported`.

## 6. GitHub Action

```yaml
- uses: Xwh630/ai-agent-handbook@main
  with:
    mode: assess
    min-level: E3
    min-score: 80
```

Confirm:

- [ ] `mode: doctor` remains backward compatible.
- [ ] `mode: assess` passes both `min-level` and `min-score`.
- [ ] Gate exit codes `0`, `1`, and `2` are tested or manually observed.
- [ ] The Markdown report reaches the Job Summary.
- [ ] PR comments are best-effort and never hide a failed gate.

## 7. Documentation

```bash
python scripts/build_docs.py
python scripts/check_docs_consistency.py
mkdocs build --strict
```

Confirm:

- [ ] Every internal link and anchor resolves.
- [ ] Agent ROS is the primary path; framework chapters are a reference atlas.
- [ ] `docs/agent-ros.md` is the only canonical contract schema page.
- [ ] Quickstart, glossary, README, chapter 25, and chapter 30 agree on dimension
      keys and E0–E4 semantics.
- [ ] No page claims that E3/E4 is a security certification.
- [ ] Time-sensitive facts have a verification date and primary source.

## 8. Release notes

Release notes must state:

- what changed in the evidence model;
- which commands are new;
- that `doctor` remains a heuristic legacy scan;
- that static assessment does not execute repository tests;
- that signed attestation, revision binding, and freshness are future work;
- how users can reproduce the strong/weak fixture results.

## 9. Final sign-off

| Role | Evidence reviewed | Result |
|---|---|---|
| Engineering | tests, package, fixtures | |
| Product/UX | quickstart, report semantics, anti-personas | |
| Security | path, resources, command execution, output injection | |
| Release owner | docs, changelog, tag, artifacts | |
