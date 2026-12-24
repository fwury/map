#!/usr/bin/env python3
"""A small sound-change applier for the world's conlangs.

Applies an ordered list of sound changes to a proto-language word list, so that
branch forms are derived regularly instead of being invented one by one.

Usage:
    python3 planning/conlang/sca.py RULES LEXICON [--trace] [--md]

LEXICON is a TSV file: proto-form <TAB> gloss (lines starting with # are skipped).
RULES is a text file, applied top to bottom:

    # comment (a line starting with "# "; " # " starts a trailing comment)
    V = a e i o u ā ē ī ō ū        category: NAME = items separated by spaces
    C = p t k pʰ tʰ kʰ ...

    pʰ -> f                         plain change, everywhere
    k -> č / _{Vf}                  change in an environment (L_R); # is a word edge;
                                    spaces around / are required
    {Vs} -> {Vl} / _ʔ{C}            paired categories map item by item (same length)
    ʔ -> 0 / _{C}                   0 (or ∅) deletes
    ({V})ŋ({V}) => \\1n\\2          raw regex rule (Python re.sub syntax), with {CAT} macros

Words are matched as "#word#", so # marks the edges. Every rule applies
simultaneously across the word, left to right, in one pass.
"""
import re
import sys
import unicodedata


def nfc(s):
    return unicodedata.normalize("NFC", s)


def load_rules(path):
    cats, rules = {}, []
    for n, raw in enumerate(open(path, encoding="utf-8"), 1):
        line = nfc(raw.rstrip("\n"))
        if not line.strip() or line.lstrip().startswith("# ") or line.strip() == "#":
            continue
        if " # " in line:  # trailing comment (a lone # elsewhere is a word edge)
            line = line.split(" # ", 1)[0]
        line = line.strip()
        m = re.match(r"^([A-Za-z][A-Za-z0-9_]*)\s*=\s*(.+)$", line)
        if m and "->" not in line and "=>" not in line:
            cats[m.group(1)] = m.group(2).split()
            continue
        if "=>" in line:
            a, b = [x.strip() for x in line.split("=>", 1)]
            rules.append(("raw", a, b, None, n, line))
        elif "->" in line:
            a, rest = [x.strip() for x in line.split("->", 1)]
            env = None
            if " / " in rest:
                b, env = [x.strip() for x in rest.split(" / ", 1)]
            else:
                b = rest
            rules.append(("chg", a, b, env, n, line))
        else:
            sys.exit(f"{path}:{n}: cannot parse: {line}")
    return cats, rules


def expand(s, cats):
    """Literal text with {CAT} macros -> regex."""
    out, i = "", 0
    for m in re.finditer(r"\{([A-Za-z][A-Za-z0-9_]*)\}", s):
        out += re.escape(s[i:m.start()])
        items = sorted(cats[m.group(1)], key=len, reverse=True)
        out += "(?:" + "|".join(re.escape(x) for x in items) + ")"
        i = m.end()
    return out + re.escape(s[i:])


def expand_raw(s, cats):
    def rep(m):
        items = sorted(cats[m.group(1)], key=len, reverse=True)
        return "(?:" + "|".join(re.escape(i) for i in items) + ")"
    return re.sub(r"\{([A-Za-z][A-Za-z0-9_]*)\}", rep, s)


def apply_rule(word, rule, cats):
    kind, a, b, env, n, src = rule
    if kind == "raw":
        return re.sub(expand_raw(a, cats), b, word)
    b = "" if b in ("0", "∅") else b
    left, right = "", ""
    if env:
        if "_" not in env:
            sys.exit(f"rule {n}: environment needs _: {src}")
        left, right = env.split("_", 1)
    paired = re.fullmatch(r"\{(\w+)\}", a) and re.fullmatch(r"\{(\w+)\}", b or "x")
    target_pat = expand(a, cats)
    pat = "(" + (expand(left, cats) if left else "") + ")(" + target_pat + ")" + ("(?=" + expand(right, cats) + ")" if right else "")
    if paired:
        src_items = cats[re.fullmatch(r"\{(\w+)\}", a).group(1)]
        dst_items = cats[re.fullmatch(r"\{(\w+)\}", b).group(1)]
        if len(src_items) != len(dst_items):
            sys.exit(f"rule {n}: paired categories differ in length: {src}")
        table = dict(zip(src_items, dst_items))
        return re.sub(pat, lambda m: m.group(1) + table[m.group(2)], word)
    return re.sub(pat, lambda m: m.group(1) + b, word)


def run(word, cats, rules, trace=False):
    w = "#" + nfc(word) + "#"
    steps = []
    for r in rules:
        new = apply_rule(w, r, cats)
        if new != w:
            steps.append((r[4], r[5], new.strip("#")))
        w = new
    return nfc(w.strip("#")), steps  # composed letters, as in the articles


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    trace, md = "--trace" in sys.argv, "--md" in sys.argv
    if len(args) != 2:
        sys.exit(__doc__)
    cats, rules = load_rules(args[0])
    if md:
        print("| Proto-form | Result | Meaning |\n|---|---|---|")
    for raw in open(args[1], encoding="utf-8"):
        raw = raw.rstrip("\n")
        if not raw.strip() or raw.startswith("#"):
            continue
        parts = raw.split("\t")
        form, gloss = parts[0].strip(), (parts[1].strip() if len(parts) > 1 else "")
        out, steps = run(form, cats, rules, trace)
        if md:
            print(f"| \\*{form} | {out} | {gloss} |")
        else:
            print(f"{form}\t{out}\t{gloss}")
        if trace:
            for n, src, w in steps:
                print(f"    {n:>3} {src:<40} {w}")


if __name__ == "__main__":
    main()
