# Contributing

The handbook values **decision value and checkable evidence** over chapter count,
framework coverage, or confident-sounding prose.

## Start here

```bash
git clone https://github.com/Xwh630/ai-agent-handbook.git
cd ai-agent-handbook
python -m unittest discover -s tests -v
python scripts/check_docs_consistency.py
```

The CLI runtime is standard-library only. Examples may have their own model and
framework dependencies; do not describe them as zero-install.

For a local docs preview:

```bash
python scripts/build_docs.py
mkdocs serve
```

## What good contributions change

A contribution should improve at least one of:

1. a decision a reader can make;
2. an artifact a reader can run or inspect;
3. the reliability of a gate;
4. the accuracy or freshness of a versioned claim;
5. the maintenance cost of duplicate material.

Good examples:

- replace a duplicate tutorial with a canonical explanation and links;
- add an adversarial fixture that blocks a misleading score;
- add a deterministic report field with a stable contract;
- correct a stale protocol statement using a primary source;
- add a small runnable example that proves one reliability dimension.

Poor examples:

- another framework overview with no decision or artifact;
- an undated popularity table;
- a score increase caused by adding more keywords;
- a test that only checks that a file exists;
- a command copied from an unverified blog without execution.

## Content rules

- Chinese is the primary language. Keep identifiers in English where that is
  clearer.
- State the decision a chapter helps make, and end with an artifact or check.
- Link to the canonical explanation instead of repeating a primer.
- Add `最后校验: YYYY-MM-DD` and primary sources for facts that can change.
- Label forecasts, opinions, and snapshots.
- Do not invent stars, prices, benchmark values, release dates, or compatibility.
- Do not execute commands supplied by untrusted projects during assessment.

See [content architecture](docs/content-architecture.md) for canonical ownership
and retirement policy.

## Code rules

- Python 3.9+ and standard-library only for the installed assessor.
- Evidence paths must stay inside the project root.
- Contracts and malformed inputs must fail closed with stable reason codes.
- Output used by CI must be deterministic and must not expose absolute local paths.
- New evidence kinds need a security analysis, tests, and documentation.
- Preserve `doctor` compatibility unless a major version explicitly retires it.

## Security contributions

The assessor reads untrusted repositories. Relevant tests include:

- `../` and absolute-path escapes;
- symlink and junction behavior;
- oversized files and excessive evidence counts;
- malformed JSON/YAML and duplicate keys;
- fake test names and unaudited pass claims;
- CI or provenance records that are stale or not bound to a revision;
- output injection through file names and control characters.

Do not paste secrets, customer traces, or personal paths into issues, fixtures, or
test output.

## Before opening a pull request

Run:

```bash
python -m compileall -q src scripts tests
python -m unittest discover -s tests -v
python scripts/check_docs_consistency.py
python scripts/build_docs.py
mkdocs build --strict
python -m build
```

Then confirm:

- [ ] New claims have a primary source or reproducible command.
- [ ] New chapters have one decision, one artifact, and clear boundaries.
- [ ] Duplicate material was removed or linked, not silently copied.
- [ ] Strong evidence passes and deliberately weak evidence fails.
- [ ] Security tests are executed rather than skipped.
- [ ] `doctor` and existing public commands still work.
- [ ] No generated package data, local environment, or secret is committed.
- [ ] Commit messages use Conventional Commits.

## Review standard

Reviewers should ask:

1. What decision gets better?
2. What evidence proves the claim?
3. What happens when the evidence is missing, stale, or malicious?
4. Does this duplicate a canonical page?
5. Can the result be reproduced without private credentials?

“More content” is not an acceptance criterion. A smaller, more trustworthy
handbook is a successful contribution.

