Viacoin Core v30.2.1 Release Notes
=================================

Viacoin Core 30.2.1 fixes a peer-triggered resource-exhaustion issue in
header processing and hardens block header parsing against malformed
merged-mining data. **All 30.2.0 users should upgrade.**

Upgrading from 30.2.0
---------------------

Shut down Viacoin Core and wait for it to exit. Replace the 30.2.0
binaries with 30.2.1 and restart using the same data directory.

A 30.2.0 node that accepted connections from other peers may have stored
invalid block headers. Upgrading prevents new ones but does not remove
headers that are already stored. To check, run the following with the data
directory your 30.2.0 node used:

    viacoin-cli -datadir=<30.x data directory> getchaintips

If any entry has status `headers-only` and its hash is not found on a block
explorer, or if you are unsure, restart 30.2.1 once with `-reindex` and the
same `-datadir`. This rebuilds the block index from your block files and
drops the stored headers. A reindex takes several hours. On a pruned node it
downloads the pruned blocks again. Syncing into a new, empty data directory
has the same effect.

Upgrading from 0.16
-------------------

Viacoin Core 0.16 is end-of-life and receives no security fixes.
Upgrade your node to 30.2.1. Follow the [migration guide](/doc/viacoin-migration.md)
to move blockchain data to a separate directory.

Wallet migration from 0.16 is now documented and tested. Back up the 0.16
wallet with `backupwallet`, then convert a copy with `migratewallet` in
30.2.1, as described in the [migration guide](/doc/viacoin-migration.md).
The previous guide recommended wallet import commands that are unavailable
in 30.x.

Until you have migrated, isolate any remaining 0.16 node from untrusted
peers. Run it with `-listen=0` and `-connect=<address>` pointing to your own
30.2.1 node, with no other peers configured.
