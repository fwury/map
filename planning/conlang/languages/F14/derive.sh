#!/bin/sh
# Derive 14.1.3 forms: Proto-14 -> Proto-14.1 (sound-changes/F14/14.1.rules) -> 14.1.3 (14.1.3.rules).
# Run from the repository root: sh planning/conlang/languages/F14/derive.sh
P=planning/conlang
D=$P/languages/F14
T=$(mktemp -d)
cat $P/sound-changes/F14/proto.tsv $D/14.1.3.extra.tsv | grep -v '^#' > $T/in.tsv
python3 $P/sca.py $P/sound-changes/F14/14.1.rules $T/in.tsv > $T/a.tsv
cut -f2,3 $T/a.tsv > $T/b.tsv
python3 $P/sca.py $D/14.1.3.rules $T/b.tsv > $T/c.tsv
{ printf '# proto-14\tproto-14.1\t14.1.3\tmeaning [source]\n'; paste $T/a.tsv $T/c.tsv | cut -f1,2,5,6; } > $D/14.1.3.tsv
rm -r $T
