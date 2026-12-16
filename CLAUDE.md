# Nutrimatic (Chris's fork)

A fork of [PuzzleTechHub/nutrimatic](https://github.com/PuzzleTechHub/nutrimatic) (formerly egnor/nutrimatic),
published as [chrisrude/nutrimatic](https://github.com/chrisrude/nutrimatic). `README.md` is upstream's: keep
fork notes here, not there.

## Purpose

- **Keep Nutrimatic building** on current toolchains (GCC 15, glibc 2.43, current mise).
- **Serve Brontitall** (src's `puzzle/brontitall/`). Its pattern helper links the parser from
  `~/nutrimatic/build`, and its goldens come from `find-expr` at d3dbf95.
- **Stage fixes to offer upstream.** For now that's the build fixes (#24, #25 and the candidate below). Later,
  if upstream responds well to those, it may include some of the upstream bugs that Brontitall found. Their
  plan is src's `puzzle/brontitall/docs/living/UPSTREAM-BUGS.md`, with each entry's "Fix in upstream". Don't
  start on those until Chris asks.

## Workflow

- **`main` is ours,** for agents and Brontitall. It can carry fork-only things, such as this file, without
  upstream's approval, and it isn't pushed to GitHub.
- **Landing:** agents push `agent/<topic>` branches to the handoff repo (`origin`), and Chris reviews them and
  lands them on `main` with the usual machinery.
- **GitHub's `master`** (chrisrude/nutrimatic) is the public fork: upstream's `master` plus what Chris chooses to
  publish. He keeps it in his own checkout and moves changes into it from `main` by cherry-pick, not merge.
- **Upstream PRs** go from their own branches cut from upstream `master`, which Chris pushes to his GitHub fork
  and submits himself. So each upstream-worthy change should stand on its own: one commit (or a few) per topic,
  not mixed with fork-only edits like this file.
- **GitHub access:** the agent VM has none. Read GitHub through its public API (`curl
  https://api.github.com/repos/...`); don't push there.

**What `main` may carry:**
- Build, tooling and docs changes: freely.
- A change to what the search or the parser does (fixing one of `UPSTREAM-BUGS.md`'s bugs, say): this changes
  what Brontitall's helper compiles and what `find-expr` prints. It lands on `main` only together with a
  Brontitall branch that remakes the affected goldens (src's `puzzle/brontitall/docs/timeline/PROJECT-PLAN.md`,
  "The agents' setup"). Until then it waits on its branch, or goes upstream.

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

Last verified 2026-12-15 at 9bbab58 (openfst 1.8.4; `main`'s 52e3a5e differs only in this file): setup, a
warning-free build, `test-expr` and the index steps all pass.

## Upstream PRs

| PR | Branch (chrisrude) | Change | Status |
|----|--------------------|--------|--------|
| [#24](https://github.com/PuzzleTechHub/nutrimatic/pull/24) | `gcc15` (ab77dd3) | Support compilation under GCC 15 | merged 2026-12-15 |
| [#25](https://github.com/PuzzleTechHub/nutrimatic/pull/25) | `glibc-2.43` (457d6b0) | Use gettext 1.0 under glibc 2.43 | merged 2026-12-15 |
| [#28](https://github.com/PuzzleTechHub/nutrimatic/pull/28) | `openfst-184` (5e8a6a0) | Update openfst to 1.8.4 | open, no review yet (2026-12-16) |

After merging, the maintainer asked whether newer dependencies could replace the two workarounds (findings of
2026-12-15, from sources and Conan Center's recipes; nothing new built):

- **openfst:** yes. `openfst/1.8.4` (on Conan Center) fixes the unused-template errors GCC 15 rejects
  (`fst.h:691-692`, `bi-table.h:328`; fixed in release commit google-research/openfst 584122a). The maintainer
  asked for the PR, and it's #28 (5e8a6a0, cut from upstream `master`; the same change as 9bbab58 here, whose
  commit message has the details and the tests). Both are on `main`. It drops `-Wno-template-body`
  (both places) and `-Wno-missing-template-keyword`. The other suppressions stay:
  - `-Wno-dangling-pointer`: GCC 13 and 14 warn in 1.8.4's `bi-table.h:166` at -O3. GCC 12 and 15 don't.
  - `-Wno-ignored-qualifiers`, `-Wno-sign-compare`, `-Wno-overloaded-virtual`, `-Wno-unused-parameter`, and
    clang's `-Wno-deprecated-copy`: 1.8.4's headers still trigger them.
  - `-Wno-vla`: our own `remove-markup.cpp`.

  Tested 2026-12-15:
  - A fresh setup and build: no warnings, `test-expr` passes, and the index steps work.
  - Brontitall's goldens: all 450 (`dev/`, `full/`, `deep/`, from src's `tools/golden.py`) are byte-identical
    with 1.8.4, at the same speed. So the bump changes no search result, and `main` can carry it without a
    Brontitall branch.
  - A compile matrix: the seven sources at -O3 `-Werror` under GCC 12.4, 13.3, 14.2 and 15.2 and clang 18.1
    and 21.1 (12 to 14 and 18 in a `podman` Ubuntu 24.04 container). All are clean with 1.8.4. With 1.8.2,
    GCC 14 and clang 21 fail on `fst.h:691`, and no flag turns that off.
  - Not tested: macOS / Apple clang, or a whole `dev_setup.py` run with a compiler older than GCC 15.
- **tre:** no. Conan Center has one tre, `cci.20230717` (commit 07e66d0, between v0.8.0 and v0.9.0, still
  calling itself 0.8.0), and its recipe pins `gettext/[>=0.21 <1]`, which resolves to 0.26: gettext itself
  then fails to compile under glibc 2.43. tre asks only for gettext 0.17's macros, so the fix is in Conan
  Center: widen the range to `<2`, or add tre 0.9.0 built from its release tarball (pre-generated `configure`,
  no `autoreconf`, no gettext). Until then the `[replace_tool_requires]` override stays.

### Conan Center PR: tre, `gettext/[>=0.21 <2]`

[#31749](https://github.com/conan-io/conan-center-index/pull/31749), opened 2026-12-15 by Chris from his fork
(`~/conan-center-index`), with a comment on #29681 naming tre, and linked from a comment on our upstream #25 so
the maintainer can follow it. CLA check green; CI is waiting for a team member to approve the run (first-time
contributor). Once it merges, the gettext `[replace_tool_requires]` in `dev_setup.py` can go.

The one-line recipe change in `recipes/tre/all/conanfile.py`. Conan Center has already accepted the same change for
pulseaudio: [#31355](https://github.com/conan-io/conan-center-index/pull/31355) first pinned `gettext/1.0`,
and the Conan team's reviewer (jcar87) asked for `[>=0.21 <2]` instead, then merged it the same day. The
open issue [#29681](https://github.com/conan-io/conan-center-index/issues/29681) reports our exact error
(gettext 0.26, glibc 2.43, `wchar.h:856`). There jcar87 asked which recipes to move to gettext 1.0 first.
Conan Center has no tre binaries for GCC 15 (only GCC 11 and 13 on Linux), so tre is always built from source
there.

Their process (CONTRIBUTING.md, docs/): a signed CLA (cla-assistant prompts on the first PR); one recipe per
PR (zbar has the same `<1` and would be its own PR); an issue first is "strongly suggested", which #29681
covers; a `package/<name>` branch in your fork; and the PR template's Summary, Motivation and Details
sections plus checklist, including "tested locally with a recent Conan". A Conan team approval merges it.

Tested 2026-12-15: `conan create recipes/tre/all/conanfile.py --version=cci.20230717 --build="tre/*"` (Conan
2.35.0, Ubuntu 26.04.1, GCC 15.2, glibc 2.43, without our override): `gettext/[>=0.21 <2]` resolved to 1.0,
tre built, and `test_package` passed. With the current recipe, `conan graph info` resolves gettext 0.26, which
has no binary for GCC 15.

Candidate, not yet offered: 8959d9e, "Create the venv with current mise; README build and index fixes".
It applies cleanly to upstream `master` (63645a7) on its own, and fixes the scripted setup for anyone on current
mise (no venv is created, so the pkg-config step fails). To offer it: `git switch -c mise-venv 63645a7 && git
cherry-pick 8959d9e`, push, and open the PR, saying it is independent of #24 and #25 but was tested together
with them. The same cherry-pick onto GitHub's `master` would publish it there without waiting on upstream.

- [ ] Follow-ups that wait on others (check at the start of a session here): when Conan Center #31749 merges,
  drop the gettext override from `dev_setup.py` (check that `conan install` without it resolves gettext 1.0 and
  builds). When #28 is merged or gets review, update its row in the table above.
- [x] [ME] Open the openfst 1.8.4 PR upstream. Done 2026-12-16: #28.
- [ ] [ME] `main` now carries openfst 1.8.4, but `~/nutrimatic` is still at 4c77814 with 1.8.2 in its
  `conan.tmp`: pull it, then rerun `./dev_setup.py` and `mise exec -- conan build .` there before
  Brontitall's next build (the goldens don't change: all 450 were byte-identical with 1.8.4) -- pass:
  `~/nutrimatic/build/dep-info/openfst.pc` says `Version: 1.8.4`; unblocks: Brontitall building against the
  same openfst as upstream
- [ ] [ME] Now that #24 and #25 are merged upstream, decide whether to offer more: 8959d9e as a third PR, and
  any of `UPSTREAM-BUGS.md`'s fixes -- pass: each is opened (and added to the table) or dropped here with the
  reason; unblocks: upstream users on current mise, and agent work on upstream bug fixes
