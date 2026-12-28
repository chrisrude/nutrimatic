# Upstream PR: `make-index --fold`

The pull request for upstream (PuzzleTechHub/nutrimatic), from the fork's `master`. It has four commits on
upstream's 52a2a44: the change (03a779e) and its tests (e14e9de), then a follow-up to each for `‘` and `ʹ`
(4190155, b2d4158). For the PR, squash them into two, the change and its tests, so upstream can take the change
alone or both (the tests need the change). Save the two commit messages below as `change.txt` and `tests.txt`
(without the indent), then:

    git checkout -b make-index-fold b2d4158
    git rebase -i 52a2a44

with this to-do list:

    pick 03a779e make-index: --fold, letters folded to ASCII
    fixup 4190155 make-index --fold: ‘ and ʹ deleted as ' is too
    exec git commit --amend -q -F change.txt
    pick e14e9de make-index --fold: tests
    fixup b2d4158 make-index --fold: tests for ‘ and ʹ
    exec git commit --amend -q -F tests.txt

That was checked (by `git merge-tree`): each step applies, the change has no test in it, and the result's tree
is `master`'s b2d4158. Then push `make-index-fold` to GitHub and open the PR with the title and body below. The
messages leave out the handoff's `Base: master` trailer and the `Co-Authored-By` lines. The fork's notes on it
are in `CLAUDE.md`, "`make-index --fold`".

## Title

make-index: --fold, letters folded to ASCII

## Body

`make-index` keeps only ASCII letters and digits, so every byte of a character outside ASCII is a separator:
`Beyoncé` is indexed as `beyonc`, `Straße` as `stra e` and `Łódź` as `d`. This adds an option, `make-index
--fold`, that reads the text as UTF-8 and folds its letters to ASCII, so those are `beyonce`, `strasse` and
`lodz`. It's the "easy add" for diacritics mentioned in #9, built in rather than an `iconv //TRANSLIT` step,
which depends on the locale and transliterates other scripts too.

**Without `--fold`, nothing changes:** on 41 MB of Wikipedia text, plain `make-index` writes byte-identical
index files before and after.

**The folding:**
- NFKD, with combining marks (General_Category M) dropped: `é` is `e`, `ﬁ` is `fi`, `Ａ` is `a`.
- `‘`, `’`, `ʹ`, `ʻ` and `ʼ` (U+2018, U+2019, U+02B9, U+02BB, U+02BC) deleted as `'` is: `Hopcroft’s` is
  `hopcrofts`, `Oʻahu` is `oahu`, `Hawai‘i` is `hawaii`. Deleting one joins letters only where it's between two
  of them, so quoted words stay apart.
- A table for the Latin letters that don't decompose: ß ẞ → ss, æ Æ → ae, œ Œ → oe, ø Ø → o, ł Ł → l,
  đ Đ ð Ð → d, þ Þ → th, ı → i.
- The ASCII that results goes through `make-index`'s existing rule. Any other character is a separator, as
  before: other scripts (`Москва`, `東京`) aren't transliterated, so they don't add words to the counts that
  nobody wrote in Latin letters.
- Invalid UTF-8 is a separator, and never swallows a valid byte after it.
- The 40-byte window counts the folded bytes (`ß` takes two), and nothing depends on the locale.
- `--fold` reads each line whole, where plain `make-index` cuts lines at 64 KiB.

**No new dependency:** the folding is a generated table, `source/fold-table.h` (1,890 ranges, about 50 KB),
from Unicode 18.0.0's `UnicodeData.txt`, by `source/make-fold-table.py`. To move to a later Unicode:

    curl -sSfLo UnicodeData.txt https://www.unicode.org/Public/<version>/ucd/UnicodeData.txt
    python3 source/make-fold-table.py UnicodeData.txt > source/fold-table.h

**Two commits,** so you can take the change without the tests if you'd rather not have them. The second adds
`source/fold-cases.tsv` (25 titles with their keys, with and without `--fold`) and `source/test-fold.py`,
which checks them and some cases of its own (invalid UTF-8, the window, title lines), and runs as `meson test`.
It's the repo's first `meson test`, and it needs Python, which Meson already does.

**Tested** on Ubuntu 26.04 (GCC 15.2): a warning-free build, `test-expr`, and `meson test`. `make-index
--fold` was checked against an independent implementation of the same folding (Rust, unicode-normalization
0.1.26, also Unicode 18.0.0), on every code point and on a sample of English Wikipedia (8,000 pages, with
invalid UTF-8 added). Each text through `--fold`, and its folded form through plain `make-index`, gave the same
chains, through both `remove-markup` and ruwex. The only differences came from lines of 64 KiB or more, which
plain `make-index` cuts. `--fold` is as fast as plain `make-index`. Not tested: macOS (`getline` is POSIX,
like `remove-markup`'s `unistd.h`).

## Commit message: the change (`change.txt`)

    make-index: --fold, letters folded to ASCII

    make-index keeps only the ASCII letters and digits, so every byte of a
    character outside ASCII is a separator, and "Beyoncé" is indexed as
    "beyonc". That loses words from the text and from article titles, and
    makes an index of a Wikipedia in another Latin-script language much less
    useful (#9).

    With --fold, make-index reads the text as UTF-8 and folds its letters to
    ASCII:

    - NFKD, with combining marks (General_Category M) dropped, so "é" is
      "e" and "ﬁ" is "fi";
    - ‘ ’ ʹ ʻ ʼ (U+2018, U+2019, U+02B9, U+02BB, U+02BC) deleted as ' is,
      so "Oʻahu" is "oahu" and "Hawai‘i" is "hawaii" (deleting one joins
      letters only where it's between two of them);
    - a table for the Latin letters that don't decompose: ß ẞ ss, æ Æ ae,
      œ Œ oe, ø Ø o, ł Ł l, đ Đ ð Ð d, þ Þ th, ı i.

    The ASCII that results goes through make-index's own rule (letters and
    digits kept and lowercased, ' deleted, anything else a separator). Any
    other character is a separator, as before: other scripts aren't
    transliterated. Invalid UTF-8 is a separator too, and skips only the
    longest valid start of a sequence, as U+FFFD replacement does, so it
    never takes a valid byte after it. The 40-byte window counts the folded
    bytes, so "ß" takes two. Nothing depends on the locale. --fold reads
    each line whole, where plain make-index cuts lines at 64 KiB.

    Without --fold, make-index is unchanged.

    The folding is a table, source/fold-table.h, generated from Unicode
    18.0.0's UnicodeData.txt by source/make-fold-table.py: what each
    character becomes, as 1,890 ranges, with every character not listed a
    separator. So make-index needs no Unicode library and no new dependency.

    Tested on Ubuntu 26.04 with GCC 15.2: a warning-free build, and
    test-expr passes. On a sample of English Wikipedia (8,000 pages, 41 MB
    of text, with invalid UTF-8 added to 1% of its lines), plain make-index
    writes index files byte-identical to those of the previous make-index.
    make-index --fold writes the same chains as plain make-index run on the
    same text folded line by line by an independent implementation (Rust,
    unicode-normalization 0.1.26, Unicode 18.0.0), and the same for every
    code point, apart from lines of 64 KiB or more, which plain make-index
    cuts. It's as fast as plain make-index.

## Commit message: the tests (`tests.txt`)

    make-index --fold: tests

    source/fold-cases.tsv has 25 test cases, one a line: a title, its key by
    plain make-index, and its key by make-index --fold (AC/DC, Beyoncé,
    Straße, Ærøskøbing, Łódź, Þingvellir, ﬁnance, Tokyo (東京), Oʻahu, Hawai‘i
    and others). source/test-fold.py runs each title through make-index,
    with and without --fold, and its key through plain make-index, and
    checks that the two indexes have the same chains (by dump-index). It
    adds cases of its own for invalid UTF-8 (truncated, overlong,
    surrogates, stray bytes), the 40-byte window with a folded "ß" across
    it, and title lines, which count ten times.

    meson test runs it (test 'fold'); so does

        python3 source/test-fold.py build/make-index build/dump-index source/fold-cases.tsv

    Tested on Ubuntu 26.04 with GCC 15.2: meson test passes, 63 of 63
    checks. With "ß" folded to "s" in the table, 5 of them fail.
