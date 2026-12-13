# Viacoin assumeUTXO Fast-Sync

assumeUTXO lets a new Viacoin node sync from a UTXO snapshot while it
validates earlier blocks from genesis in the background.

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
| Snapshot file size | ~223 MiB |
| Snapshot file SHA256 | `a6bee6f0dd1938adff505bd2994567f0b5fe5c1cbb9f41880eef5616c85c25d3` |

## Quick start

Use a new, empty data directory for 30.x. Never point 30.x at a data
directory used by Viacoin Core 0.16 (the old default `~/.viacoin`,
`~/Library/Application Support/Viacoin` or `%APPDATA%\Viacoin`). Pass the
same `-datadir` to every `viacoind`, `viacoin-qt` and `viacoin-cli` command.

1. Start Viacoin Core 30.2.1 with its own data directory.
2. Download [viacoin-utxo-snapshot-13644731.dat](https://github.com/viacoin/viacoin/releases/download/v30.2.0/viacoin-utxo-snapshot-13644731.dat)
   from the [30.2.0 release](https://github.com/viacoin/viacoin/releases/tag/v30.2.0).
   30.2.1 still uses this snapshot because its UTXO set hash is in
   `src/kernel/chainparams.cpp`.
3. Use the command for your platform below to compare the file's SHA256 with
   the entry for that filename in the release's signed
   [SHA256SUMS](https://github.com/viacoin/viacoin/releases/download/v30.2.0/SHA256SUMS).
   Stop if the checksums differ (ignore letter case). The file checksum
   covers the entire download. The UTXO set hash covers the coins it contains.
4. Wait until `getchainstates` reports at least 13,644,731 `headers`, then
   load the file with `loadtxoutset`. You don't need to wait for `blocks`
   to reach that height.

The node then downloads blocks from peers starting at height 13,644,732
and validates them up to the network tip. Wait for this sync to finish
before relying on the node for current balances.

Use `getchainstates` to check header sync and monitor both chainstates.
Replace `<NEW_DATADIR>` with your 30.x data directory.

```bash
viacoin-cli -datadir="<NEW_DATADIR>" getchainstates
```

## Platform-specific instructions

### Linux

```bash
# A new directory, not ~/.viacoin
VIACOIN_DATADIR="$HOME/.viacoin-snapshot"
mkdir -p "$VIACOIN_DATADIR"

viacoind -datadir="$VIACOIN_DATADIR" -daemon
SNAPSHOT="$VIACOIN_DATADIR/viacoin-utxo-snapshot-13644731.dat"
wget -O "$SNAPSHOT" https://github.com/viacoin/viacoin/releases/download/v30.2.0/viacoin-utxo-snapshot-13644731.dat
sha256sum "$SNAPSHOT"
viacoin-cli -datadir="$VIACOIN_DATADIR" -rpcwait getchainstates
```

Load the snapshot once the checksum matches and `headers` is at least 13,644,731.

```bash
viacoin-cli -datadir="$VIACOIN_DATADIR" -rpcclienttimeout=0 loadtxoutset "$SNAPSHOT"
```

For the Qt GUI, use this command in place of `viacoind` to enable RPC.

```bash
viacoin-qt -datadir="$VIACOIN_DATADIR" -server &
```

### macOS

```bash
# A new directory, not ~/Library/Application Support/Viacoin
VIACOIN_DATADIR="$HOME/Library/Application Support/Viacoin-snapshot"
mkdir -p "$VIACOIN_DATADIR"

viacoind -datadir="$VIACOIN_DATADIR" -daemon
SNAPSHOT="$VIACOIN_DATADIR/viacoin-utxo-snapshot-13644731.dat"
curl -fL -o "$SNAPSHOT" https://github.com/viacoin/viacoin/releases/download/v30.2.0/viacoin-utxo-snapshot-13644731.dat
shasum -a 256 "$SNAPSHOT"
viacoin-cli -datadir="$VIACOIN_DATADIR" -rpcwait getchainstates
```

Load the snapshot once the checksum matches and `headers` is at least 13,644,731.

```bash
viacoin-cli -datadir="$VIACOIN_DATADIR" -rpcclienttimeout=0 loadtxoutset "$SNAPSHOT"
```

### Windows

```powershell
# A new directory, not %APPDATA%\Viacoin
$VIACOIN_DATADIR = "$env:APPDATA\Viacoin-snapshot"
New-Item -ItemType Directory -Force -Path $VIACOIN_DATADIR

Start-Process -FilePath viacoind -ArgumentList "-datadir=`"$VIACOIN_DATADIR`""
$SNAPSHOT = "$VIACOIN_DATADIR\viacoin-utxo-snapshot-13644731.dat"
Invoke-WebRequest -Uri https://github.com/viacoin/viacoin/releases/download/v30.2.0/viacoin-utxo-snapshot-13644731.dat -OutFile $SNAPSHOT
(Get-FileHash -Algorithm SHA256 -LiteralPath $SNAPSHOT).Hash
viacoin-cli "-datadir=$VIACOIN_DATADIR" -rpcwait getchainstates
```

Load the snapshot once the checksum matches and `headers` is at least 13,644,731.

```powershell
viacoin-cli "-datadir=$VIACOIN_DATADIR" -rpcclienttimeout=0 loadtxoutset "$SNAPSHOT"
```

For the Qt GUI, use this command in place of the `Start-Process` line above.

```powershell
Start-Process -FilePath viacoin-qt -ArgumentList "-datadir=`"$VIACOIN_DATADIR`" -server"
```

## How it works

1. `loadtxoutset` reads the snapshot file and deserializes the UTXO set into a
   new `chainstate_snapshot/` directory inside the data directory.

2. `loadtxoutset` rejects a wrong or tampered snapshot if the base block
   is unrecognized or the computed UTXO set hash differs from the
   `hash_serialized` value in `src/kernel/chainparams.cpp`.

3. The snapshot chainstate becomes the active chainstate. The node syncs
   forward from the snapshot height to the network tip using normal block
   download.

4. A background chainstate validates blocks from genesis to the snapshot
   height. This can take hours or longer depending on hardware and network
   speed. You can use the node at the tip while this continues.

5. Once background validation reaches the snapshot block and confirms the
   UTXO set matches, `getchainstates` shows one chainstate with `validated`
   set to `true`. The node removes the background chainstate on the next
   startup.

## Pruning

A pruned node can load a snapshot. You can delete the snapshot file once
`loadtxoutset` succeeds.

During background validation there will be two chainstate directories on disk,
each potentially multiple gigabytes. Automatic pruning still accepts
`-prune=550`, but the node allocates a block file target of at least 550 MiB
per chainstate (1100 MiB total while both are active).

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
viacoin-cli -datadir="<NEW_DATADIR>" -rpcclienttimeout=0 dumptxoutset utxo_rollback.dat rollback
```

## Troubleshooting

**"The base block header ... must appear in the headers chain"** -- Wait for
`headers` in `getchainstates` to reach 13,644,731 and retry `loadtxoutset`.

**"Failed to read block header from disk"** -- A full AuxPoW header requires
the block file. Check whether the node has downloaded the block or pruned it.

**Background validation is slow** -- While `getchainstates` shows two
chainstates, the first one's `blocks` tracks background validation. The
second shows progress toward the network tip.

**Disk space concerns** -- During background validation, two chainstates
exist on disk. Ensure you have at least 30 GB free. The extra chainstate
is cleaned up on the next startup after validation completes.
