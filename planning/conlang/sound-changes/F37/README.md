# Family 37 sound changes

- `proto.tsv`: Proto-37 vocabulary (from `langfam-036s-0454w.md`), plus pronouns, case and verb
  prefixes and numerals, added for the branch work.
- `37.1.rules`, `37.1.tsv`: Proto-37 to Proto-37.1 (southern rainforest farmers). Step 1
  (loss of the pharyngeals) is the shared change of the Southern group.
- `37.2.rules`, `37.2.tsv`: Proto-37 to Proto-37.2 (the high meadows, the most conservative).
  Step 1 (prenasalised voiced stops) is the shared change of the Highland group.

The eight small branches (37.3–37.10) have no rules files.

Regenerate with:

    for b in 37.1 37.2; do
      python3 planning/conlang/sca.py planning/conlang/sound-changes/F37/$b.rules \
        planning/conlang/sound-changes/F37/proto.tsv > planning/conlang/sound-changes/F37/$b.tsv
    done
