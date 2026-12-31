#!/usr/bin/env python3
# Copyright (c) The Viacoin Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Check that a block with an oversized merged-mining proof does not block the honest copy.

Anyone relaying a merged-mined block can enlarge the witness of the parent coinbase.
Neither block hash changes, so a node must refuse that copy without marking the header invalid.
"""

import os
import shutil
import time

from test_framework.blocktools import create_block, create_coinbase
from test_framework.messages import (
    CBlockHeader,
    CTxInWitness,
    MAX_BLOCK_WEIGHT,
    WITNESS_SCALE_FACTOR,
    hash256,
    ser_compact_size,
)
from test_framework.p2p import P2PInterface
from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal, p2p_port

ACTIVATION = 452608
HEADER_SIZE = 80
# Viacoin chain ID 0x56 and the merged-mining flag
AUXPOW_VERSION = 0x56 << 16 | 1 << 8 | 4


class RawMessage:
    def __init__(self, msgtype, data):
        self.msgtype = msgtype
        self.data = data

    def serialize(self):
        return self.data


def make_proof(child_hash, padding=0):
    coinbase = create_coinbase(1)
    coinbase.vin[0].scriptSig = bytes.fromhex("fabe6d6d" + child_hash + "0100000000000000")
    parent = create_block(hashprev=1, coinbase=coinbase, version=1)
    parent.solve()
    if padding:
        coinbase.wit.vtxinwit = [CTxInWitness()]
        coinbase.wit.vtxinwit[0].scriptWitness.stack = [bytes(padding)]
    return coinbase.serialize() + bytes(32) + bytes(10) + CBlockHeader(parent).serialize()


class PaddedProofTest(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 2
        self.setup_clean_chain = True
        self.extra_args = [["-checkblockindex=0"]] * 2

    def add_options(self, parser):
        parser.add_argument("--chain-cache", help="Directory that keeps the premined chain between runs")
        parser.add_argument("--expect-bug", action="store_true", help="Expect the behavior of a node without the fix")

    def setup_network(self):
        self.add_nodes(self.num_nodes, self.extra_args)
        cache = self.options.chain_cache
        if cache and os.path.isdir(cache):
            for node in self.nodes:
                shutil.copytree(cache, node.chain_path, dirs_exist_ok=True)
        self.start_node(0)
        node = self.nodes[0]
        # Regtest activates merged mining at height 452608.
        node.setmocktime(1600000000 + node.getblockcount())
        while (height := node.getblockcount()) < ACTIVATION - 2:
            node.setmocktime(1600000000 + height)
            self.generatetodescriptor(node, min(2000, ACTIVATION - 2 - height), "raw(6a)", sync_fun=self.no_op)
        self.stop_node(0)
        if cache and not os.path.isdir(cache):
            shutil.copytree(node.chain_path, cache)
        for name in ["blocks", "chainstate"]:
            target = self.nodes[1].chain_path / name
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(node.chain_path / name, target)
        self.start_nodes()

    def run_test(self):
        miner, victim = self.nodes
        now = int(time.time())
        for node in self.nodes:
            node.setmocktime(now)
        self.connect_nodes(0, 1)
        parent = self.generatetodescriptor(miner, 1, "raw(6a)")[0]
        self.disconnect_nodes(0, 1)
        self.log.info("Both nodes are at height %d", victim.getblockcount())

        miner.setmocktime(now + 1)
        child = self.submit_honest_block(miner)
        honest = bytes.fromhex(miner.getblock(child, 0))
        proof = make_proof(child)
        assert honest[HEADER_SIZE:].startswith(proof)

        self.log.info("A peer sends the header with an honest proof, then the block with an oversized proof")
        peer = victim.add_p2p_connection(P2PInterface())
        peer.send_and_ping(RawMessage(b"headers", ser_compact_size(1) + honest[:HEADER_SIZE] + proof + b"\x00"))
        assert_equal(victim.getblockheader(child)["confirmations"], -1)
        # Fill the size without the block's own witnesses up to its limit, so that only the total weight is over it.
        # The padding adds a two-byte witness marker, an item count and a three-byte length.
        padding = MAX_BLOCK_WEIGHT // WITNESS_SCALE_FACTOR - miner.getblock(child)["strippedsize"] - 6
        padded = honest[:HEADER_SIZE] + make_proof(child, padding) + honest[HEADER_SIZE + len(proof):]
        with victim.assert_debug_log(["bad-blk-weight"]):
            peer.send_without_ping(RawMessage(b"block", padded))
            peer.wait_for_disconnect()
        assert_equal(victim.getbestblockhash(), parent)
        status = {tip["hash"]: tip["status"] for tip in victim.getchaintips()}[child]
        self.log.info("After the oversized copy the header is: %s", status)
        assert_equal(status, "invalid" if self.options.expect_bug else "headers-only")

        self.log.info("Connect the node that has the honest block and mine one more block on it")
        if self.options.expect_bug:
            miner.setmocktime(now + 2)
            self.generatetodescriptor(miner, 1, "raw(6a)", sync_fun=self.no_op)
            with victim.assert_debug_log([f"block {child} is marked invalid"], timeout=60):
                victim.addnode(f"127.0.0.1:{p2p_port(0)}", "onetry")
            assert_equal(victim.getbestblockhash(), parent)
            self.log.info("The victim is still at height %d, the miner at %d", victim.getblockcount(), miner.getblockcount())
            return
        self.connect_nodes(0, 1)
        self.sync_blocks()
        assert_equal(victim.getbestblockhash(), child)
        miner.setmocktime(now + 2)
        self.generatetodescriptor(miner, 1, "raw(6a)")
        self.log.info("Both nodes are at height %d", victim.getblockcount())

    def submit_honest_block(self, node):
        # Build the block from generateblock because getauxblock differs between Viacoin 30 and 32.
        block = bytes.fromhex(self.generateblock(node, "raw(6a)", [], submit=False, sync_fun=self.no_op)["hex"])
        header = AUXPOW_VERSION.to_bytes(4, "little") + block[4:HEADER_SIZE]
        child = hash256(header)[::-1].hex()
        proof = make_proof(child)
        assert_equal(node.submitblock((header + proof + block[HEADER_SIZE:]).hex()), None)
        assert_equal(node.getbestblockhash(), child)
        return child


if __name__ == "__main__":
    PaddedProofTest(__file__).main()
