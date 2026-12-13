# Separate upstream history, replayable patches and released code

Keep unmodified Bitcoin Core history on `NN.x-btc` and record the exact base commit for each linear `NN.x-via-patches` series. A branch tip can advance beyond the base. Maintain the integrated release on `NN.x-via` so rebuilding the series leaves published history intact.

Move `master` to a new major’s released commit only after qualification and publication. It then follows reviewed maintenance on that line. Use the release tag to reproduce a particular release. Keep 0.16 on `master-legacy` and retain retired branch tips as `archive/*` tags.
