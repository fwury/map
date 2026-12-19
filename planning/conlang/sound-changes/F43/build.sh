#!/bin/sh
# Rebuild the Family 43 branch rules and outputs. Run from the repository root.
D=planning/conlang/sound-changes/F43
cat $D/_cats.txt $D/_canyon.txt $D/_43.1.txt > $D/43.1.rules
cat $D/_cats.txt $D/_southern.txt $D/_43.2.txt > $D/43.2.rules
for b in 1 2; do
  python3 planning/conlang/sca.py $D/43.$b.rules $D/proto.tsv > $D/43.$b.tsv
done
