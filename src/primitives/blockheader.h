// Copyright (c) 2009-2010 Satoshi Nakamoto
// Copyright (c) 2009-2026 The Bitcoin Core developers
// Distributed under the MIT software license, see the accompanying
// file COPYING or http://www.opensource.org/licenses/mit-license.php.

#ifndef BITCOIN_PRIMITIVES_BLOCKHEADER_H
#define BITCOIN_PRIMITIVES_BLOCKHEADER_H

#include <auxpow/consensus.h>
#include <serialize.h>
#include <uint256.h>
#include <util/time.h>

#include <cassert>
#include <memory>

class CAuxPow;

class CBlockHeader
{
public:
    int32_t nVersion;
    uint256 hashPrevBlock;
    uint256 hashMerkleRoot;
    uint32_t nTime;
    uint32_t nBits;
    uint32_t nNonce;
    std::shared_ptr<CAuxPow> auxpow;

    CBlockHeader()
    {
        SetNull();
    }

    template <typename Stream>
    // NOLINTNEXTLINE(misc-no-recursion)
    void Serialize(Stream& s) const
    {
        ::SerializeMany(s, nVersion, hashPrevBlock, hashMerkleRoot, nTime, nBits, nNonce);
        if (IsAuxPow()) {
            assert(auxpow);
            ::Serialize(s, *auxpow);
        }
    }

    template <typename Stream>
    void Unserialize(Stream& s)
    {
        Unserialize(s, /*parent_depth=*/0);
    }

    void SetNull()
    {
        nVersion = 0;
        hashPrevBlock.SetNull();
        hashMerkleRoot.SetNull();
        nTime = 0;
        nBits = 0;
        nNonce = 0;
        auxpow.reset();
    }

    bool IsNull() const
    {
        return nBits == 0;
    }

    uint256 GetHash() const;
    uint256 GetPoWHash() const;

    NodeSeconds Time() const
    {
        return NodeSeconds{std::chrono::seconds{nTime}};
    }

    int64_t GetBlockTime() const
    {
        return static_cast<int64_t>(nTime);
    }

    int GetChainID() const
    {
        return nVersion / AuxPow::BLOCK_VERSION_CHAIN_START;
    }

    bool IsAuxPow() const
    {
        return static_cast<bool>(nVersion & AuxPow::BLOCK_VERSION_AUXPOW);
    }

    void SetAuxPow(CAuxPow* pow);

private:
    friend class CAuxPow;

    template <typename Stream>
    void Unserialize(Stream& s, unsigned int parent_depth);
};

#endif // BITCOIN_PRIMITIVES_BLOCKHEADER_H
