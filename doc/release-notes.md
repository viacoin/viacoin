Viacoin Core v30.2.2 Release Notes
=================================

Viacoin Core 30.2.2 stops the wallet from using Taproot, which is not active
on Viacoin. **Everyone who uses the 30.2.0 or 30.2.1 wallet should upgrade,
then check for coins on Taproot addresses and move them.**

Taproot addresses start with `via1p`. Viacoin does not enforce the Taproot
spending rules, so coins on these addresses are not protected the way coins
on other Viacoin addresses are.

Who is affected
---------------

Wallets used with 30.2.0 or 30.2.1 may hold coins on Taproot addresses:

- You created an address that starts with `via1p` and received coins on it.
- The wallet chose a Taproot address for your change. It could do this by
  itself, so check your wallet even if you never created such an address.

Coins on other addresses are not affected. Neither are Viacoin Core 0.16
wallets, or nodes that run without a wallet. The network rules are unchanged.

Upgrading from 30.2.0 or 30.2.1
-------------------------------

Shut down Viacoin Core and wait for it to exit. Replace the binaries with
30.2.2 and restart using the same data directory. Your wallets, balances and
addresses stay as they are.

If `viacoin.conf` contains `addresstype=bech32m` or `changetype=bech32m`,
remove that line. 30.2.2 does not start with it.

If you upgrade from 30.2.0, also follow the header check in the
[30.2.1 release notes](https://github.com/viacoin/viacoin/releases/tag/v30.2.1).

Check your wallets and move the coins
-------------------------------------

Let the node finish syncing. In Viacoin-Qt, open **Window → Console**. If you
have more than one wallet open, choose the wallet at the top. On the command
line, put `viacoin-cli -rpcwallet=<wallet name>` before each command. Repeat
the steps for every wallet you have used with 30.2.0 or 30.2.1.

1. List your coins:

       listunspent 0

   Look for each `address` that starts with `via1p`. If there is none, you
   are done. Newly mined coins appear once they mature. Coins you locked
   appear after you unlock them.

2. Create a normal address in the same wallet. It starts with `via1q`:

       getnewaddress "" bech32

3. If the wallet is encrypted, unlock it for ten minutes:

       walletpassphrase "<passphrase>" 600

   On the command line, use `-stdinwalletpassphrase walletpassphrase 600`
   instead. It asks for the passphrase and keeps it out of your shell history.

4. Send the coins to the new address. Fill in the address from step 2 and
   the `txid` and `vout` of each `via1p` coin from step 1:

       sendall '["<via1q address>"]' null unset null '{"inputs":[{"txid":"<txid>","vout":<vout>}]}'

   For more coins, add more entries to the list, separated by commas:
   `[{"txid":"...","vout":0},{"txid":"...","vout":1}]`. The fee is taken from
   the amount.

   **Move at most 100 coins at a time.** A transaction with too many coins
   does not fit in a Viacoin block and never confirms.

5. Wait for the transaction to confirm, then run `listunspent 0` again. If
   an address still starts with `via1p`, repeat steps 3 and 4.

These quotes work in the Qt console and in Linux and macOS shells. On Windows,
use the Qt console.

Give a new address to anyone who still has an old `via1p` address of yours.
Coins sent to it arrive in your wallet, but you have to move them again.

What changed in the wallet
--------------------------

- New, encrypted and migrated wallets get no Taproot descriptors.
- The wallet no longer creates `bech32m` addresses, for receiving or for
  change. Viacoin-Qt no longer offers them.
- Increasing the fee of an earlier payment replaces its Taproot change with
  a normal change address.
- Existing Taproot coins stay visible and spendable. This also works after
  you restore a wallet from a backup of the wallet file, or from private
  descriptors that you exported with `listdescriptors true`.
- `importdescriptors` imports private `tr()` and `rawtr()` descriptors as
  inactive and says so in a warning. The wallet can spend their coins but
  creates no new addresses from them.
- Encrypting an older wallet makes its Taproot descriptors inactive.

You can still pay a `via1p` address that someone gives you. Those coins have
the same lack of protection, so ask for a `via1q` address instead.

Upgrading from 0.16
-------------------

Viacoin Core 0.16 is end-of-life and receives no security fixes.
Back up your wallet and quit 0.16. Rename the old data folder before
starting 30.2.2. Sync from the network, then use **File → Migrate Wallet**
on a copy of your wallet. Follow the [migration guide](viacoin-migration.md)
to check and back up each wallet.

Until you have migrated, isolate any remaining 0.16 node from untrusted
peers. Run it with `-listen=0` and `-connect=<address>` pointing to your own
30.2.2 node, with no other peers configured.
