#!/bin/sh
# Rebuild the Family 33 branch rules and outputs. Run from the repository root.
D=planning/conlang/sound-changes/F33
cat $D/_cats.txt $D/_prelude.txt $D/_eastern.txt $D/_33.1.txt > $D/33.1.rules
cat $D/_cats.txt $D/_prelude.txt $D/_upland.txt $D/_33.2.txt > $D/33.2.rules
for b in 1 2; do
  python3 planning/conlang/sca.py $D/33.$b.rules $D/proto.tsv > $D/33.$b.tsv
  python3 planning/conlang/sca.py $D/33.$b.rules $D/proto-extra.tsv > $D/33.$b.extra.tsv
done
