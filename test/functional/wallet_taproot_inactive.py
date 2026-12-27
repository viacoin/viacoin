#!/usr/bin/env python3
# Copyright (c) 2026 The Viacoin developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Test that the wallet does not use Taproot while it is not active on Viacoin.

data/wallet_30_2_1.dump is a default regtest wallet made by Viacoin Core 30.2.1 with -keypool=1.
It has Taproot descriptors, so it stands in for the wallets of existing users.
"""

from pathlib import Path
import subprocess
import sys

from test_framework.address import VIACOIN_REGTEST_SEGWIT_HRP
from test_framework.blocktools import COINBASE_MATURITY
from test_framework.descriptors import descsum_create
from test_framework.key import H_POINT
from test_framework.messages import COIN
from test_framework.segwit_addr import encode_segwit_address
from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import (
    assert_equal,
    assert_raises_rpc_error,
)

ADDRESS_ERROR = "Cannot create bech32m addresses when Taproot is not active"
DESCRIPTOR_ERROR = "Cannot create a bech32m descriptor when Taproot is not active"
IMPORT_WARNING = "Taproot is not active. The descriptor was imported as inactive, so the wallet can show and spend its coins but creates no new addresses from it."
BUMP_ERROR = "Cannot reuse wallet Taproot change when Taproot is not active. Omit original_change_index"
TAPROOT = "witness_v1_taproot"
SEGWIT = "witness_v0_keyhash"


class WalletTaprootInactiveTest(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 1
        self.setup_clean_chain = True
        signer = Path(__file__).resolve().parent / "mocks" / "signer.py"
        self.extra_args = [["-keypool=5", f"-signer={sys.executable} {signer}"]]

    def skip_test_if_missing_module(self):
        self.skip_if_no_wallet()
        self.skip_if_no_wallet_tool()
        self.skip_if_no_external_signer()

    def run_test(self):
        self.node = self.nodes[0]
        self.miner = self.node.get_wallet_rpc(self.default_wallet_name)
        self.mine_to = self.miner.getnewaddress()
        self.generatetoaddress(self.node, COINBASE_MATURITY + 5, self.mine_to)
        # Addresses that belong to nobody.
        self.foreign = {
            "p2tr": encode_segwit_address(VIACOIN_REGTEST_SEGWIT_HRP, 1, bytes.fromhex(H_POINT)),
            "p2wsh": encode_segwit_address(VIACOIN_REGTEST_SEGWIT_HRP, 0, bytes(32)),
            "future witness": encode_segwit_address(VIACOIN_REGTEST_SEGWIT_HRP, 2, bytes(32)),
        }
        self.restore_existing_wallet()

        self.test_new_wallets()
        self.test_address_requests()
        self.test_automatic_change()
        self.test_private_import()
        self.test_public_import()
        self.test_existing_wallet_change()
        self.test_bumped_payment()
        self.test_existing_wallet_can_leave_taproot()
        self.test_encrypting_existing_wallet()
        self.test_descriptor_backup()
        self.test_startup_options()

    def restore_existing_wallet(self):
        """Recreate the 30.2.1 wallet and fund its Taproot receive and change descriptors."""
        dump = Path(__file__).resolve().parent / "data" / "wallet_30_2_1.dump"
        self.stop_node(0)
        tool = self.get_binaries().wallet_argv() + [
            f"-datadir={self.node.datadir_path}", f"-chain={self.chain}",
            "-wallet=existing", f"-dumpfile={dump}", "createfromdump",
        ]
        subprocess.run(tool, check=True, capture_output=True)
        self.start_node(0)
        self.miner = self.node.get_wallet_rpc(self.default_wallet_name)
        self.node.loadwallet("existing")
        self.existing = self.node.get_wallet_rpc("existing")
        descriptors = {d["internal"]: d["desc"] for d in self.taproot_descriptors(self.existing)}
        assert_equal(len(descriptors), 2)
        self.old_receive, self.old_change = (self.node.deriveaddresses(descriptors[i], [0, 0])[0] for i in (False, True))
        self.miner.sendmany("", {self.old_receive: 5, self.old_change: 3})
        self.generatetoaddress(self.node, 1, self.mine_to)

    def taproot_descriptors(self, wallet):
        return [d for d in wallet.listdescriptors()["descriptors"] if d["desc"].startswith(("tr(", "rawtr("))]

    def outputs(self, wallet, txid):
        """Return the output types by address."""
        tx = wallet.gettransaction(txid=txid, verbose=True)["decoded"]
        return {out["scriptPubKey"]["address"]: out["scriptPubKey"]["type"] for out in tx["vout"]}

    def change_type(self, wallet, txid, recipients):
        change = [typ for address, typ in self.outputs(wallet, txid).items() if address not in recipients]
        assert_equal(len(change), 1)
        return change[0]

    def test_new_wallets(self):
        self.log.info("New wallets have no Taproot descriptors")
        self.node.createwallet("fresh")
        self.node.createwallet("born_encrypted", passphrase="pass")
        self.node.createwallet("later_encrypted")
        self.node.get_wallet_rpc("later_encrypted").encryptwallet("pass")
        self.node.createwallet("signer", disable_private_keys=True, external_signer=True)
        for name, count in (("fresh", 6), ("born_encrypted", 6), ("later_encrypted", 12), ("signer", 6)):
            wallet = self.node.get_wallet_rpc(name)
            descriptors = wallet.listdescriptors()["descriptors"]
            assert_equal(len(descriptors), count)
            assert_equal(sum(d["active"] for d in descriptors), 6)
            assert_equal(self.taproot_descriptors(wallet), [])

    def test_address_requests(self):
        self.log.info("New, existing and external signer wallets refuse Taproot addresses, change and descriptors")
        for name in ("fresh", "signer", "existing"):
            wallet = self.node.get_wallet_rpc(name)
            before = wallet.listdescriptors()
            assert_raises_rpc_error(-4, ADDRESS_ERROR, wallet.getnewaddress, address_type="bech32m")
            assert_raises_rpc_error(-4, ADDRESS_ERROR, wallet.getrawchangeaddress, "bech32m")
            assert_raises_rpc_error(-4, DESCRIPTOR_ERROR, wallet.createwalletdescriptor, "bech32m")
            assert_equal(wallet.listdescriptors(), before)
            for address_type in ("legacy", "p2sh-segwit", "bech32"):
                wallet.getnewaddress(address_type=address_type)
                wallet.getrawchangeaddress(address_type)
        raw = self.node.createrawtransaction([], {self.mine_to: 1})
        assert_raises_rpc_error(-4, ADDRESS_ERROR, self.miner.send, {self.mine_to: 1}, change_type="bech32m")
        assert_raises_rpc_error(-4, ADDRESS_ERROR, self.miner.fundrawtransaction, raw, change_type="bech32m")
        assert_raises_rpc_error(-4, ADDRESS_ERROR, self.miner.walletcreatefundedpsbt, [], {self.mine_to: 1}, change_type="bech32m")

    def test_automatic_change(self):
        self.log.info("Automatic change is never Taproot")
        for name, address in self.foreign.items():
            txid = self.miner.sendtoaddress(address, 1)
            self.log.debug(f"payment to {name}")
            assert_equal(self.change_type(self.miner, txid, [address]), SEGWIT)
        for address_type, expected in (("legacy", "pubkeyhash"), ("p2sh-segwit", "scripthash"), ("bech32", SEGWIT)):
            address = self.node.get_wallet_rpc("fresh").getnewaddress(address_type=address_type)
            txid = self.miner.sendtoaddress(address, 1)
            assert_equal(self.change_type(self.miner, txid, [address]), expected)
        self.generatetoaddress(self.node, 1, self.mine_to)

    def test_private_import(self):
        self.log.info("Private Taproot descriptors are imported as inactive, without repeating them")
        self.node.createwallet("imports", blank=True)
        wallet = self.node.get_wallet_rpc("imports")
        key = self.miner.gethdkeys(private=True)[0]["xprv"]
        count = 0
        for descriptor, added in ((f"tr({key}/0/*)", 1), (f"tr({key}/<2;3>/*)", 2), (f"tr({H_POINT},pk({key}/0/*))", 1), (f"rawtr({key}/0/*)", 1)):
            descriptor = descsum_create(descriptor)
            result = wallet.importdescriptors([{"desc": descriptor, "timestamp": "now", "active": True, "range": [0, 7], "next_index": 3}])
            assert_equal(result[0]["success"], True)
            assert_equal(result[0]["warnings"].count(IMPORT_WARNING), 1)
            assert key not in str(result) and descriptor not in str(result)
            count += added
            imported = self.taproot_descriptors(wallet)
            assert_equal(len(imported), count)
            assert_equal({(d["active"], tuple(d["range"]), d["next_index"]) for d in imported}, {(False, (0, 7), 3)})
        assert_raises_rpc_error(-4, ADDRESS_ERROR, wallet.getnewaddress, address_type="bech32m")
        assert_raises_rpc_error(-4, "no available keys", wallet.getnewaddress)

        self.log.info("Inactive imports and other types get no such warning")
        for name, active in (("tr", False), ("wpkh", True)):
            result = wallet.importdescriptors([{"desc": descsum_create(f"{name}({key}/9/*)"), "timestamp": "now", "active": active, "range": [0, 7]}])
            assert_equal(result, [{"success": True}])
        self.log.info("A failed import does not claim success")
        result = wallet.importdescriptors([{"desc": descsum_create(f"tr({key}/9/0)"), "timestamp": "now", "active": True}])
        assert_equal(result, [{"success": False, "error": {"code": -8, "message": "Active descriptors must be ranged"}}])

    def test_descriptor_backup(self):
        self.log.info("A descriptor backup of an existing wallet restores its Taproot coins")
        backup = self.existing.listdescriptors(True)["descriptors"]
        assert_equal([d["active"] for d in backup if d["desc"].startswith("tr(")], [True, True])
        self.node.createwallet("restored", blank=True)
        wallet = self.node.get_wallet_rpc("restored")
        result = wallet.importdescriptors(backup)
        assert_equal([r["success"] for r in result], [True] * 8)
        assert_equal(sum(r.get("warnings") == [IMPORT_WARNING] for r in result), 2)
        assert_equal(wallet.getbalance(), self.existing.getbalance())
        assert_equal(len(wallet.listunspent()), len(self.existing.listunspent()))
        assert_equal({d["active"] for d in self.taproot_descriptors(wallet)}, {False})
        original = {d["desc"]: (d["range"], d["next_index"]) for d in self.taproot_descriptors(self.existing)}
        assert_equal({d["desc"]: (d["range"], d["next_index"]) for d in self.taproot_descriptors(wallet)}, original)
        coins = [{"txid": c["txid"], "vout": c["vout"]} for c in wallet.listunspent() if c["desc"].startswith("tr(")]
        assert coins
        txid = wallet.sendall([self.existing.getnewaddress()], inputs=coins)["txid"]
        self.generatetoaddress(self.node, 1, self.mine_to)
        assert_equal(wallet.gettransaction(txid)["confirmations"], 1)
        assert_equal([c for c in wallet.listunspent() if c["desc"].startswith("tr(")], [])

        self.log.info("Importing it again into the existing wallet makes its Taproot descriptors inactive")
        balance = self.existing.getbalance()
        self.existing.importdescriptors([d for d in backup if d["desc"].startswith("tr(")])
        assert_equal([d["active"] for d in self.taproot_descriptors(self.existing)], [False, False])
        assert_equal(self.existing.getbalance(), balance)

    def test_public_import(self):
        self.log.info("Watch-only wallets can track Taproot addresses but not hand them out")
        self.node.createwallet("watch", disable_private_keys=True, blank=True)
        wallet = self.node.get_wallet_rpc("watch")
        descriptor = next(d["desc"] for d in self.taproot_descriptors(self.existing) if not d["internal"])
        result = wallet.importdescriptors([{"desc": descriptor, "timestamp": 0, "active": True, "range": [0, 5]}])
        assert_equal(result[0]["success"], True)
        assert_equal(wallet.getbalance(), 5)
        assert_raises_rpc_error(-4, ADDRESS_ERROR, wallet.getnewaddress, address_type="bech32m")

    def test_existing_wallet_change(self):
        self.log.info("Existing wallets keep their Taproot balance and get other change")
        assert_equal(self.existing.getbalance(), 8)
        assert_equal(len(self.taproot_descriptors(self.existing)), 2)
        assert_equal(self.existing.getaddressinfo(self.old_receive)["ismine"], True)
        assert_equal(self.existing.getaddressinfo(self.old_change)["ischange"], True)
        for address in self.foreign.values():
            txid = self.existing.sendtoaddress(address, 0.5)
            assert_equal(self.change_type(self.existing, txid, [address]), SEGWIT)
        self.generatetoaddress(self.node, 1, self.mine_to)

    def test_bumped_payment(self):
        # An explicit change address leaves the same payment that 30.2.1 could make by itself.
        # Every case spends the change of the one before it.
        self.miner.sendtoaddress(self.old_receive, 10)
        self.generatetoaddress(self.node, 1, self.mine_to)

        self.log.info("Bumping an earlier payment replaces its Taproot change")
        txid = self.existing.send({self.mine_to: 0.5}, change_address=self.old_change)["txid"]
        assert_equal(self.change_type(self.existing, txid, [self.mine_to]), TAPROOT)
        psbt = self.node.decodepsbt(self.existing.psbtbumpfee(txid)["psbt"])
        assert TAPROOT not in [out["scriptPubKey"]["type"] for out in psbt["tx"]["vout"]]
        self.check_bump(txid, {self.mine_to}, SEGWIT)

        self.log.info("The same applies to several inputs, and to a bump that needs another input")
        for _ in range(4):
            self.miner.sendtoaddress(self.old_receive, 1)
        self.generatetoaddress(self.node, 1, self.mine_to)
        coins = [{"txid": c["txid"], "vout": c["vout"]} for c in self.existing.listunspent() if c["amount"] == 1]
        assert_equal(len(coins), 4)
        txid = self.existing.send({self.mine_to: 2.5}, inputs=coins[:3], change_address=self.old_change)["txid"]
        assert_equal(self.check_bump(txid, {self.mine_to}, SEGWIT), 3)
        # Change of about 0.0004 VIA cannot pay for the higher fee rate.
        txid = self.existing.send({self.mine_to: 0.9993}, inputs=coins[3:], change_address=self.old_change, fee_rate=200)["txid"]
        assert_equal(self.change_type(self.existing, txid, [self.mine_to]), TAPROOT)
        assert self.check_bump(txid, {self.mine_to}, SEGWIT, fee_rate=1200) > 1

        self.log.info("A chosen fee rate counts the smaller change output")
        tx = self.existing.send({self.mine_to: 0.5}, change_address=self.old_change)["txid"]
        fee_rate = self.node.getmempoolentry(tx)["fees"]["base"] * COIN / self.node.getmempoolentry(tx)["vsize"]
        assert_raises_rpc_error(-8, "Insufficient total fee", self.existing.bumpfee, tx, fee_rate=int(fee_rate) + 6)
        self.check_bump(tx, {self.mine_to}, SEGWIT, fee_rate=int(fee_rate) + 40)

        self.log.info("The same applies when change is the only output")
        txid = self.existing.sendall([self.old_change])["txid"]
        assert_equal(self.outputs(self.existing, txid), {self.old_change: TAPROOT})
        self.check_bump(txid, set(), SEGWIT)

        self.log.info("original_change_index is never redirected")
        txid = self.existing.send({self.mine_to: 0.5}, change_address=self.old_change)["txid"]
        index = list(self.outputs(self.existing, txid)).index(self.old_change)
        for bump in (self.existing.bumpfee, self.existing.psbtbumpfee):
            assert_raises_rpc_error(-4, BUMP_ERROR, bump, txid, original_change_index=index)
        self.check_bump(txid, {self.mine_to}, SEGWIT)
        foreign = self.foreign["p2tr"]
        txid = self.existing.send({self.mine_to: 0.5}, change_address=foreign)["txid"]
        index = list(self.outputs(self.existing, txid)).index(foreign)
        self.check_bump(txid, {self.mine_to}, TAPROOT, original_change_index=index)

        self.log.info("Outputs from the caller stay as they are")
        self.miner.sendtoaddress(self.existing.getnewaddress(), 5)
        self.generatetoaddress(self.node, 1, self.mine_to)
        txid = self.existing.send({self.mine_to: 0.5}, change_address=self.old_change)["txid"]
        bumped = self.existing.bumpfee(txid, outputs=[{self.old_change: 1}])["txid"]
        assert_equal(self.outputs(self.existing, bumped)[self.old_change], TAPROOT)
        self.generatetoaddress(self.node, 1, self.mine_to)

    def check_bump(self, txid, recipients, change_type, **options):
        """Bump a payment, check that the node and the wallet replaced it, and return the number of inputs."""
        assert_equal(self.node.getrawmempool(), [txid])
        assert "replaced_by_txid" not in self.existing.gettransaction(txid)
        bumped = self.existing.bumpfee(txid, **options)["txid"]
        assert_equal(self.node.getrawmempool(), [bumped])
        assert_equal(self.existing.gettransaction(txid)["replaced_by_txid"], bumped)
        outputs = self.outputs(self.existing, bumped)
        assert recipients <= outputs.keys()
        # Without a recipient, the original fee can come back as a second change output.
        assert_equal({typ for address, typ in outputs.items() if address not in recipients}, {change_type})
        self.generatetoaddress(self.node, 1, self.mine_to)
        tx = self.existing.gettransaction(bumped, verbose=True)
        assert_equal(tx["confirmations"], 1)
        return len(tx["decoded"]["vin"])

    def test_existing_wallet_can_leave_taproot(self):
        self.log.info("Coins on Taproot addresses can move to a native SegWit address")
        self.miner.sendmany("", {self.old_receive: 4, self.old_change: 1, self.existing.getnewaddress(): 2})
        self.generatetoaddress(self.node, 1, self.mine_to)
        coins = [c for c in self.existing.listunspent() if c["desc"].startswith("tr(")]
        assert sum(c["amount"] for c in coins) >= 5
        others = sum(c["amount"] for c in self.existing.listunspent() if not c["desc"].startswith("tr("))
        assert others >= 2
        address = self.existing.getnewaddress()
        inputs = [{"txid": c["txid"], "vout": c["vout"]} for c in coins]
        txid = self.existing.sendall([address], inputs=inputs)["txid"]
        assert_equal(self.outputs(self.existing, txid), {address: SEGWIT})
        self.generatetoaddress(self.node, 1, self.mine_to)
        assert_equal(self.existing.gettransaction(txid)["confirmations"], 1)
        assert_equal([c for c in self.existing.listunspent() if c["desc"].startswith("tr(")], [])
        assert self.existing.getbalance() > others + 4

    def test_encrypting_existing_wallet(self):
        self.log.info("Encrypting an existing wallet leaves its Taproot descriptors inactive, with one active key")
        copy = self.node.datadir_path / "existing_copy.dat"
        self.miner.sendmany("", {self.old_receive: 1, self.old_change: 1})
        self.generatetoaddress(self.node, 1, self.mine_to)
        self.existing.backupwallet(copy)
        self.node.restorewallet("encrypted_copy", copy)
        wallet = self.node.get_wallet_rpc("encrypted_copy")
        before = {d["desc"] for d in self.taproot_descriptors(wallet)}
        balance = wallet.getbalance()
        assert_equal([d["active"] for d in self.taproot_descriptors(wallet)], [True, True])
        wallet.encryptwallet("pass")
        for reload in (False, True):
            if reload:
                wallet.unloadwallet()
                self.node.loadwallet("encrypted_copy")
            assert_equal({d["desc"] for d in self.taproot_descriptors(wallet)}, before)
            assert_equal([d["active"] for d in self.taproot_descriptors(wallet)], [False, False])
            assert_equal(sum(d["active"] for d in wallet.listdescriptors()["descriptors"]), 6)
            assert_equal(len(wallet.gethdkeys(active_only=True)), 1)
            assert_equal(wallet.getbalance(), balance)
        wallet.walletpassphrase("pass", 600)
        assert_raises_rpc_error(-4, "Descriptor already exists", wallet.createwalletdescriptor, "bech32")
        assert_raises_rpc_error(-4, ADDRESS_ERROR, wallet.getnewaddress, address_type="bech32m")
        txid = wallet.sendall([self.mine_to])["txid"]
        self.generatetoaddress(self.node, 1, self.mine_to)
        assert_equal(wallet.gettransaction(txid)["confirmations"], 1)
        assert_equal(wallet.getbalance(), 0)
        # The original wallet still needs coins for the next check.
        self.miner.sendmany("", {self.old_receive: 2, self.old_change: 1, self.existing.getnewaddress(): 1})
        self.generatetoaddress(self.node, 1, self.mine_to)

    def test_startup_options(self):
        self.log.info("Startup options cannot select Taproot")
        self.stop_node(0)
        for option in ("-addresstype", "-changetype"):
            self.node.assert_start_raises_init_error([f"{option}=bech32m"], f"Error: {option}=bech32m requires Taproot activation")


if __name__ == "__main__":
    WalletTaprootInactiveTest(__file__).main()
