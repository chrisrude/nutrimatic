# Nutrimatic (Chris's fork)

A fork of [PuzzleTechHub/nutrimatic](https://github.com/PuzzleTechHub/nutrimatic) (formerly egnor/nutrimatic),
published as [chrisrude/nutrimatic](https://github.com/chrisrude/nutrimatic). `README.md` is upstream's: keep
fork notes here, not there.

## Purpose

- **Keep Nutrimatic building** on current toolchains (GCC 15 and 16, glibc 2.43, current mise).
- **Serve Brontitall** (`~/brontitall`, a repo of its own). Its pattern helper links the parser from
  `~/nutrimatic/build`, and its goldens come from `find-expr` at d3dbf95. For its Wikipedia titles, `make-index
  --fold` folds the corpus's letters to ASCII ("`make-index --fold`" below).
- **Stage fixes to offer upstream.** For now that's the build fixes (#24, #25, #28, #29 and #30).
  Later, if upstream responds well to those, it may include some of the upstream bugs that Brontitall found. Their
  plan is Brontitall's `docs/living/UPSTREAM-BUGS.md`, with each entry's "Fix in upstream". Don't start
  on those until Chris asks.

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
  Brontitall branch that remakes the affected goldens (Brontitall's `docs/timeline/PROJECT-PLAN.md`,
  "The agents' setup"). Until then it waits on its branch, or goes upstream.

## Build and test

On Ubuntu 26.04 (GCC 15.2, glibc 2.43, mise 2026.12), from a fresh clone:

    ./dev_setup.py                  # mise Python + venv.tmp, Conan deps into conan.tmp/ (builds openfst)
    mise exec -- conan build .      # binaries in build/

**After a dependency changes** (a new openfst, say), remove `build/` first, then run both steps again. Conan runs
`meson setup` on the existing `build/`, which meson treats as already configured, so it keeps its cached
dependency lookups ("Dependency openfst found: YES 1.8.2 (cached)"). The build then looks for headers in the old
package, which `dev_setup.py`'s cache cleanup may have removed ("fst/mutable-fst.h: No such file or
directory"). `./dev_setup.py` regenerates `build/dep-info` from Conan's cache, so this costs no dependency
rebuild. Seen 2026-12-16, rebuilding `~/nutrimatic` from openfst 1.8.2 to 1.8.4. Upstream users pulling #28
into an existing checkout hit the same, so Chris described it and the fix in a comment on #28. A fix upstream
(a README note, or making the build recheck dependencies) is a candidate PR, not yet tried.

Test with:

- `meson test -C build`, after `. build/dep-info/conanbuild.sh` (Conan's meson): `make-index` with and without
  `--fold` on `source/fold-cases.tsv` and cases of its own. Without meson: `python3 source/test-fold.py
  build/make-index build/dump-index source/fold-cases.tsv`.
- `build/test-expr`: a self-test of the expression engine (10 cases); silent with exit 0 on success, prints
  `FAIL` and exits 1 otherwise. Run it from a scratch directory: it writes `test-expr.index` to the current
  directory.
- The README's "To build an index" steps on a few small text files: `make-index` per shard, `merge-indexes`,
  then `find-expr <index> <expr>` (try a word, an anagram `<eat>` and a pattern `nutri.*`).

Last verified 2026-12-16 at `main` 4c44fef (openfst 1.8.4, #29 and #30 merged), from a fresh clone without uv:
setup (no gettext override; Conan resolved gettext 1.0 for tre), a warning-free build, `test-expr` and the
index steps all pass. With uv installed, the same was tested on #30's branch (see "Upstream `master` after #28"
below).

### GCC 16 (Fedora 45), 2026-12-18

Upstream `master` and our `main` both fail on Fedora 45 (GCC 16.2.1, mise 2026.12.11), before anything builds:
`conan install` rejects `compiler.version=16`, since `dev_setup.py` pins Conan 2.16.1, whose settings stop at GCC
15.1. GCC 16 is in Conan's settings from 2.30.0. Branch `agent/gcc16` has the fix as one upstream-ready commit
(163d82e), with no Conan Center change needed:

- **Conan 2.35.0.** From 2.30, Conan's MesonToolchain takes Meson's `default_library` from `package_type` (library
  types only) rather than the `shared` option. Ours is `"application"`, so Meson's default, shared, applied, and
  `find-anagrams` failed to link (`IndexReader` in `libindex.so`: "DSO missing from command line"). So 2.30+
  can't come without the second change:
- **`conanfile.py` sets `default_library` from `shared`** in a `generate()`, restoring the static libraries.

A second commit (cb92cad) adds Fedora's packages to the README: `gcc-c++ make perl`. Fedora's `perl-interpreter`
lacks `File::Compare`, which the Conan-built autoconf needs for tre's `autoreconf`. Chris hit that first; on
his box, installing the system autoconf and automake pulled it in.

Tested 2026-12-18:
- Fedora 45 in a `podman` container with only `gcc-c++ make perl` and mise added: setup, a warning-free build,
  `test-expr`, and the index steps. Run it as a non-root user (`--userns=keep-id --user`). As root in rootless
  podman, Python's tarfile can't chown openfst's files to their unmapped uid (595065), so it skips their chmod
  too, and `configure` isn't executable ("Permission denied", error 126).
- Ubuntu 26.04 (GCC 15.2), fresh clone: the same, with no warnings.
- The index steps on three small texts: the indexes and `find-expr` output are byte-identical across Fedora/GCC
  16, Ubuntu with Conan 2.35 and `~/nutrimatic/build` (Conan 2.16.1). So `main` can carry the change without a
  Brontitall branch.
- Chris's Fedora machine (GCC 16.2.1, mise 2026.12.11), in his existing checkout with 163d82e's change: setup
  and build pass. That also covers moving an existing `conan.tmp/` from Conan 2.16.1 to 2.35.
- Not tested: `shared=True` (it would need `find-anagrams` and `find-phone-words` to
  link `index_lib` too); clang; macOS.

## `make-index --fold` (Brontitall's N1), 2026-12-28

Brontitall's Wikipedia titles (its `docs/timeline/WIKI-TITLES.md`, "The letters folded" and N1) want an index
whose text has its letters folded to ASCII, the way its key function, `normalize(title, Norm::Folded)` in
`crates/titles/src/normalize.rs`, folds the titles: so that the corpus's `Beyoncé` is `beyonce`, not `beyonc`.
`make-index --fold outfileprefix` does that. Without `--fold`, `make-index` is unchanged.

**The rule:** UTF-8, NFKD; combining marks (General_Category M) dropped, and `‘` `’` `ʹ` `ʻ` `ʼ` (U+2018, U+2019,
U+02B9, U+02BB, U+02BC) deleted as `'` is; ß ẞ æ Æ œ Œ ø Ø ł Ł đ Đ ð Ð þ Þ ı spelled out (ss, ae, oe, o, l, d, th,
i); the ASCII that results through `make-index`'s own rule (letters and digits lowercased, `'` deleted, anything
else a separator); any other character, and invalid UTF-8, a separator. The 40-byte window counts the folded bytes.
Nothing depends on the locale.

**The ʻokina and U+02BC** (Chris, 2026-12-28): deleted, so that `Oʻahu` is `oahu`, its usual English spelling,
and `<ahou>` finds it; and `Baháʼí` is `bahai`. As separators, as Brontitall's `normalize.rs` at 7ee9405 has them,
they made `o ahu` and `baha i`. They're in 3,468 and 1,628 of enwiki-20261201's titles. Deleting a character
matters only between two letters, so it can't join words. Indexing both forms was considered and not taken.
The change also makes `ŉ` (U+0149, which decomposes to `ʼn`) `n`. Then (Chris, the same day) `‘` and `ʹ` too:
`‘` is in 1,925 titles, many as an ʻokina (`Hawai‘i`, `Tohir Yo‘ldoshev`), and `ʹ` in 211, from Russian
transliteration (`Rusʹ`, `Artemʹev`). `‘` is also an opening quote, but there it's next to a separator anyway.
U+0374 (GREEK NUMERAL SIGN) decomposes to `ʹ`, so it's deleted too. Brontitall's `normalize.rs` has to follow,
deleting all five, with the four new cases; until it does, `tools/check-fold.py` reports the six characters, and
the lines that have them, as differences.

**How:** a table, not a library. `source/make-fold-table.py` reads the UCD's `UnicodeData.txt` and writes
`source/fold-table.h`: what each character becomes, as 1,890 ranges (50 KB), with every character not listed a
separator. So `make-index` gets no new dependency, and the Unicode version is the one Brontitall's crate has:
unicode-normalization 0.1.26 is Unicode 18.0.0 (`UNICODE_VERSION` in its `tables.rs`), newer than utf8proc or
ICU from Conan Center. The table folds each character alone; NFKD's reordering of combining marks can't change
the result, since no character with a combining class folds to a letter or digit (the generator asserts it).
Invalid UTF-8 skips only the longest valid start of a sequence, as Rust's `from_utf8_lossy` does, so it never
takes a valid byte after it. `--fold` reads each line whole, where plain `make-index` cuts lines at 64 KiB
(`fgets` into a 65,536-byte buffer) and indexes each piece as a line of its own.

**Regenerating the table** when Brontitall moves to another unicode-normalization: take that version's
`UNICODE_VERSION`, then (the header records the file's sha256)

    curl -sSfLo UnicodeData.txt https://www.unicode.org/Public/<version>/ucd/UnicodeData.txt
    python3 source/make-fold-table.py UnicodeData.txt > source/fold-table.h

and rerun `tools/check-fold.py` (below) against that Brontitall.

**The shared cases:** `source/fold-cases.tsv` (a title, its plain key and its folded key, a line): Brontitall's 21
`CASES` from 7ee9405, `crates/titles/src/normalize.rs`, taken by a script from the Rust source, not retyped; then
`Oʻahu`, `Baháʼí Faith`, `Hawai‘i` and `Artemʹev (crater)` (2026-12-28), which Brontitall's `CASES` should
get too. The file doesn't name its
source, since it may go upstream. `source/test-fold.py` runs each through `make-index` with and without
`--fold`, and its key through plain `make-index`, and compares `dump-index`'s output; it adds 13 cases of its
own (invalid UTF-8, the window, the title lines), whose keys were checked with Brontitall's `key`. A table with
`ß` folded to `s` fails 5 of them.

**Checked 2026-12-28** (this branch, from a fresh setup; warning-free build, `test-expr` and `meson test` pass),
with `tools/check-fold.py`, the fork's own check: `make-index --fold` on a text against plain `make-index` on
each line's key by `brontitall-titles key --norm folded` (Brontitall `make-index` 8a437df, built from `git
archive`), the article lines kept so titles still count ten times, compared by `merge-indexes 1` and
`dump-index`:

- **Every code point** but the surrogates (1,111,936, one a line behind a marker word): the same chains.
  1,107,463 are separators, 2,584 are dropped, and the rest fold to letters or digits.
- **A slice of enwiki-20261201:** 80 of the multistream file's streams (8,000 pages; 30 streams chosen for
  their non-ASCII titles, 50 at random), as XML with the file's header stream. Its 2,096 distinct non-ASCII
  characters: 40,879 Latin letters with diacritics, 12,749 of the table's letters, 4,212 CJK, kana and Hangul,
  2,601 Cyrillic, 558 Greek, 681 Arabic, 1,764 curly quotes, 811 combining marks. No ligature such as `ﬁ`
  occurs in it; the code-point check covers those.
  - Through `remove-markup` (`~/nutrimatic/build`'s): 612,565 lines, with invalid UTF-8 put in 4,502 of them
    (lone continuation bytes, truncated, overlong, surrogate, above U+10FFFF, `fe`, `ff`): the same 5,841,060
    chains (4,084,525 distinct).
  - Through ruwex 0.1.0 (`wikiextractor --no-templates`, upstream README's extractor, so `<doc>` lines and
    their title lines): 80,313 lines, invalid UTF-8 in 702: the same 3,035,121 chains (2,778,655 distinct).
  - The only differences are on lines of 64 KiB or more (18 of `remove-markup`'s, up to 448 KB; 1 of ruwex's),
    which the check leaves out: plain `make-index` cuts them, and `--fold` doesn't. With plain `make-index`'s
    buffer raised to 1 MiB, the chains of the whole `remove-markup` text agree too (6,415,950).
- **Plain `make-index`** on that `remove-markup` text, invalid UTF-8 included: its 7 index files are
  byte-identical to `main`'s (f8a0185).
- **Speed:** the same (4.7 s with `--fold`, 4.9 s without, for 41 MB).
- **After the apostrophes' change** (2026-12-28), against the same Brontitall with `normalize.rs` changed to
  delete all five (in a scratch copy): every code point, the `remove-markup` text (5,840,910 chains) and the
  ruwex text (3,035,044) agree. `meson test` (63 checks) and `test-expr` pass, and the build is warning-free.

Not tested: macOS (`getline` is POSIX), and a build of the whole dump (Brontitall's `[ME]` step, its
`WIKI-TITLES.md`, "Build the index with the folded letters").

**Upstream:** sent 2026-12-28 as [#31](https://github.com/PuzzleTechHub/nutrimatic/pull/31), from `beyonce` (on
chrisrude and the handoff): two commits on upstream's 52a2a44, the change (19910c3: `make-index --fold`, the table
and its generator, README's note) and its tests (e183036: `test-fold.py`, `fold-cases.tsv`, `meson test`, README's
line on them), so that upstream can take the change alone or both. Chris wrote the messages from
`upstream-prs/make-index-fold.md`'s. Their tree is the one tested here, and `source/` is the same as `main`'s; each
commit builds alone with `-Werror`, and `test-fold.py` passes 63 of 63 on e183036. `beyonce` is merged into `main`.
The handoff's `master` was recreated at 52a2a44 for it, so `agent/fold-upstream` and `agent/fold-upstream-2`, which
built the same change there, are superseded. `tools/check-fold.py` and this section are fork-only.

## Upstream PRs

| PR | Branch (chrisrude) | Change | Status |
|----|--------------------|--------|--------|
| [#24](https://github.com/PuzzleTechHub/nutrimatic/pull/24) | `gcc15` (ab77dd3) | Support compilation under GCC 15 | merged 2026-12-15 |
| [#25](https://github.com/PuzzleTechHub/nutrimatic/pull/25) | `glibc-2.43` (457d6b0) | Use gettext 1.0 under glibc 2.43 | merged 2026-12-15 |
| [#28](https://github.com/PuzzleTechHub/nutrimatic/pull/28) | `openfst-184` (5e8a6a0) | Update openfst to 1.8.4 | merged 2026-12-16 |
| [#29](https://github.com/PuzzleTechHub/nutrimatic/pull/29) | `drop-gettext-override` (533d2d0) | Drop the gettext override (Conan Center fixed tre) | merged 2026-12-17 |
| [#30](https://github.com/PuzzleTechHub/nutrimatic/pull/30) | `mise-venv` (585e6f4) | Create the venv with current mise | merged 2026-12-17 |
| [#31](https://github.com/PuzzleTechHub/nutrimatic/pull/31) | `beyonce` (19910c3, e183036) | `make-index --fold`, letters folded to ASCII | open, 2026-12-28 |

#29 and #30 were opened 2026-12-16, each one commit on upstream `master` 155eed9, and both are merged into `main`
(4c44fef). 585e6f4 is handoff `agent/mise-venv`'s three commits squashed (same tree as df0082e), and 533d2d0 has
the same tree as handoff 4dcfc2c, so those two handoff branches are superseded. They're independent of each
other, but the override revert was tested only with the venv fix, since current mise can't run setup without it.
Conan Center's CI for #31749 built tre db61acd5 and passed its `test_package` on Linux GCC 13, macOS Apple clang
17 and Windows MSVC 19.4 (all `shared=True`). #29's body says so, and says the revert was tested together with #30.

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
  no `autoreconf`, no gettext). Done: Conan Center #31749 (below) widened the range, and
  `agent/drop-gettext-override` reverts the override.

### Conan Center PR: tre, `gettext/[>=0.21 <2]`

[#31749](https://github.com/conan-io/conan-center-index/pull/31749), opened 2026-12-15 by Chris from his fork
(`~/conan-center-index`), with a comment on #29681 naming tre, and linked from a comment on our upstream #25 so
the maintainer can follow it. Merged 2026-12-16 (10:23 UTC), published as tre `cci.20230717` recipe revision
`db61acd5` (09:43 UTC; `https://center2.conan.io/v2/conans/tre/cci.20230717/_/_/latest` returns it). A fresh
`conan install` now resolves `gettext/[>=0.21 <2]` to 1.0 with no override. One caveat from that day: a
`conan install` at about 20:04 UTC still got the previous revision (1b4e18fd, `<1`), though the revision
list already showed db61acd5. A rerun minutes later got db61acd5. The `latest` endpoint is cached by a CDN
(`max-age=300`), so a stale answer is possible right after a change; rerun before concluding the fix is missing.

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

### Upstream `master` after #28 (155eed9), checked 2026-12-16

On Ubuntu 26.04 (GCC 15.2, glibc 2.43, mise 2026.12), from fresh clones:

- **As it is:** `./dev_setup.py` fails. Mise creates no `venv.tmp`, so pip installs into mise's own Python 3.14,
  and the pkg-config symlink step raises `FileNotFoundError: .../venv.tmp/bin/pykg-config.py`.
- **With the mise venv fix (`mise-venv`):** setup succeeds and the build has no warnings. `test-expr` passes,
  and the index steps work, with the same `find-expr` output as `~/nutrimatic/build`.
- **With that and the override reverted (`drop-gettext-override`):** the same, and the profile has no
  `[replace_tool_requires]`. Conan takes tre db61acd5 and builds gettext 1.0 from source.

**Which mise versions create the venv**, tested 2026-12-16 with real mise release binaries (Linux x64). Each ran
`mise install` and `mise exec -- python3` in a fresh project, with the Python 3.14 install already present.
The configs are upstream's before 63645a7 (A), upstream's now (B), `mise-venv` e93d5c4 (C), and C without
`python.uv_venv_auto` (D):

| mise | A: `virtualenv=` + `python_venv_auto_create` | B: `virtualenv=` + `uv_venv_auto` | C | D |
|------|-----|-----|-----|-----|
| < 2024.5.16 | no (reads only `.mise.toml`) | no | no | no (yes as `.mise.toml`) |
| 2024.5.16 – 2024.10.1 | yes | no; parse error in 2024.5–2024.7 | like B, parse error in 2024.5–2024.7; then yes | yes |
| 2024.10.2 – 2026.2.1 | yes | TOML parse error: install and exec fail | parse error | yes |
| 2026.2.2 – 2026.12.10 | yes to 2026.2.23, then no (setting removed) | no | yes | yes |

- B never creates `venv.tmp`. It only activates one that already exists, which is why existing checkouts
  still work. `python.uv_venv_auto` needs a `uv.lock`, so it does nothing here, and the string
  `"create|source"` parses only from 2026.2.2. The `virtualenv` tool option is removed in mise 2027.7.0.
- D worked on the last release of every month from 2024.5 to 2026.12 and on every bisect point, so it covers every
  version where A or B ever worked, and more. C inherits B's parse errors (2024.5–2024.7 and 2024.10.2 – 2026.2.1),
  so `mise-venv`'s second commit, 086bb55, makes it D.
- Not tested: whether old mise versions can install Python 3.14 themselves; macOS.
- The shell hook (`mise activate`, which runs `mise hook-env` at each prompt) loads the same environment as
  `mise exec`, so it creates the venv on `cd` wherever the table says yes. Tested with 2026.12.6: A and B
  don't, C and D do.
- **With uv on `PATH`**, mise 2024.10 and later create `_.python.venv` with `uv venv`, which has no pip, so
  `dev_setup.py`'s pip install fails ("No module named pip"). A's `virtualenv` option always used Python's
  `venv`, with pip. The mise-side fixes each break older mise: `uv_create_args = ["--seed"]` doesn't parse
  before 2024.12, and `python.venv_stdlib = true` doesn't parse before 2024.8 (monthly sweep, uv 0.13.17). So
  `mise-venv`'s third commit, df0082e, runs `python3 -m ensurepip` before the pip install instead. It was tested
  in full with uv: setup, build, `test-expr` and the index steps.

`mise-venv` is 8959d9e's `mise.toml` part, plus dropping `python.uv_venv_auto` and running `ensurepip`. Its other
parts aren't offered: the closing hint to use `mise exec -- conan build .`, and the README's `split` fix for
coreutils older than 9.4. They could be a later PR.

- [x] Follow-ups that wait on others: when #29 or #30 is merged or gets review, update its row in the table
  above. Done 2026-12-18: both merged 2026-12-17, so every PR in the table is upstream.
- [x] [ME] Open the openfst 1.8.4 PR upstream. Done 2026-12-16: #28.
- [x] Rebuild `~/nutrimatic` with openfst 1.8.4. Done 2026-12-16 at 2b564f5 (`main` 4c44fef plus this file):
  `build/` removed, setup and build rerun, and meson found openfst 1.8.4. `test-expr` and the index steps pass.
  Brontitall's goldens don't change: all 450 were byte-identical with 1.8.4.
- [x] [ME] Open the two prepared PRs. Done 2026-12-16: #29 and #30.
- [ ] [ME] Open the GCC 16 PR upstream: 163d82e (Conan 2.35.0 and `default_library`) cut from upstream `master`,
  with cb92cad (README's Fedora packages) in it or separate -- pass: the PR is open and in the table above, as
  `gcc16`; unblocks: upstream building on GCC 16 (Fedora 45)
- [ ] Follow-up that waits on others (check at the start of a session here): when the GCC 16 PR or #31 gets review
  or is merged, update its row.
- [ ] [ME] Decide whether to offer more upstream: any of `UPSTREAM-BUGS.md`'s fixes, and a fix for the stale
  `build/` after a dependency change ("Build and test" above) -- pass: each is opened (and added to the table) or
  dropped here with the reason; unblocks: agent work on upstream bug fixes
