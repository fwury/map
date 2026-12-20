#!/bin/sh
# Derive 30.1.1 forms: Proto-30 -> Proto-30.1 (sound-changes/F30/30.1.rules) -> 30.1.1 (30.1.1.rules).
# Run from the repository root: sh planning/conlang/languages/F30/derive.sh
P=planning/conlang
D=$P/languages/F30
T=$(mktemp -d)
cat $P/sound-changes/F30/proto.tsv $P/sound-changes/F30/forms.tsv $D/30.1.1.extra.tsv | grep -v '^#' > $T/in.tsv
python3 $P/sca.py $P/sound-changes/F30/30.1.rules $T/in.tsv > $T/a.tsv
cut -f2,3 $T/a.tsv > $T/b.tsv
python3 $P/sca.py $D/30.1.1.rules $T/b.tsv > $T/c.tsv
{ printf '# proto-30\tproto-30.1\t30.1.1\tmeaning [source]\n'; paste $T/a.tsv $T/c.tsv | cut -f1,2,5,6; } > $D/30.1.1.tsv
rm -r $T
