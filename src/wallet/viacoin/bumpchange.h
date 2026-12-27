// Copyright (c) 2026 The Viacoin developers
// Distributed under the MIT software license, see the accompanying
// file COPYING or https://opensource.org/license/mit/.

#ifndef BITCOIN_WALLET_VIACOIN_BUMPCHANGE_H
#define BITCOIN_WALLET_VIACOIN_BUMPCHANGE_H

#include <addresstype.h>
#include <primitives/transaction.h>
#include <script/script.h>
#include <serialize.h>
#include <sync.h>
#include <util/result.h>
#include <util/translation.h>
#include <wallet/viacoin/taproot.h>
#include <wallet/wallet.h>

#include <cstdint>
#include <variant>
#include <vector>

namespace wallet {
//! Replace Taproot change of the payment that a fee bump replaces, also in the outputs used to calculate the fee.
//! Return how many bytes the new change output is smaller.
inline util::Result<int64_t> PrepareBumpChange(CWallet& wallet, CTxDestination& change, std::vector<CTxOut>& txouts, const std::vector<CRecipient>& recipients, bool indexed)
    EXCLUSIVE_LOCKS_REQUIRED(wallet.cs_wallet)
{
    if (!std::holds_alternative<WitnessV1Taproot>(change) || WalletTaprootEnabled(&wallet)) return 0;

    // An explicit index selects a particular script, which may belong to another recipient.
    if (indexed) {
        if (wallet.IsMine(change)) {
            return util::Error{_("Cannot reuse wallet Taproot change when Taproot is not active. Omit original_change_index to let the wallet select change automatically.")};
        }
        return 0;
    }

    const auto new_change = wallet.GetNewChangeDestination(wallet.TransactionChangeType(wallet.m_default_change_type, recipients));
    if (!new_change) return util::Error{util::ErrorString(new_change)};

    const auto old_size = GetSerializeSize(txouts);
    const CScript old_script{GetScriptForDestination(change)};
    for (CTxOut& txout : txouts) {
        if (txout.scriptPubKey == old_script) txout.scriptPubKey = GetScriptForDestination(*new_change);
    }
    change = *new_change;
    return static_cast<int64_t>(old_size) - static_cast<int64_t>(GetSerializeSize(txouts));
}
} // namespace wallet

#endif // BITCOIN_WALLET_VIACOIN_BUMPCHANGE_H
