# Recover Viacoin private keys in Viacoin Core 30.2.1

If you have a working 0.16 wallet, follow the [migration guide](viacoin-migration.md).
A normal upgrade leaves your `wallet.dat` backup, the original wallet in the renamed folder and an automatic `.legacy.bak` file.
You don't need to export or import keys.

Use this guide if you only have private keys, a text export or recovery words. Keep the original files and all backups.
Importing keys lets you spend the VIA they control. It won't restore your labels, address book or multisignature setup.

## Protect your keys

**Anyone who reads your keys or recovery words can take your VIA.** Never enter them on a website or send them to anyone.
Use a trusted computer. Turn off screen sharing, clipboard history and clipboard sync before handling keys.

- **Text exports** contain plain-text private keys even if the wallet was encrypted. Keep them offline on encrypted storage.
  Never save them in a cloud folder or email them.
- **The 30.2.1 console** doesn't hide keys in `getdescriptorinfo` or `importdescriptors`.
  They can stay visible in the transcript and command history until you quit Viacoin Core.
  Clearing the screen leaves the history in place. Never share console screenshots or error messages containing keys.
- **Passphrases** are visible as you type. In the double-quoted examples below, replace the placeholder with your passphrase.
  Within the quotes, type `\\` for each backslash and `\"` for each double quote.

## Choose a recovery method

- **Individual private keys** — Follow [A](#a-recover-a-private-key) for each key, including any you imported into 0.16.
- **A 0.16 text export** — Viacoin Core 30.2.1 can't load the whole file. Open it offline in a local text editor.
  If you see `# extended private masterkey:`, [B](#b-recover-the-016-master-key-advanced) can recover many keys at once.
  Otherwise use A.
- **Recovery words** — Go to [C](#c-recover-words-from-another-wallet). Don't type the words into the console.

## Export private keys from 0.16

Skip this if you already have an export or 0.16 is closed.
Only export if you need a separate copy of the keys and 0.16 is still open after **File → Backup Wallet** succeeded.
Never reopen 0.16 to export keys. Restarting it can turn network activity back on.

Disconnect the computer from the internet. Check that the connections icon says **Network activity disabled**.
Stop if several wallets are open because the 0.16 console always uses the first wallet.

1. Choose **Help → Debug window** and open the **Console** tab.
2. If the wallet is encrypted, type `walletpassphrase "your passphrase" 600` and press **Enter**.
   This unlocks it for ten minutes.
3. Type `dumpwallet "<full path>"` and press **Enter**. Use forward slashes even on Windows.
   Choose an existing folder on your encrypted drive and a new filename. Adjust the path to match your drive.

   | System | Example |
   | --- | --- |
   | Windows | `dumpwallet "E:/viacoin-backup/viacoin-keys.txt"` |
   | macOS | `dumpwallet "/Volumes/USB/viacoin-backup/viacoin-keys.txt"` |
   | Linux | `dumpwallet "/media/yourname/USB/viacoin-backup/viacoin-keys.txt"` |

4. If you unlocked the wallet, run `walletlock` immediately, even if the export failed.
5. Choose **File → Exit** on Windows or Linux, or press **Command-Q** on macOS.
   Wait for the shutdown window to disappear. Leave 0.16 closed.
6. Open the export offline and check that its last line reads `# End of dump`.
   A filename alone doesn't confirm a complete export. If the line is missing, don't rely on the file.
   Close the file and disconnect the drive before reconnecting to the internet.

## A. Recover a private key

1. Wait for 30.2.1 to download the full blockchain without pruning, as in [step 4 of the migration guide](viacoin-migration.md#4-download-the-blockchain).
   Disconnect the computer from the internet while you handle keys.
   Choose **File → Create Wallet…** and enter a new name such as `Recovery`.
   Leave **External signer** and **Disable Private Keys** unchecked. Select **Encrypt Wallet** and **Make Blank Wallet**.
   Click **Create**, set a new passphrase and keep it safe.
2. Choose **Window → Console**. If there's a wallet list, select **Recovery**.
   Use this window for the commands below, so your keys stay out of your system's command history.
3. Use your private key in wallet import format (WIF). If you have an export, look for your address after `addr=`.
   Skip lines marked `script=1` because they contain scripts. On a key line, copy only the first item, before the date.
   Leave out the date, label and address.
4. Replace `KEY` below with the private key. Keep the quotes and press **Enter**.

   ```text
   getdescriptorinfo "combo(KEY)"
   ```

   Check that `hasprivatekeys` is `true`. Find the eight characters in the **checksum** field.
   Ignore the **descriptor** field because it leaves out the private key.
5. Unlock **Recovery** for ten minutes with `walletpassphrase "your new passphrase" 600`.
   In the next command, use the same key and replace `CHECKSUM` with those eight characters. Keep the `#` and both single quotes.

   ```text
   importdescriptors '[{"desc":"combo(KEY)#CHECKSUM","timestamp":0}]'
   ```

6. Wait for the scan to finish. This can take hours because `0` tells Core to check the whole blockchain.
   Using `"now"` can miss old payments. Look for `"success": true` for every entry and read any warnings.
   Type `walletlock` when the command finishes, even if it failed.
7. For another key, repeat steps 3–6 in the same wallet. Each key needs its own checksum.
   Include change keys because they can hold VIA left over from earlier payments.

**After the import**, close the export, clear the clipboard and quit Viacoin Core completely.
Disconnect the drive containing the export before reconnecting to the internet. Reopen Viacoin Core.
Wait for **Up to date**, then check **Overview** and **Transactions** against your records and back up **Recovery**
with **File → Backup Wallet**. Use a new filename and wait for **Backup Successful**.
If a payment is missing, keep all backups and stop before sending VIA.
This wallet can spend recovered funds. Use a separate, ordinary wallet for new receiving addresses.

## B. Recover the 0.16 master key (advanced)

Follow steps 1–2 in A. If you already created **Recovery**, select it in the console.
Use only the long string starting with `xprv` after `# extended private masterkey:` in your 0.16 export.
A line marked `hdmaster=1` holds seed material. Importing it as a single key won't recover the addresses made from it.

Look for `hdkeypath=` in the export. For example, `m/0'/1'/42'` is change key 42.
The command below covers both receiving and change keys. Replace `MASTER` with the extended private key.
Keep the angle brackets, semicolon and every `h` exactly as shown.

```text
getdescriptorinfo "combo(MASTER/0h/<0h;1h>/*h)"
```

Check that `hasprivatekeys` is `true`. Copy the **checksum** field and unlock **Recovery** as in A, steps 4–5.
Replace `MASTER` and `CHECKSUM` below with the same master key and its checksum. The example checks keys 0 through 999 on each branch.
Raise `999` to cover the highest last number in either branch, including any addresses used since the export.

```text
importdescriptors '[{"desc":"combo(MASTER/0h/<0h;1h>/*h)#CHECKSUM","timestamp":0,"range":[0,999]}]'
```

Finish as in A, starting at step 6. **The master key misses keys imported separately and keys from older masters.**
Use A for those individual keys. If you see `inactivehdmaster=1`, don't assume that the current master covers every payment.

## C. Recover words from another wallet

Viacoin Core 30.2.1 can't restore a seed phrase directly. First identify the wallet that gave you the words.
Electrum and BIP39 phrases can look alike but work differently.

- **If you still have the original wallet**, use its verified recovery procedure offline where possible. Supply the original optional seed passphrase if you used one.
  Check a familiar VIA address before you proceed. If the wallet can export Viacoin private keys, follow A for the receiving and change keys.
- **If you only have the words**, confirm the wallet format, VIA account, address type and derivation paths first.
  A different passphrase or path can open an empty wallet. Don't guess the path in B or use an online converter.
  If you can't verify a known address, stop and keep the words private.

The seed-phrase route hasn't been tested for this guide.
