# Upgrading from Viacoin Core 0.16 to Viacoin Core 30.x

This guide covers moving your wallet and blockchain data from Viacoin Core
0.16 to Viacoin Core 30.x. Viacoin Core 0.16 is end-of-life.

## Before You Start

Stop the 0.16 node and wait for it to exit before copying any files.
Back up the entire 0.16 data directory, including `wallet.dat`, and verify
that you have a secure backup before proceeding. Keep the original data
directory and the 0.16 software intact.

---

## Data Directory Locations

The default 0.16 data directory depends on your operating system:

| OS | Path |
|----|------|
| Linux | `~/.viacoin/` |
| macOS | `~/Library/Application Support/Viacoin/` |
| Windows | `%APPDATA%\Viacoin\` |

30.x can select the existing 0.16 directory by default. Give 30.x a separate
directory and specify it with `-datadir` every time you start the node or
use `viacoin-cli`. Run only one version at a time if both use the same ports.

---

## Wallet Migration

Syncing the blockchain in 30.x does not transfer your wallet or keys.
Migrate the wallet with `migratewallet` as described below.
`loadwallet` and `restorewallet` cannot open a 0.16 wallet.
Before migrating a wallet that holds significant funds, practice on a copy
and send a small amount to and from the migrated wallet.

### Migrate a 0.16 wallet with `migratewallet`

Use a separate 30.x data directory on the same network. Keep the original 0.16 wallet, a verified backup and the old software until you have checked the result. The Bash examples assume mainnet paths, a local node, the default RPC port for each version and one node running at a time. The procedure was tested on regtest with Viacoin Core 0.16.3 and 30.2.0. Use a fully synchronized node with the block history needed for any rescan. Select the same network and any custom RPC port on both the daemon and its client.

**1. Back up the old wallet.** Set `CLI16` and `CLI30` to the absolute paths of the respective `viacoin-cli` executables. Set `D16` and `D30` to the two data directories. Set `SAFE` to an existing private backup directory outside both. Use absolute paths and new backup filenames. Stop on any error. The example uses the old wallet name `wallet.dat`. Substitute the actual filename if different.

```bash
umask 077
via016_wallet() {
    "$CLI16" -datadir="$D16" -rpcwallet=wallet.dat "$@"
}
via016_wallet getbestblockhash
via016_wallet getbalance
via016_wallet getbalance '*' 1 true
via016_wallet listtransactions '*' 100 0 true
via016_wallet listreceivedbyaddress 0 true true
via016_wallet backupwallet "$SAFE/legacy016.dat"
```

Record the tip, balances, known addresses, labels and transaction IDs privately. The second balance includes watched outputs with at least one confirmation. Paginate longer histories by increasing the skip argument. Check the backup succeeded, then run `"$CLI16" -datadir="$D16" stop` and wait for the process to exit. If 0.16 is already fully stopped, an intact copy of its actual `wallet.dat` also worked. Never make a filesystem copy of an open wallet. No text export or unlock is needed for `backupwallet`.

**2. Stage a copy.** Set `WD` to the absolute wallet directory used by your synchronized 30.x node. For a fresh mainnet setup, set `WD="$D30/wallets"` and create that directory before starting 30.x with `-datadir="$D30" -walletdir="$WD"`. On a running installation use its already configured wallet directory. Choose an unused name, including any associated `_watchonly` and `_solvables` names. Do not first create a wallet with that name.

```bash
via30_cli() {
    "$CLI30" -datadir="$D30" -rpcclienttimeout=0 "$@"
}
via30_cli getbestblockhash
via30_cli listwalletdir
(
    set -eu
    umask 077
    mkdir "$WD/via016"
    cp "$SAFE/legacy016.dat" "$WD/via016/wallet.dat"
    cmp "$SAFE/legacy016.dat" "$WD/via016/wallet.dat"
)
via30_cli listwalletdir
```

Confirm that `via016` is listed as a legacy wallet requiring migration. If the file is unflushed, return to 0.16 and make a fresh `backupwallet` backup. Wait for 30.x to include the old chain tip before comparing balances. Account for any transactions confirmed since the backup. Leave the staged wallet unloaded.

**3. Run one of the following commands.** For an unencrypted wallet, run

```bash
via30_cli migratewallet via016
```

For an encrypted wallet use this Bash prompt to pass the original single-line passphrase privately. The CLI option `-stdinwalletpassphrase` cannot be used with `migratewallet`.

```bash
(
    set +x
    set -o pipefail
    IFS= read -r -s -p '0.16 wallet passphrase> ' wallet_pass || exit 1
    printf '\n' >&2
    printf '%s\n' "$wallet_pass" | via30_cli -stdin migratewallet via016
)
```

The RPC replaces the working copy with a SQLite descriptor wallet and loads the result. Save the returned `backup_path` and every wallet name. A wallet with watched addresses can return `watchonly_name`. A wallet with additional solvable scripts can also return `solvables_name`. Protect the automatic legacy backup like the original. To retry from that BDB backup, stage a copy under a fresh name and use `migratewallet` again. In 30.2.0, `restorewallet` failed on that backup despite the RPC help. It worked on the new SQLite backups.

**4. Check and back up every returned wallet.** Set `ADDRESS` to a known old receiving address. Use the actual returned names. Skip the watch-only commands if there was no such result. Check any additional wallet in the same way and give each backup a different filename.

```bash
via30_cli listwallets
via30_cli -rpcwallet=via016 getwalletinfo
via30_cli -rpcwallet=via016 getbalances
via30_cli -rpcwallet=via016 getaddressinfo "$ADDRESS"
via30_cli -rpcwallet=via016 listtransactions '*' 100 0
via30_cli -rpcwallet=via016 backupwallet "$SAFE/via016.sqlite"

# Only if the RPC returned via016_watchonly.
# Set WATCH to an old watched address.
via30_cli -rpcwallet=via016_watchonly getwalletinfo
via30_cli -rpcwallet=via016_watchonly getbalances
via30_cli -rpcwallet=via016_watchonly getaddressinfo "$WATCH"
via30_cli -rpcwallet=via016_watchonly listtransactions '*' 100 0
via30_cli -rpcwallet=via016_watchonly backupwallet "$SAFE/via016-watch.sqlite"
```

Look for `format=sqlite`, `descriptors=true`, `scanning=false` and a current `lastprocessedblock`. Compare `mine.trusted`, pending and immature balances separately. Check `ismine` and labels on known addresses. In the watch-only wallet, `private_keys_enabled=false` and `ismine=true` for watched addresses are expected. Its balance is separate. A transaction paying both wallets can appear in both histories.

**5. Make the primary wallet reopen.** While `via016` is loaded, run

```bash
via30_cli unloadwallet via016
via30_cli loadwallet via016 true
```

After restarting 30.x, check `via30_cli listwallets`. For each missing returned wallet, run `via30_cli loadwallet NAME true` with its actual name. Repeat the balance, history and address checks with `-rpcwallet`. Keep the original backups. If any check fails, stop and investigate before relying on the migrated wallet.

---

## Blockchain Data Migration

### Using Donor Block Data

Use a backup of the stopped 0.16 node as `<OLD_DATADIR>` and a new,
empty directory as `<NEW_DATADIR>`. Do not use the same path for both.

1. Install the 30.x binary for your platform.
2. Create a new data directory.
3. Copy only the block files:

   **Linux/macOS:**
   ```bash
   mkdir -p "<NEW_DATADIR>/blocks"
   cp "<OLD_DATADIR>/blocks"/blk*.dat "<NEW_DATADIR>/blocks/"
   cp "<OLD_DATADIR>/blocks"/rev*.dat "<NEW_DATADIR>/blocks/"
   ```

   **Windows (PowerShell):**
   ```powershell
   New-Item -ItemType Directory -Force -Path "<NEW_DATADIR>\blocks"
   Copy-Item "<OLD_DATADIR>\blocks\blk*.dat" "<NEW_DATADIR>\blocks\"
   Copy-Item "<OLD_DATADIR>\blocks\rev*.dat" "<NEW_DATADIR>\blocks\"
   ```

4. Start 30.x with `-datadir=<NEW_DATADIR> -reindex` to rebuild the chainstate
   and block index from the copied block files:

   **Linux/macOS:**
   ```bash
   viacoind -datadir="<NEW_DATADIR>" -reindex
   ```

   **Windows:**
   ```powershell
   viacoind -datadir="<NEW_DATADIR>" -reindex
   ```

   If the reindex stops making progress before reaching the current chain
   tip, stop the node and use the full network sync or assumeUTXO described
   below in a new, empty data directory instead.

### Fast Sync with assumeUTXO (Alternative)

If you don't have access to old block data, you can use an assumeUTXO snapshot
to bootstrap quickly. See [viacoin-assumeutxo.md](/doc/viacoin-assumeutxo.md)
for platform-specific instructions.

### What NOT to Copy

| File/Directory | Reason |
|----------------|--------|
| `wallet.dat` | Migrate a backup copy with `migratewallet` (see Wallet Migration) |
| `chainstate/` | Format changed — 30.x will rebuild via -reindex |
| `blocks/index/` | Format changed — 30.x will rebuild via -reindex |
| `peers.dat` | Format may differ — 30.x will discover peers |
| `database/` | BDB environment from old wallet — not needed |
| `fee_estimates.dat` | Format changed — 30.x will re-estimate |

### Full Network Sync (Alternative)

To sync from scratch, create an empty directory for 30.x and start the node
with that directory:

```
viacoind -datadir="<NEW_DATADIR>"
```

The 30.x binary has optimized IBD parameters (32x block download window,
parallel header sync) which should speed up the initial sync compared to
older versions.

---

## Configuration Changes

Review old `viacoin.conf` settings before reusing them with 30.x. Notable
differences:

- The 30.x binary reads `viacoin.conf` (not `bitcoin.conf`)
- Some RPC commands have changed. Check `viacoin-cli -datadir="<NEW_DATADIR>" help` for the current list.
- Fee defaults are different (see below)
- The `-skipcheckpowatload` option (default: true) skips PoW verification at
  startup for faster load times on trusted local data

---

## Fee Defaults

Viacoin 30.x uses Viacoin-specific fee defaults, including higher relay and
wallet fallback thresholds due to Viacoin's smaller block size:

| Setting | Viacoin | Bitcoin |
|---------|---------|---------|
| Incremental relay fee | 0.00001 VIA/kvB | 0.00001 BTC/kvB |
| Minimum relay fee | 0.001 VIA/kvB | 0.000001 BTC/kvB |
| Fallback fee | 0.002 VIA/kvB | 0 BTC/kvB |
| Discard fee | 0.001 VIA/kvB | 0.0001 BTC/kvB |
| Dust relay fee | 0.003 VIA/kvB | 0.00003 BTC/kvB |

If your old `viacoin.conf` sets explicit fee values, review them — some
may now be below the new minimums.

---

## SSE2/AVX2 Scrypt Acceleration

Viacoin 30.x includes SSE2- and AVX2-optimized scrypt for faster PoW
verification. On x86-64 systems (virtually all modern PCs), SSE2 is always
enabled. AVX2 is detected at runtime.

You can verify which implementation is active by checking the debug log
at startup:

```
scrypt: using scrypt-sse2 as built-in
```

---

## Verifying Blockchain Sync

Check sync progress with `viacoin-cli -datadir="<NEW_DATADIR>" getblockchaininfo`.
Once sync finishes, compare the block height and best block hash with your
0.16 node at the same chain tip. These checks cover blockchain data only.

---

## Troubleshooting

### "Error loading block index"

Check that you started 30.x with the new data directory. If you copied
`chainstate/` or `blocks/index/` from 0.16, start again in a fresh directory
using only the block files described above.

### Slow startup / reindex

The `-reindex` process recomputes scrypt hashes for every block. With the
default `-skipcheckpowatload=true`, PoW verification is skipped at startup,
but the full reindex still takes time. On a modern machine, expect
several hours for Viacoin's 13.6M+ blocks.

Consider using assumeUTXO for a faster bootstrap — see
[viacoin-assumeutxo.md](/doc/viacoin-assumeutxo.md).
