#!/bin/sh
# Rebuild the Family 13 branch rules and outputs. Run from the repository root.
D=planning/conlang/sound-changes/F13
cat $D/_cats.txt $D/_prelude.txt $D/_northern.txt $D/_13.1.txt > $D/13.1.rules
cat $D/_cats.txt $D/_prelude.txt $D/_northern.txt $D/_13.4.txt > $D/13.4.rules
cat $D/_cats.txt $D/_prelude.txt $D/_western.txt $D/_13.3.txt > $D/13.3.rules
cat $D/_cats.txt $D/_prelude.txt $D/_southern.txt $D/_13.2.txt > $D/13.2.rules
for b in 1 2 3 4; do
  python3 planning/conlang/sca.py $D/13.$b.rules $D/proto.tsv > $D/13.$b.tsv
  python3 planning/conlang/sca.py $D/13.$b.rules $D/proto-extra.tsv > $D/13.$b.extra.tsv
done
python3 planning/conlang/sca.py $D/13.2.rules $D/proto-13.2-inflected.tsv > $D/13.2.inflected.tsv
