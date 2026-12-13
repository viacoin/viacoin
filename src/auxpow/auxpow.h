// Copyright (c) 2011 Vince Durham
// Copyright (c) 2014-2026 The Viacoin developers
// Distributed under the MIT/X11 software license, see the accompanying
// file COPYING or https://opensource.org/license/mit/.

#ifndef BITCOIN_AUXPOW_AUXPOW_H
#define BITCOIN_AUXPOW_AUXPOW_H

#include <hash.h>
#include <primitives/blockheader.h>
#include <primitives/transaction.h>
#include <uint256.h>

#include <ios>
#include <vector>

class CAuxPow
{
public:
    CTransactionRef tx{MakeTransactionRef(CMutableTransaction{})};
    uint256 hashBlock;
    std::vector<uint256> vMerkleBranch;
    int nIndex{0};
    std::vector<uint256> vChainMerkleBranch;
    unsigned int nChainIndex{0};
    CBlockHeader parentBlockHeader;

    CAuxPow() = default;

    template <typename Stream>
    CAuxPow(deserialize_type, Stream& s)
    {
        Unserialize(s);
    }

    template <typename Stream>
    // NOLINTNEXTLINE(misc-no-recursion)
    void Serialize(Stream& s) const
    {
        ::SerializeMany(s, TX_WITH_WITNESS(tx), hashBlock, vMerkleBranch, nIndex, vChainMerkleBranch, nChainIndex, parentBlockHeader);
    }

    template <typename Stream>
    void Unserialize(Stream& s)
    {
        Unserialize(s, /*parent_depth=*/0);
    }

    uint256 CheckMerkleBranch(const uint256& hash, const std::vector<uint256>& merkle_branch, int index) const
    {
        if (index == -1) {
            return {};
        }

        uint256 current = hash;
        for (const auto& branch_hash : merkle_branch) {
            current = (index & 1) ? Hash(branch_hash, current) : Hash(current, branch_hash);
            index >>= 1;
        }
        return current;
    }

    uint256 GetParentBlockHash() const
    {
        return parentBlockHeader.GetPoWHash();
    }

private:
    friend class CBlockHeader;

    template <typename Stream>
    // NOLINTNEXTLINE(misc-no-recursion)
    void Unserialize(Stream& s, unsigned int parent_depth)
    {
        ::UnserializeMany(s, TX_WITH_WITNESS(tx), hashBlock, vMerkleBranch, nIndex, vChainMerkleBranch, nChainIndex);
        parentBlockHeader.Unserialize(s, parent_depth + 1);
    }
};

template <typename Stream>
// NOLINTNEXTLINE(misc-no-recursion)
void CBlockHeader::Unserialize(Stream& s, unsigned int parent_depth)
{
    ::UnserializeMany(s, nVersion, hashPrevBlock, hashMerkleRoot, nTime, nBits, nNonce);
    if (!IsAuxPow()) {
        auxpow.reset();
        return;
    }
    if (parent_depth > AuxPow::MAX_AUXPOW_PARENT_DEPTH) {
        throw std::ios_base::failure("auxpow parent nesting too deep");
    }
    auxpow = std::make_shared<CAuxPow>();
    auxpow->Unserialize(s, parent_depth);
}

inline void CBlockHeader::SetAuxPow(CAuxPow* pow)
{
    if (pow != nullptr) {
        nVersion |= AuxPow::BLOCK_VERSION_AUXPOW;
    } else {
        nVersion &= ~AuxPow::BLOCK_VERSION_AUXPOW;
    }
    auxpow.reset(pow);
}

#endif // BITCOIN_AUXPOW_AUXPOW_H
