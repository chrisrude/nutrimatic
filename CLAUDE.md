# Nutrimatic (Chris's fork)

A fork of [PuzzleTechHub/nutrimatic](https://github.com/PuzzleTechHub/nutrimatic) (formerly egnor/nutrimatic),
published as [chrisrude/nutrimatic](https://github.com/chrisrude/nutrimatic). `README.md` is upstream's: keep
fork notes here, not there.

## Workflow

Agents push `agent/<topic>` branches to the handoff repo (`origin`); Chris reviews and lands them on `main`,
pushes to GitHub (`master`), and opens upstream PRs for selected changes himself. The agent VM has no GitHub
credentials: read GitHub through its public API (`curl https://api.github.com/repos/...`), don't push there.

An upstream PR is a branch cut from upstream `master` with the change cherry-picked onto it, so each change
should stand on its own: one commit (or a few) per upstream-worthy topic, not mixed with fork-only edits like
this file.

## Build and test

On Ubuntu 26.04 (GCC 15.2, glibc 2.43, mise 2026.12), from a fresh clone:

    ./dev_setup.py                  # mise Python + venv.tmp, Conan deps into conan.tmp/ (builds openfst)
    mise exec -- conan build .      # binaries in build/

There is no test suite. Test with:

- `build/test-expr`: a self-test of the expression engine (10 cases); silent with exit 0 on success, prints
  `FAIL` and exits 1 otherwise. Run it from a scratch directory: it writes `test-expr.index` to the current
  directory.
- The README's "To build an index" steps on a few small text files: `make-index` per shard, `merge-indexes`,
  then `find-expr <index> <expr>` (try a word, an anagram `<eat>` and a pattern `nutri.*`).

Last verified 2026-12-15 at 8959d9e: setup, a warning-free build, `test-expr` and the index steps all pass.

## Upstream PRs

| PR | Branch (chrisrude) | Change | Status |
|----|--------------------|--------|--------|
| [#24](https://github.com/PuzzleTechHub/nutrimatic/pull/24) | `gcc15` (ab77dd3) | Support compilation under GCC 15 | open, no review yet (2026-12-15) |
| [#25](https://github.com/PuzzleTechHub/nutrimatic/pull/25) | `glibc-2.43` (457d6b0) | Use gettext 1.0 under glibc 2.43 | open, no review yet (2026-12-15) |

Candidate, not yet offered: 8959d9e, "Create the venv with current mise; README build and index fixes".
It applies cleanly to upstream `master` (63645a7) on its own, and fixes the scripted setup for anyone on current
mise (no venv is created, so the pkg-config step fails). To offer it: `git switch -c mise-venv 63645a7 && git
cherry-pick 8959d9e`, push, and open the PR, saying it is independent of #24 and #25 but was tested together
with them.

- [ ] [ME] Once #24 and #25 are handled upstream, decide whether to offer 8959d9e as a third PR -- pass: it is
  opened (and added to the table) or dropped here with the reason; unblocks: upstream users on current mise
