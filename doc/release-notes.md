Viacoin Core v30.2.3 Release Notes
=================================

Viacoin Core 30.2.3 fixes a bug that could stop a node from following the
chain, and makes merged mining with `getauxblock` work.
**Everyone who runs a 30.2.x node should upgrade.**

What was wrong
--------------

**A node could reject a good block.** Anyone relaying a merged-mined block
could make its proof larger without changing the block hash. A node that
received this copy first rejected the correct block too, because both have
the same hash. It then stopped following the chain until someone repaired
it by hand. This affects 30.2.0, 30.2.1 and 30.2.2. Now only the changed
copy is rejected.

**`getauxblock` could not mine a block.** The node rejected every block made
with it. This also affects 30.2.0, 30.2.1 and 30.2.2.

The network rules are unchanged. Your wallet and coins are not affected.

Upgrading from 30.2.2
---------------------

Shut down Viacoin Core and wait for it to exit. Replace the binaries with
30.2.3 and restart using the same data directory.

Upgrading does not repair a node that already rejected a good block. To
check, compare your node's block height with a block explorer. If your node
is behind and does not catch up, run this command:

    viacoin-cli getchaintips

Look for an entry with status `invalid` whose hash the block explorer does
show. Repair it with that hash:

    viacoin-cli reconsiderblock <hash>

Then restart Viacoin Core. It connects to other nodes again and catches up.

In Viacoin-Qt, open **Window → Console** and type the same commands without
`viacoin-cli`. If the block explorer does not show the hash, leave the entry
alone.

Upgrading from 30.2.0 or 30.2.1
-------------------------------

Follow the steps above. If you used the wallet, also check for coins on
Taproot addresses, as described in the
[30.2.2 release notes](https://github.com/viacoin/viacoin/releases/tag/v30.2.2).

If you upgrade from 30.2.0, also follow the header check in the
[30.2.1 release notes](https://github.com/viacoin/viacoin/releases/tag/v30.2.1).

For miners and pools
--------------------

`getauxblock` now needs an address for the mining rewards. Add it to
`viacoin.conf` and restart:

    auxminingaddr=<your Viacoin address>

Use an address that starts with `V`, `E` or `via1q`. Without this setting,
`getauxblock` returns an error. It does not need a wallet on the node.

- The `target` value uses the same byte order as Viacoin Core 0.16. In
  30.2.0 to 30.2.2 it was reversed.
- An accepted block returns `null`, also as in 0.16.
- Work for the current block stays valid when you request new work.

Test your pool software with 30.2.3 before you rely on it.

Upgrading from 0.16
-------------------

Viacoin Core 0.16 is end-of-life and receives no security fixes.
Back up your wallet and quit 0.16. Rename the old data folder before
starting 30.2.3. Sync from the network, then use **File → Migrate Wallet**
on a copy of your wallet. Follow the [migration guide](viacoin-migration.md)
to check and back up each wallet.

Until you have migrated, isolate any remaining 0.16 node from untrusted
peers. Run it with `-listen=0` and `-connect=<address>` pointing to your own
30.2.3 node, with no other peers configured.
