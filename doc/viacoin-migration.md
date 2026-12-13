# Upgrade Viacoin Core 0.16 to 30.2.1

**Back up your wallet and rename the old data folder before starting 30.2.1.**
Otherwise, 30.2.1 can open your 0.16 folder.

These steps assume you can spend VIA from one 0.16 wallet named `wallet.dat` in the default folder.
You'll use the wallet window (`viacoin-qt`), download the blockchain again and convert a copy. Your VIA stays where it is.
If you use several wallets or a custom folder, identify and back up each wallet before changing any folder names.

## 1. Find your 0.16 wallet

Viacoin Core 0.16 no longer gets security fixes. Leave it closed if it's already stopped.
If it's running, point to the connections icon. Click it only if it says **Click to disable network activity**.
Check that the tooltip now says **Network activity disabled**.

| System | Where to look | 0.16 data folder |
| --- | --- | --- |
| Linux | Show hidden files in your home folder. | `~/.viacoin` |
| macOS | In Finder, choose **Go → Go to Folder** and enter `~/Library/Application Support`. | `~/Library/Application Support/Viacoin` |
| Windows | Enter `%APPDATA%` in the File Explorer address bar. | `%APPDATA%\Viacoin` |

**On Windows**, if you see `wallet` without `.dat`, turn on file name extensions. In Windows 11, choose **View → Show → File name extensions**.

Look for `wallet.dat` inside `wallets` or directly inside the data folder.
If you can't find your wallet or see two copies, stop before renaming anything.

## 2. Back up your wallet

Use an empty folder on a private USB stick or external drive. Keep the drive secure.
If you have a second drive, keep another copy in a separate safe place.
Never share your wallet file, private keys or passphrase.

- **If 0.16 is open**, note your available balance and a recent transaction.
  Find a familiar address under **File → Receiving addresses** and save it with your notes.
  Choose **File → Backup Wallet** and save `wallet.dat` on the drive. Wait for **Backup Successful**.
  Then choose **File → Exit** on Windows or Linux, or press **Command-Q** on macOS.
  Wait for the shutdown window to disappear. Leave 0.16 closed.
- **If 0.16 shut down cleanly**, copy `wallet.dat` to the drive. Don't reopen 0.16.
  Never copy the file by hand while 0.16 is running.

Stop if 0.16 didn't shut down cleanly, the backup failed or the file is missing or empty.

## 3. Rename the old data folder

**Before renaming anything**, make sure 0.16 has finished shutting down and you have a copy of `wallet.dat` on your backup drive.

**Stop if the new name is already in use.** Don't merge or replace folders.

Rename only the last folder, `Viacoin` on Windows and macOS or `.viacoin` on Linux.
Leave it in the same place with everything inside. This keeps 30.2.1 from opening the old folder by default.

| System | Before | After |
| --- | --- | --- |
| Windows | `C:\Users\<you>\AppData\Roaming\Viacoin` | `C:\Users\<you>\AppData\Roaming\Viacoin-0.16` |
| macOS | `/Users/<you>/Library/Application Support/Viacoin` | `/Users/<you>/Library/Application Support/Viacoin-0.16` |
| Linux | `/home/<you>/.viacoin` | `/home/<you>/.viacoin-0.16` |

These paths are examples. `<you>` is your account name. On Windows, `%APPDATA%` usually opens `Roaming`. Leave `Roaming` unchanged.

- **Windows** — Enter `%APPDATA%` in the File Explorer address bar and press **Enter**.
  Right-click the `Viacoin` folder, choose **Rename**, type `Viacoin-0.16` and press **Enter**.
- **macOS** — In Finder, choose **Go → Go to Folder**. Enter `~/Library/Application Support` and press **Return**.
  Click `Viacoin` once, press **Return**, type `Viacoin-0.16` and press **Return** again.
- **Linux** — Open your home folder and turn on **Show Hidden Files** (**Ctrl+H** in GNOME Files).
  Right-click `.viacoin`, choose **Rename**, type `.viacoin-0.16` and press **Enter**. Keep the first dot.

Leave the old block files in the renamed folder. Don't copy them into the new installation.

## 4. Download the blockchain

On Windows, check `%LOCALAPPDATA%\Viacoin` first. If that folder already exists, stop before opening 30.2.1.

1. Install and open [Viacoin Core 30.2.1](https://github.com/viacoin/viacoin/releases/tag/v30.2.1).
   On the welcome screen, select **Use the default data directory**.
2. Make sure **Limit block chain storage to** is unchecked so your wallet can scan old transactions.
   Check that you have room for the full download before clicking **OK**.
3. Choose **Window → Information**. **Datadir** shows your new folder.
   Linux and macOS reuse the original path. Windows normally uses `%LOCALAPPDATA%\Viacoin` after the rename.
   If the welcome screen never appeared or **Datadir** shows an unexpected folder, quit and check the folder before copying your wallet.
4. Wait for the download to finish. Point to the sync icon to check for **Up to date**.
   **No wallet has been loaded** is normal. Syncing alone cannot recover your keys.

## 5. Migrate a copy

1. Leave 30.2.1 open. In your file manager, open `wallets` inside the new data folder.
   If `Personal`, `Personal_watchonly` or `Personal_solvables` already exists, stop before copying anything.
   Otherwise, create an empty folder named `Personal`. This will be your wallet name. Skip **Create Wallet**.
2. Copy `wallet.dat` from your backup drive into `Personal`. Keep the backup on the drive.
   Check that `wallets/Personal/wallet.dat` matches the backup's size.
3. Choose **File → Migrate Wallet → Personal** and click **Yes**.
   If you encrypted your wallet, enter your 0.16 passphrase when prompted.
4. Wait for **Migration Successful**. Note every wallet name in the message.

If you see **No wallets available**, check **Datadir** and the filename, then reopen **Migrate Wallet**.
No restart is needed. **Open Wallet** and **Restore Wallet** cannot convert a 0.16 wallet.

## 6. Check your balance and make new backups

1. Look for **Personal** in the window title. Use the **Wallet** list to switch if several wallets are open.
   Check **Available** on **Overview** and look for familiar payments under **Transactions**.
   Compare **Window → Receiving addresses** with your records.
   Allow for payments since the backup.
2. Check any extra wallets separately. `Personal_watchonly` tracks addresses without the keys to spend their VIA.
   `Personal_solvables` holds payment scripts your old wallet knew but did not watch.
3. For each wallet, choose **File → Backup Wallet**. Use a different filename on your backup drive each time.
   Wait for **Backup Successful**. Keep the 0.16 backup and renamed folder.
4. Quit and reopen 30.2.1. Sometimes only the extra wallets reopen.
   If **Personal** is missing, choose **File → Open Wallet → Personal** and check the balance again.

**If migration fails or anything is missing**, stop before sending VIA. Keep your old folder, your backups and any `.legacy.bak` file in `wallets`.
The automatic backup is still a 0.16 wallet. **Restore Wallet** cannot open it in 30.2.1.
If you only have private keys, a text export or a seed phrase, see [key recovery](viacoin-key-recovery.md).
Ask for help at <https://github.com/viacoin/viacoin/issues> with the error message. Remove personal details first.
Never send anyone your wallet, key export, passphrase or a screenshot of the console.

## For node operators

For each running 0.16 wallet, use `backupwallet` with a new filename on a private drive outside the data folder.
Check the backup. Stop 0.16, wait for it to exit and rename its data folder.

Start 30.2.1 `viacoind` with a fresh data directory and pruning disabled.
If you specify `-datadir`, create the empty directory first and pass the same path to `viacoin-cli`.
If you use `-walletdir`, create an empty directory first and pass its absolute path to `viacoind` at startup.
Wait for sync to finish. If you have no wallet, stop here.

Check the startup log for `Using wallet directory`. In that directory, check that `Personal`, `Personal_watchonly` and `Personal_solvables` are unused.
Create `Personal` and copy the backup into it as `wallet.dat`. Keep the original backup.

Check that `viacoin-cli listwalletdir` lists `Personal` as a legacy wallet.
For an unencrypted wallet, run `viacoin-cli -rpcclienttimeout=0 migratewallet Personal`.
For an encrypted wallet, use the window or pipe one passphrase line from a secret manager to
`viacoin-cli -rpcclienttimeout=0 -stdin migratewallet Personal`. Keep passphrases out of command arguments.

Record `backup_path` and all wallet names. Select each with `-rpcwallet` for `getwalletinfo`, `getbalances` and `backupwallet`.
After restart, check `viacoin-cli listwallets`. If `Personal` is missing, run `viacoin-cli loadwallet Personal true`.

**To help the network**, you can accept incoming connections on TCP port 5223 on Viacoin mainnet.
By default, 30.2.1 asks your router to open this port using PCP or NAT-PMP.
If your router doesn't support either, you can forward TCP port 5223 to your computer in the router settings.
