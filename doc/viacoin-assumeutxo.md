# Viacoin assumeUTXO Fast-Sync

assumeUTXO allows a new Viacoin node to bootstrap from a UTXO snapshot at a
trusted block height instead of validating all 13.6M+ blocks from genesis.
The snapshot is verified against a hash hardcoded in `src/kernel/chainparams.cpp`,
so even snapshots obtained from untrusted sources are safe to use.

The generic assumeUTXO documents inherited from Bitcoin Core use the default
data directory in their examples. Follow this guide instead.

## Current snapshot

| Field | Value |
|-------|-------|
| Height | 13,644,731 |
| Block hash | `4fbc17c6edf747be9bb16ba3c99dfc3925ed1d891098398d082adcdadcb9afcd` |
| UTXO set hash | `92015bf35909d0c19665d94077f363fd506970c4ec35a53f80f9527603d1310c` |
| Chain TX count | 14,345,241 |
| UTXO coins | 3,757,889 |
| Snapshot file size | ~223 MB |

## Quick start

Use a new, empty data directory for 30.x. Never point 30.x at a data
directory used by Viacoin Core 0.16 (the old default `~/.viacoin`,
`~/Library/Application Support/Viacoin` or `%APPDATA%\Viacoin`). Pass the
same `-datadir` to every `viacoind`, `viacoin-qt` and `viacoin-cli` command.

1. Start 30.x with its own data directory.
2. Download the snapshot file.
3. Load it with `loadtxoutset`.

After loading, the node will have a usable chainstate at the snapshot height
and sync the remaining blocks from peers. A background validation from genesis
runs concurrently and will eventually catch up to the snapshot block.

Monitor both chainstates with (replace `<NEW_DATADIR>` with your 30.x data
directory):

```bash
viacoin-cli -datadir="<NEW_DATADIR>" getchainstates
```

## Platform-specific instructions

### Linux

```bash
# A new directory, not ~/.viacoin
VIACOIN_DATADIR="$HOME/.viacoin-snapshot"
mkdir -p "$VIACOIN_DATADIR"

# Download the snapshot (replace URL with actual hosting location)
wget -O "$VIACOIN_DATADIR/utxo_snapshot.dat" <SNAPSHOT_URL>

viacoind -datadir="$VIACOIN_DATADIR" -daemon
viacoin-cli -datadir="$VIACOIN_DATADIR" -rpcclienttimeout=0 loadtxoutset "$VIACOIN_DATADIR/utxo_snapshot.dat"
```

Alternatively, using the Qt GUI:

```bash
viacoin-qt -datadir="$VIACOIN_DATADIR" &
# Then from a terminal:
viacoin-cli -datadir="$VIACOIN_DATADIR" -rpcclienttimeout=0 loadtxoutset "$VIACOIN_DATADIR/utxo_snapshot.dat"
```

After `loadtxoutset` completes, the snapshot file can be deleted to save disk
space:

```bash
rm "$VIACOIN_DATADIR/utxo_snapshot.dat"
```

### macOS

```bash
# A new directory, not ~/Library/Application Support/Viacoin
VIACOIN_DATADIR="$HOME/Library/Application Support/Viacoin-snapshot"
mkdir -p "$VIACOIN_DATADIR"

curl -L -o "$VIACOIN_DATADIR/utxo_snapshot.dat" <SNAPSHOT_URL>

viacoind -datadir="$VIACOIN_DATADIR" -daemon
viacoin-cli -datadir="$VIACOIN_DATADIR" -rpcclienttimeout=0 loadtxoutset "$VIACOIN_DATADIR/utxo_snapshot.dat"
```

### Windows

```powershell
# A new directory, not %APPDATA%\Viacoin
$VIACOIN_DATADIR = "$env:APPDATA\Viacoin-snapshot"
New-Item -ItemType Directory -Force -Path $VIACOIN_DATADIR

Invoke-WebRequest -Uri <SNAPSHOT_URL> -OutFile "$VIACOIN_DATADIR\utxo_snapshot.dat"

Start-Process -FilePath viacoind -ArgumentList "-datadir=`"$VIACOIN_DATADIR`""
viacoin-cli "-datadir=$VIACOIN_DATADIR" -rpcclienttimeout=0 loadtxoutset "$VIACOIN_DATADIR\utxo_snapshot.dat"
```

The GUI uses the same `-datadir` option, for example
`viacoin-qt -datadir=<NEW_DATADIR>`.

## How it works

1. `loadtxoutset` reads the snapshot file and deserializes the UTXO set into a
   new `chainstate_snapshot/` directory inside the data directory.

2. The snapshot's `hash_serialized` is checked against the value hardcoded in
   `src/kernel/chainparams.cpp`. If it doesn't match, the load is rejected.
   This means even a tampered download cannot compromise your node.

3. The snapshot chainstate becomes the active chainstate. The node syncs
   forward from the snapshot height to the network tip using normal block
   download.

4. A background chainstate validates blocks from genesis to the snapshot
   height. This takes several hours but happens in the background -- your
   node is usable immediately.

5. Once background validation reaches the snapshot block and confirms the
   UTXO set matches, the two chainstates are merged and the background
   validation is cleaned up.

## Pruning

A pruned node can load a snapshot. The snapshot file can be deleted as soon as
`loadtxoutset` finishes.

During background validation there will be two chainstate directories on disk,
each potentially multiple gigabytes. The minimum `-prune` setting for a snapshot
node is 1100 MiB (overrides the normal 550 MiB minimum).

## Generating a new snapshot

If you have a fully synced Viacoin node, you can generate a fresh snapshot:

```bash
viacoin-cli -datadir="<NEW_DATADIR>" -rpcclienttimeout=0 dumptxoutset utxo_snapshot.dat latest
```

This produces output like:

```json
{
  "coins_written": 3757889,
  "base_hash": "4fbc17c6edf747be9bb16ba3c99dfc3925ed1d891098398d082adcdadcb9afcd",
  "base_height": 13644731,
  "path": "/home/user/.viacoin-snapshot/utxo_snapshot.dat",
  "txoutset_hash": "92015bf35909d0c19665d94077f363fd506970c4ec35a53f80f9527603d1310c",
  "nchaintx": 14345241
}
```

To use the new snapshot on other nodes, its data must be added to
`src/kernel/chainparams.cpp` in the `m_assumeutxo_data` array and the binary
must be recompiled. Without a matching entry in chainparams, `loadtxoutset`
will reject the snapshot.

To verify an existing hardcoded snapshot hash, regenerate it using the
`rollback` type:

```bash
viacoin-cli -datadir="<NEW_DATADIR>" -rpcclienttimeout=0 dumptxoutset utxo_snapshot.dat rollback
```

## Troubleshooting

**"assumeutxo snapshot not found"** -- The node didn't find a snapshot
chainstate on disk. This is normal for a fresh node. Either use `loadtxoutset`
to load one, or do a full IBD from genesis.

**"Failed to read block header from disk"** -- This can happen if the node
was compiled before the Bug C fix (CBlockIndex auxpow removal). Ensure you
are running a build from commit `f4f3418bda` or later.

**Background validation is slow** -- Normal for Viacoin. The 13.6M blocks
require scrypt PoW verification for each header. Background validation may
take several hours. Your node remains fully usable during this time.

**Disk space concerns** -- During background validation, two chainstates
exist on disk. Ensure you have at least 30 GB free. The extra chainstate
is cleaned up automatically after validation completes.
