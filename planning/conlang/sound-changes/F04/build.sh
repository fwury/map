#!/bin/sh
# Rebuild Family 4's branch rules from the shared fragments, then the branch word lists.
# Run from the repository root: sh planning/conlang/sound-changes/F04/build.sh
D=planning/conlang/sound-changes/F04
for b in 4.1 4.8; do cat $D/_cats.txt $D/_prelude.txt $D/_western.txt $D/_$b.txt > $D/$b.rules; done
for b in 4.3 4.4 4.6; do cat $D/_cats.txt $D/_prelude.txt $D/_northern.txt $D/_$b.txt > $D/$b.rules; done
for b in 4.2 4.5 4.7; do cat $D/_cats.txt $D/_prelude.txt $D/_central.txt $D/_$b.txt > $D/$b.rules; done
for b in 4.1 4.2 4.3 4.4 4.5 4.6 4.7 4.8; do
  python3 planning/conlang/sca.py $D/$b.rules $D/proto.tsv > $D/$b.tsv
  python3 planning/conlang/sca.py $D/$b.rules $D/proto-extra.tsv > $D/$b.extra.tsv
done
true
