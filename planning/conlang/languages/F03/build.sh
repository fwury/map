#!/usr/bin/env bash
# Regenerate the derived word lists from lexicon.tsv and forms.tsv. Run from the repository root:
#   bash planning/conlang/languages/F03/build.sh
set -e
SCA=planning/conlang/sca.py
B=planning/conlang/sound-changes/F03/3.1.rules
D=planning/conlang/languages/F03
python3 $SCA $B $D/lexicon.tsv > $D/3.1.tsv
python3 $SCA $B $D/forms.tsv   > $D/3.1.forms.tsv
for L in 3.1.1 3.1.2 3.1.3; do
  cat $B $D/$L.rules > $D/.combined.rules
  python3 $SCA $D/.combined.rules $D/lexicon.tsv > $D/$L.tsv
  python3 $SCA $D/.combined.rules $D/forms.tsv   > $D/$L.forms.tsv
done
rm -f $D/.combined.rules
