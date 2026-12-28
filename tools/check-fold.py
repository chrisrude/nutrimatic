# Checks make-index --fold against Brontitall's key function (the fork's own
# check, not upstream's): `brontitall-titles key --norm folded`, built from
# Brontitall's crates/titles.
#
#   python3 -I tools/check-fold.py --key KEY --build build [--inject-invalid] TEXT...
#
# 1. Every code point but the surrogates, one a line behind a marker word:
#    make-index --fold on the lines, and plain make-index on their keys, must
#    write the same chains.
# 2. Each TEXT, remove-markup's or wikiextractor's output: the same, with each
#    line's key but for the lines that mark an article (BEGIN ARTICLE:'s title
#    is keyed after its marker, so it still counts ten times). Lines of 64 KiB
#    or more are left out, since plain make-index cuts them and --fold reads
#    them whole. --inject-invalid first puts invalid UTF-8 into 1% of the
#    lines, the same ones each run.
#
# Prints what it covered and each difference, and exits 1 on a difference.

import argparse
import os
import random
import subprocess
import sys
import tempfile

LONG = 65535  # make-index's fgets buffer, less its terminating NUL
INVALID = [b"\x80", b"\xbf", b"\xc3", b"\xe2\x80", b"\xf0\x9f\x98", b"\xc0\xaf",
           b"\xc1\x81", b"\xe0\x80\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80",
           b"\xf5", b"\xfe", b"\xff"]


def is_marker(line):
    return line.startswith((b"END ARTICLE:", b"<doc ", b"</doc>"))


def keys(key, lines):
    out = subprocess.run([key, "key", "--norm", "folded"],
                         input=b"".join(l + b"\n" for l in lines),
                         capture_output=True, check=True).stdout.split(b"\n")
    assert out[-1] == b"" and len(out) == len(lines) + 1
    return out[:-1]


def keyed(key, lines):
    """The lines as plain make-index should see them for --fold's chains."""
    todo = [l[14:] if l.startswith(b"BEGIN ARTICLE:") else l
            for l in lines if not is_marker(l)]
    done = iter(keys(key, todo))
    return [l if is_marker(l)
            else b"BEGIN ARTICLE: " + next(done) if l.startswith(b"BEGIN ARTICLE:")
            else next(done) for l in lines]


def dump(build, tmp, name, args, lines):
    """The chains make-index writes for lines, merged, by dump-index."""
    prefix = os.path.join(tmp, name)
    subprocess.run([os.path.join(build, "make-index")] + args + [prefix],
                   input=b"".join(l + b"\n" for l in lines),
                   check=True, stderr=subprocess.DEVNULL)
    parts = sorted(os.path.join(tmp, f) for f in os.listdir(tmp)
                   if f.startswith(name + ".") and f.endswith(".index"))
    if not parts:
        return []
    subprocess.run([os.path.join(build, "merge-indexes"), "1"] + parts +
                   [prefix + ".merged"], check=True, stderr=subprocess.DEVNULL)
    out = subprocess.run([os.path.join(build, "dump-index"), prefix + ".merged"],
                         capture_output=True, check=True).stdout
    return out.decode().splitlines()


def compare(build, what, raw, key_lines):
    with tempfile.TemporaryDirectory() as tmp:
        got = dump(build, tmp, "fold", ["--fold"], raw)
        want = dump(build, tmp, "plain", [], key_lines)
    chains = sum(int(l.split("[")[0]) for l in got)
    if got == want:
        print(f"{what}: same chains, {chains:,} ({len(got):,} distinct)")
        return True
    g, w = set(got), set(want)
    print(f"{what}: DIFFERENT, {len(g - w)} only with --fold, {len(w - g)} only by the keys")
    for l in sorted(g - w)[:20]:
        print(f"  --fold: {l}")
    for l in sorted(w - g)[:20]:
        print(f"  keys:   {l}")
    return False


def inject(lines):
    rng = random.Random(1228)
    count = 0
    out = []
    for l in lines:
        if l and not is_marker(l) and rng.random() < 0.01:
            start = 14 if l.startswith(b"BEGIN ARTICLE:") else 0
            p = rng.randint(start, len(l))
            l = l[:p] + rng.choice(INVALID) + l[p:]
            count += 1
        out.append(l)
    return out, count


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True, help="brontitall-titles")
    ap.add_argument("--build", required=True, help="nutrimatic's build/")
    ap.add_argument("--inject-invalid", action="store_true")
    ap.add_argument("text", nargs="*")
    a = ap.parse_args()

    ok = True
    cps = [b"qzx%x a" % cp + chr(cp).encode() + b"b" for cp in range(0x80, 0x110000)
           if not 0xD800 <= cp < 0xE000]
    ok &= compare(a.build, f"{len(cps):,} code points", cps, keys(a.key, cps))

    for path in a.text:
        with open(path, "rb") as f:
            lines = f.read().split(b"\n")
        if lines[-1] == b"":
            lines.pop()
        note = ""
        if a.inject_invalid:
            lines, n = inject(lines)
            note = f", invalid UTF-8 put in {n:,}"
        key_lines = keyed(a.key, lines)
        short = [i for i in range(len(lines))
                 if len(lines[i]) < LONG and len(key_lines[i]) < LONG]
        nonascii = sum(1 for i in short if any(b > 127 for b in lines[i]))
        print(f"{path}: {len(short):,} lines ({nonascii:,} not ASCII{note}), "
              f"{len(lines) - len(short)} of 64 KiB or more left out")
        ok &= compare(a.build, f"  {os.path.basename(path)}",
                      [lines[i] for i in short], [key_lines[i] for i in short])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
