#!/bin/sh
# Rebuild the Family 29 branch rules and outputs. Run from the repository root.
D=planning/conlang/sound-changes/F29
for b in 1 2; do
  cat $D/_cats.txt $D/_prelude.txt $D/_29.$b.txt > $D/29.$b.rules
  python3 planning/conlang/sca.py $D/29.$b.rules $D/proto.tsv > $D/29.$b.tsv
  python3 planning/conlang/sca.py $D/29.$b.rules $D/proto-extra.tsv > $D/29.$b.extra.tsv
done
