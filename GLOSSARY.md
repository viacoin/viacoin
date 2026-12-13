# Viacoin

Viacoin has its own chain and consensus rules. Its node software shares a source history with Bitcoin Core.

## Mining

**AntiGravityWave (AGW)** is Viacoin’s difficulty adjustment algorithm. It uses recent block times and targets to calculate the next proof-of-work target.

**Merged mining** lets a miner use the same work for a parent chain and Viacoin.

**Parent block** is the block candidate on the other chain whose coinbase commits to the Viacoin block in **merged mining**. It need not be accepted on the parent chain.

**Auxiliary proof of work (auxpow)** is the proof linking a Viacoin block to a **parent block** and its work.

## Release lines

**Upstream branch** (`NN.x-btc`) contains unmodified Bitcoin Core history for a major version.

**Patch branch** (`NN.x-via-patches`) is an ordered series of Viacoin changes on a specific **upstream branch** commit.

**Release branch** (`NN.x-via`) is the maintained Viacoin source for that major version.

**Default branch** (`master`) follows the newest released **release branch**. **Legacy branch** (`master-legacy`) preserves Viacoin 0.16. **Archive tags** (`archive/*`) retain retired branch tips.
