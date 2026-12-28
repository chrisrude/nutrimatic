# Tests make-index --fold, and make-index without it, on fold-cases.tsv and on
# cases of make-index's own (below). Each case's text goes through make-index,
# and its key through plain make-index; the two indexes must have the same
# chains (by dump-index). Run by meson test, or as
#
#   python3 test-fold.py build/make-index build/dump-index source/fold-cases.tsv

import os
import subprocess
import sys
import tempfile

# Cases of make-index's own, as (text, key by --fold): what a title in
# fold-cases.tsv can't have. Invalid UTF-8 is read as U+FFFD would be, a
# separator.
EXTRA = [
    # Invalid UTF-8 is a separator, and takes no valid byte after it.
    (b"caf\xc3 au lait \xff\xfe ok", b"caf au lait ok"),
    (b"x\xc1\x81y", b"x y"),  # overlong "A"
    (b"a\xed\xa0\x80b", b"a b"),  # surrogate
    (b"a\xe2\x80b\xf0\x9f", b"a b"),  # truncated
    (b"a\xf4\x90\x80\x80b", b"a b"),  # above U+10FFFF
    (b"a\x00b", b"a b"),
    # Decomposed accents, compatibility forms, quotation marks.
    (b"Beyonce\xcc\x81", b"beyonce"),
    ("ＡＢＣ ¼ ⑴x ㎒".encode(), b"abc 1 4 1 x mhz"),
    ("it’s it‘s it's Hawaiʻi ʼn Rusʹ ‘quoted’".encode(),
     b"its its its hawaii n rus quoted"),
    # The 40-byte window counts folded bytes.
    (b"a" * 39 + "ß".encode() + b"b", b"a" * 39 + b"ssb"),
    (b"word " * 7 + "Straße straße é".encode(), b"word " * 7 + b"strasse strasse e"),
    # A title's line counts ten times; the lines that end an article don't.
    ("BEGIN ARTICLE: Beyoncé\nStraße\nEND ARTICLE: Œ\n".encode(),
     b"BEGIN ARTICLE: beyonce\nstrasse\nEND ARTICLE: \xc5\x92\n"),
    ("<doc id=1>\nBeyoncé\nStraße\n</doc>\n".encode(),
     b"<doc id=1>\nbeyonce\nstrasse\n</doc>\n"),
]


def chains(make_index, dump_index, tmp, name, args, text):
    """dump-index's output for make-index run on text."""
    prefix = os.path.join(tmp, name)
    subprocess.run([make_index] + args + [prefix], input=text, check=True,
                   stderr=subprocess.DEVNULL)
    out = b""
    for f in sorted(os.listdir(tmp)):
        if f.startswith(name + "."):
            out += subprocess.run([dump_index, os.path.join(tmp, f)],
                                  check=True, capture_output=True).stdout
    return out


def main():
    make_index, dump_index, cases_path = sys.argv[1:4]
    checks = []  # (what, make-index's args, text, key)
    with open(cases_path, "rb") as f:
        for n, line in enumerate(f, 1):
            if line.startswith(b"#"):
                continue
            title, upstream, folded = line.rstrip(b"\n").split(b"\t")
            what = f"{cases_path}:{n}"
            checks.append((what, [], title, upstream))
            checks.append((what + " --fold", ["--fold"], title, folded))
    for n, (text, folded) in enumerate(EXTRA):
        checks.append((f"extra {n} --fold {text!r}", ["--fold"], text, folded))

    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, (what, args, text, key) in enumerate(checks):
            got = chains(make_index, dump_index, tmp, f"g{i}", args, text + b"\n")
            want = chains(make_index, dump_index, tmp, f"w{i}", [], key + b"\n")
            if got != want:
                failed += 1
                print(f"FAIL {what}\n  got:\n{got.decode()}  want:\n{want.decode()}")
    print(f"{len(checks) - failed} of {len(checks)} passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
