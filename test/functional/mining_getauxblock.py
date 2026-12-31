#!/usr/bin/env python3
# Copyright (c) 2026 The Viacoin developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Check getauxblock payout selection and spending across the real regtest activation."""

import time
from decimal import Decimal

from p2p_viacoin_padded_proof import make_proof as make_proof_bytes
from test_framework.address import byte_to_base58
from test_framework.blocktools import COINBASE_MATURITY
from test_framework.segwit_addr import encode_segwit_address
from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal, assert_raises_rpc_error
from test_framework.wallet import MiniWallet


def make_proof(child_hash):
    return make_proof_bytes(child_hash).hex()


class AuxMiningTest(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 1
        self.setup_clean_chain = True
        self.wallet_names = []

    def add_options(self, parser):
        parser.add_argument("--activation", action="store_true", help="Mine to the regtest merged-mining boundary")

    def skip_test_if_missing_module(self):
        if self.options.activation:
            self.skip_if_no_wallet()

    def run_test(self):
        node = self.nodes[0]
        if not self.options.activation:
            assert_raises_rpc_error(-8, "Set -auxminingaddr", node.getauxblock)
            assert_raises_rpc_error(-8, "Supply both", node.getauxblock, "00" * 32)
            for address in [
                "invalid",
                byte_to_base58(bytes(20), 111),
                byte_to_base58(bytes([1]) * 20, 71),
                encode_segwit_address("rvia", 1, bytes([1]) * 32),
                encode_segwit_address("rvia", 1, bytes.fromhex("4e73")),
                encode_segwit_address("rvia", 2, bytes([1]) * 32),
            ]:
                self.restart_node(0, [f"-auxminingaddr={address}"])
                assert_raises_rpc_error(-5, "Invalid or unsupported", node.getauxblock)
            witness = encode_segwit_address("rvia", 0, bytes([1]) * 20)
            self.restart_node(0, ["-testactivationheight=segwit@1000", f"-auxminingaddr={witness}"])
            assert_raises_rpc_error(-5, "Invalid or unsupported", node.getauxblock)
            for address in [
                byte_to_base58(bytes([1]) * 20, 111),
                byte_to_base58(bytes([1]) * 20, 196),
                witness,
                encode_segwit_address("rvia", 0, bytes([1]) * 32),
            ]:
                self.restart_node(0, [f"-auxminingaddr={address}"])
                assert_raises_rpc_error(-1, "Merged mining is not active", node.getauxblock)
            return

        node.createwallet("payout", load_on_startup=False)
        address = node.getnewaddress(address_type="bech32")
        script = node.getaddressinfo(address)["scriptPubKey"]
        node.unloadwallet("payout")
        self.restart_node(0, ["-checkblockindex=0", f"-auxminingaddr={address}"])
        assert_equal(node.listwallets(), [])
        node.setmocktime(1600000000)
        funding = MiniWallet(node)
        self.generate(funding, 1)
        # Regtest activates merged mining at 452608, long after the subsidy reaches zero.
        # Keep a spendable early coinbase and use unspendable outputs for the intervening blocks.
        while (height := node.getblockcount()) < 452606:
            node.setmocktime(1600000000 + height)
            self.generatetodescriptor(node, min(2000, 452606 - height), "raw(6a)", sync_fun=self.no_op)
        assert_raises_rpc_error(-1, "Merged mining is not active", node.getauxblock)
        now = int(time.time())
        node.setmocktime(now)
        self.generate(node, 1)
        fee = Decimal("0.01")
        payment = funding.send_self_transfer(from_node=node, fee=fee)
        work = node.getauxblock()
        assert_equal(work["chainid"], 0x56)
        assert_equal(work["target"], (0x7fffff << 232).to_bytes(32, "little").hex())
        assert_equal(node.getauxblock(), work)
        child = work["hash"]
        proof = make_proof(child)
        assert_raises_rpc_error(-22, "AuxPoW decode failed", node.getauxblock, child, proof[:-2])
        assert_raises_rpc_error(-22, "Trailing data", node.getauxblock, child, proof + "00")
        assert_equal(node.getauxblock(child, make_proof("11" * 32)), "high-hash")

        node.setmocktime(now + 21)
        newer = node.getauxblock()
        assert newer["hash"] != child
        assert_equal(node.getauxblock(child, proof), None)
        assert_equal(node.getbestblockhash(), child)
        assert_equal(node.getauxblock(child, proof), "duplicate")
        assert_equal(node.getauxblock(newer["hash"], make_proof(newer["hash"])), "stale-work")
        assert_equal(node.getblockheader(child, False)[160:], proof)
        block = node.getblock(child, 2)
        assert_equal(block["height"], 452608)
        assert_equal(block["tx"][1]["txid"], payment["txid"])
        coinbase = block["tx"][0]
        assert_equal(coinbase["vout"][0]["scriptPubKey"]["hex"], script)
        assert_equal(coinbase["vout"][0]["value"], fee)

        node.loadwallet("payout")
        spend = node.createrawtransaction([{"txid": coinbase["txid"], "vout": 0}], {address: fee - Decimal("0.001")})
        signed = node.signrawtransactionwithwallet(spend)
        assert signed["complete"]
        self.generate(node, COINBASE_MATURITY - 2)
        assert_raises_rpc_error(-26, "bad-txns-premature-spend-of-coinbase", node.sendrawtransaction, signed["hex"])
        self.generate(node, 1)
        # At maturity the signature determines admission.
        assert not node.testmempoolaccept([spend])[0]["allowed"]
        assert node.testmempoolaccept([signed["hex"]])[0]["allowed"]
        txid = node.sendrawtransaction(signed["hex"])
        block_hash = self.generate(node, 1)[0]
        assert txid in node.getblock(block_hash)["tx"]


if __name__ == "__main__":
    AuxMiningTest(__file__).main()
