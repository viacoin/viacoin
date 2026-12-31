// Copyright (c) 2026 The Viacoin developers
// Distributed under the MIT software license, see the accompanying
// file COPYING or https://opensource.org/license/mit/.

#include <auxpow/auxpow.h>
#include <auxpow/check.h>
#include <auxpow/consensus.h>
#include <blockencodings.h>
#include <chain.h>
#include <chainparams.h>
#include <crypto/common.h>
#include <hash.h>
#include <primitives/block.h>
#include <script/script.h>
#include <streams.h>
#include <test/util/setup_common.h>

#include <consensus/consensus.h>
#include <consensus/merkle.h>
#include <consensus/validation.h>
#include <node/blockstorage.h>
#include <pow.h>
#include <test/util/mining.h>
#include <validation.h>

#include <boost/test/unit_test.hpp>

#include <span>

BOOST_FIXTURE_TEST_SUITE(auxpow_tests, BasicTestingSetup)

namespace {
CBlockHeader MakeBaseAuxpowHeader()
{
    CBlockHeader header;
    header.nVersion = AuxPow::BLOCK_VERSION_DEFAULT |
        AuxPow::BLOCK_VERSION_AUXPOW |
        (AuxPow::CHAIN_ID * AuxPow::BLOCK_VERSION_CHAIN_START);
    header.hashPrevBlock = uint256{1};
    header.hashMerkleRoot = uint256{2};
    header.nTime = 1234567890;
    header.nBits = 0x1f00ffff;
    header.nNonce = 42;
    return header;
}

std::shared_ptr<CAuxPow> MakeAuxpowPayload(uint32_t parent_nonce)
{
    auto auxpow = std::make_shared<CAuxPow>();
    CMutableTransaction tx;
    tx.version = 2;
    tx.vin.resize(1);
    tx.vout.resize(1);
    auxpow->tx = MakeTransactionRef(tx);
    auxpow->nIndex = 0;
    auxpow->vMerkleBranch = {uint256{3}};
    auxpow->vChainMerkleBranch = {uint256{4}};
    auxpow->nChainIndex = 0;
    auxpow->parentBlockHeader.nVersion = 7;
    auxpow->parentBlockHeader.hashPrevBlock = uint256{5};
    auxpow->parentBlockHeader.hashMerkleRoot = uint256{6};
    auxpow->parentBlockHeader.nTime = 1234567999;
    auxpow->parentBlockHeader.nBits = 0x1f00aaaa;
    auxpow->parentBlockHeader.nNonce = parent_nonce;
    return auxpow;
}

std::vector<unsigned char> SerializeUint32(uint32_t value)
{
    std::array<unsigned char, 4> bytes;
    WriteLE32(bytes.data(), value);
    return {bytes.begin(), bytes.end()};
}

std::shared_ptr<CAuxPow> MakeValidAuxpow(const uint256& aux_block_hash, unsigned int chain_id, uint32_t nonce = 7)
{
    auto auxpow = std::make_shared<CAuxPow>();
    auxpow->nIndex = 0;
    auxpow->vMerkleBranch.clear();
    auxpow->vChainMerkleBranch.clear();

    uint32_t slot = nonce;
    slot = static_cast<uint32_t>(static_cast<uint64_t>(slot) * 1103515245ULL + 12345ULL);
    slot = static_cast<uint32_t>(static_cast<uint64_t>(slot) + chain_id);
    slot = static_cast<uint32_t>(static_cast<uint64_t>(slot) * 1103515245ULL + 12345ULL);
    auxpow->nChainIndex = slot % 1;
    auxpow->parentBlockHeader.nVersion = 1;
    auxpow->parentBlockHeader.hashPrevBlock = uint256{21};
    auxpow->parentBlockHeader.nTime = 1234568000;
    auxpow->parentBlockHeader.nBits = 0x1f00ffff;
    auxpow->parentBlockHeader.nNonce = nonce;

    CMutableTransaction tx;
    tx.version = 2;
    tx.vin.resize(1);
    tx.vout.resize(1);

    std::vector<unsigned char> root_bytes(aux_block_hash.begin(), aux_block_hash.end());
    std::reverse(root_bytes.begin(), root_bytes.end());

    std::vector<unsigned char> payload{0xfa, 0xbe, 'm', 'm'};
    payload.insert(payload.end(), root_bytes.begin(), root_bytes.end());
    const auto tree_size = SerializeUint32(1);
    payload.insert(payload.end(), tree_size.begin(), tree_size.end());
    const auto nonce_bytes = SerializeUint32(nonce);
    payload.insert(payload.end(), nonce_bytes.begin(), nonce_bytes.end());

    tx.vin[0].scriptSig = CScript() << payload;

    auxpow->tx = MakeTransactionRef(tx);
    auxpow->parentBlockHeader.hashMerkleRoot = auxpow->tx->GetHash().ToUint256();
    return auxpow;
}
} // namespace

BOOST_AUTO_TEST_CASE(block_header_reports_auxpow_bit_and_chain_id)
{
    CBlockHeader header = MakeBaseAuxpowHeader();

    BOOST_CHECK(header.IsAuxPow());
    BOOST_CHECK_EQUAL(header.GetChainID(), AuxPow::CHAIN_ID);
}

BOOST_AUTO_TEST_CASE(block_header_hash_excludes_auxpow_payload_but_serialization_keeps_it)
{
    CBlockHeader header_one = MakeBaseAuxpowHeader();
    header_one.SetAuxPow(new CAuxPow(*MakeAuxpowPayload(1)));

    CBlockHeader header_two = MakeBaseAuxpowHeader();
    header_two.SetAuxPow(new CAuxPow(*MakeAuxpowPayload(2)));

    BOOST_CHECK(header_one.IsAuxPow());
    BOOST_CHECK(header_two.IsAuxPow());
    BOOST_CHECK_EQUAL(header_one.GetHash(), header_two.GetHash());

    DataStream stream_one{};
    DataStream stream_two{};
    stream_one << header_one;
    stream_two << header_two;

    BOOST_CHECK(stream_one.size() > 80);
    BOOST_CHECK_EQUAL(stream_one.size(), stream_two.size());
    BOOST_CHECK(std::vector<std::byte>(stream_one.begin(), stream_one.end()) != std::vector<std::byte>(stream_two.begin(), stream_two.end()));
}

BOOST_AUTO_TEST_CASE(auxpow_parent_depth)
{
    CBlockHeader header{MakeBaseAuxpowHeader()};
    CBlockHeader* parent{&header};
    for (unsigned int depth : {0U, 1U, 2U}) {
        BOOST_TEST_CONTEXT("parent depth " << depth) {
            parent->nVersion |= AuxPow::BLOCK_VERSION_AUXPOW;
            parent->auxpow = MakeAuxpowPayload(depth);

            const auto check = [depth](const auto& original, auto&& decoded) {
                DataStream stream;
                stream << original;
                if (depth == 2) {
                    BOOST_CHECK_EXCEPTION(stream >> decoded, std::ios_base::failure, HasReason{"auxpow parent nesting too deep"});
                    return;
                }
                const auto expected = stream.str();
                stream >> decoded;
                BOOST_REQUIRE(stream.empty());
                stream << decoded;
                BOOST_CHECK(stream.str() == expected);
            };

            CBlockHeader decoded;
            check(header, decoded);
            CAuxPow proof;
            check(*header.auxpow, proof);

            CBlock block{header};
            block.vtx = {header.auxpow->tx};
            CBlock decoded_block;
            check(TX_WITH_WITNESS(block), TX_WITH_WITNESS(decoded_block));
            CBlockHeaderAndShortTxIDs decoded_compact;
            check(CBlockHeaderAndShortTxIDs{block, /*nonce=*/42}, decoded_compact);

            // HEADERS reads a separate transaction count after each header.
            DataStream headers;
            headers << TX_WITH_WITNESS(std::vector<CBlock>{CBlock{header}, CBlock{header}});
            BOOST_REQUIRE_EQUAL(ReadCompactSize(headers), 2);
            CBlockHeader entry;
            if (depth == 2) {
                const auto size = headers.size();
                BOOST_REQUIRE_EXCEPTION(headers >> entry, std::ios_base::failure, HasReason{"auxpow parent nesting too deep"});
                BOOST_CHECK_EQUAL(size - headers.size(), GetSerializeSize(header) - GetSerializeSize(*parent->auxpow));
            } else {
                DataStream expected;
                expected << header;
                for (int i = 0; i < 2; ++i) {
                    headers >> entry;
                    BOOST_CHECK_EQUAL(ReadCompactSize(headers), 0);
                    DataStream actual;
                    actual << entry;
                    BOOST_CHECK(actual.str() == expected.str());
                }
                BOOST_CHECK(headers.empty());
            }

            parent = &parent->auxpow->parentBlockHeader;
        }
    }
}

BOOST_AUTO_TEST_CASE(auxpow_deep_parent_nesting)
{
    CBlockHeader header{MakeBaseAuxpowHeader()};
    header.auxpow = std::make_shared<CAuxPow>();
    DataStream single;
    single << header;
    const auto parent_size = GetSerializeSize(header.auxpow->parentBlockHeader);
    // Repeat the prefix without building a recursive object graph in the test.
    const auto prefix = std::span{single}.first(single.size() - parent_size);
    DataStream nested;
    for (int i = 0; i < 30'000; ++i) nested.write(prefix);
    nested << header;

    CBlockHeader decoded;
    const auto size = nested.size();
    BOOST_CHECK_EXCEPTION(nested >> decoded, std::ios_base::failure, HasReason{"auxpow parent nesting too deep"});
    BOOST_CHECK_EQUAL(size - nested.size(), 2 * prefix.size() + parent_size);
}

BOOST_AUTO_TEST_CASE(auxpow_parent_block_hash_uses_parent_pow_hash)
{
    auto auxpow = MakeAuxpowPayload(999);

    BOOST_CHECK_EQUAL(auxpow->GetParentBlockHash(), auxpow->parentBlockHeader.GetPoWHash());
    BOOST_CHECK(auxpow->GetParentBlockHash() != auxpow->parentBlockHeader.GetHash());
}

BOOST_AUTO_TEST_CASE(auxpow_check_merkle_branch_matches_legacy_hash_order)
{
    auto auxpow = MakeAuxpowPayload(123);
    const uint256 leaf{11};
    const std::vector<uint256> branch{uint256{12}, uint256{13}};

    const uint256 left_then_right = Hash(Hash(leaf, branch[0]), branch[1]);
    const uint256 right_then_left = Hash(Hash(branch[0], leaf), branch[1]);
    const uint256 mixed_order = Hash(Hash(leaf, branch[0]), Hash(branch[1]));

    BOOST_CHECK_EQUAL(auxpow->CheckMerkleBranch(leaf, branch, 0), left_then_right);
    BOOST_CHECK_EQUAL(auxpow->CheckMerkleBranch(leaf, branch, 1), right_then_left);
    BOOST_CHECK_EQUAL(auxpow->CheckMerkleBranch(leaf, branch, -1), uint256());
    BOOST_CHECK(auxpow->CheckMerkleBranch(leaf, branch, 0) != mixed_order);
}

BOOST_AUTO_TEST_CASE(check_auxpow_accepts_minimal_valid_auxpow)
{
    const uint256 aux_block_hash{31};
    auto auxpow = MakeValidAuxpow(aux_block_hash, AuxPow::CHAIN_ID);
    const auto params = CreateChainParams(*m_node.args, ChainType::MAIN);

    BOOST_CHECK(CheckAuxpow(auxpow, aux_block_hash, AuxPow::CHAIN_ID, params->GetConsensus()));
}

BOOST_AUTO_TEST_CASE(check_auxpow_rejects_non_generate_coinbase)
{
    const uint256 aux_block_hash{32};
    auto auxpow = MakeValidAuxpow(aux_block_hash, AuxPow::CHAIN_ID);
    const auto params = CreateChainParams(*m_node.args, ChainType::MAIN);
    auxpow->nIndex = 1;

    BOOST_CHECK(!CheckAuxpow(auxpow, aux_block_hash, AuxPow::CHAIN_ID, params->GetConsensus()));
}

BOOST_AUTO_TEST_CASE(block_index_getblockheader_does_not_include_auxpow)
{
    // CBlockIndex no longer stores auxpow in memory.  GetBlockHeader()
    // returns the basic header fields without auxpow data.
    CBlockHeader header = MakeBaseAuxpowHeader();
    header.SetAuxPow(new CAuxPow(*MakeAuxpowPayload(77)));

    CBlockIndex index{header};
    CBlockHeader restored = index.GetBlockHeader();

    BOOST_REQUIRE(restored.IsAuxPow());
    // auxpow is NOT carried through CBlockIndex::GetBlockHeader()
    BOOST_CHECK(!restored.auxpow);
    BOOST_CHECK_EQUAL(restored.nVersion, header.nVersion);
    BOOST_CHECK_EQUAL(restored.hashMerkleRoot, header.hashMerkleRoot);
}

BOOST_AUTO_TEST_CASE(disk_block_index_roundtrip_does_not_include_auxpow)
{
    // CDiskBlockIndex no longer serializes auxpow to the block index
    // database.  The basic header fields survive the roundtrip, but
    // auxpow is not stored.
    CBlockHeader header = MakeBaseAuxpowHeader();
    header.SetAuxPow(new CAuxPow(*MakeAuxpowPayload(91)));

    CBlockIndex index{header};
    CDiskBlockIndex disk_index{&index};

    DataStream stream{};
    stream << disk_index;

    CDiskBlockIndex restored;
    stream >> restored;

    // auxpow is NOT persisted in CDiskBlockIndex (field removed from CBlockIndex).
    // The nVersion still carries the auxpow bit, but the auxpow field no longer exists.
    BOOST_CHECK(restored.IsAuxPow()); // nVersion bit survives
    BOOST_CHECK_EQUAL(restored.nVersion, header.nVersion);
}

// Anyone relaying a block can enlarge the parent's coinbase witness without changing either block hash.
BOOST_FIXTURE_TEST_CASE(viacoin_padded_proof_preserves_header, RegTestingSetup)
{
    auto& chainman{*m_node.chainman};
    const auto& consensus{chainman.GetConsensus()};
    CBlock block{*CreateBlockChain(1, chainman.GetParams()).at(0)};
    {
        LOCK(cs_main);
        chainman.GenerateCoinbaseCommitment(block, chainman.ActiveTip());
    }
    block.hashMerkleRoot = BlockMerkleRoot(block);
    block.nVersion = MakeBaseAuxpowHeader().nVersion;

    // A parent block that commits to this block, mined at the regtest limit.
    CMutableTransaction coinbase;
    coinbase.vin.resize(1);
    coinbase.vout.resize(1);
    const auto hash{block.GetHash()};
    std::vector<unsigned char> commitment{0xfa, 0xbe, 'm', 'm'};
    commitment.insert(commitment.end(), std::make_reverse_iterator(hash.end()), std::make_reverse_iterator(hash.begin()));
    commitment.insert(commitment.end(), {1, 0, 0, 0, 0, 0, 0, 0});
    coinbase.vin[0].scriptSig = CScript() << commitment;
    const auto with_padding{[&](size_t size) {
        auto copy{std::make_shared<CBlock>(block)};
        auto parent{coinbase};
        if (size) parent.vin[0].scriptWitness.stack.emplace_back(size);
        auto proof{std::make_unique<CAuxPow>()};
        proof->tx = MakeTransactionRef(parent);
        proof->parentBlockHeader.nVersion = 1;
        proof->parentBlockHeader.hashMerkleRoot = proof->tx->GetHash().ToUint256();
        while (!CheckProofOfWork(proof->GetParentBlockHash(), block.nBits, consensus)) ++proof->parentBlockHeader.nNonce;
        copy->auxpow = std::move(proof);
        return copy;
    }};
    const auto honest{with_padding(0)};
    BOOST_REQUIRE(CheckBlockProofOfWork(*honest, consensus));

    LOCK(cs_main);
    // Regtest starts merged mining far above genesis, so index the header directly.
    CBlockIndex* entry{chainman.m_blockman.AddToBlockIndex(*honest, chainman.m_best_header)};
    const auto status{entry->nStatus};
    const auto submit{[&](const std::shared_ptr<CBlock>& copy) EXCLUSIVE_LOCKS_REQUIRED(cs_main) {
        BlockValidationState state;
        BOOST_CHECK(copy->GetHash() == hash);
        BOOST_CHECK(CheckBlockProofOfWork(*copy, consensus));
        chainman.AcceptBlock(copy, state, nullptr, /*fRequested=*/true, nullptr, nullptr, /*min_pow_checked=*/true);
        return state;
    }};

    // Room left for the proof before the size without witnesses alone breaks the limit.
    const size_t room{MAX_BLOCK_WEIGHT / WITNESS_SCALE_FACTOR - GetSerializeSize(TX_NO_WITNESS(*honest)) - 10};
    const auto heavy{with_padding(room)};
    BOOST_REQUIRE_LE(GetSerializeSize(TX_NO_WITNESS(*heavy)) * WITNESS_SCALE_FACTOR, MAX_BLOCK_WEIGHT);
    BOOST_REQUIRE_GT(GetBlockWeight(*heavy), MAX_BLOCK_WEIGHT);
    for (const auto& [copy, reason] : {std::pair{heavy, "bad-blk-weight"}, std::pair{with_padding(room + 100), "bad-blk-length"}}) {
        const auto state{submit(copy)};
        BOOST_CHECK_EQUAL(state.GetRejectReason(), reason);
        BOOST_CHECK_EQUAL(entry->nStatus, status);
    }

    BOOST_CHECK(submit(honest).IsValid());
    BOOST_CHECK(entry->nStatus & BLOCK_HAVE_DATA);

}

BOOST_AUTO_TEST_SUITE_END()
