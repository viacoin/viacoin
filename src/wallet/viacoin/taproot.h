// Copyright (c) 2026 The Viacoin developers
// Distributed under the MIT software license, see the accompanying
// file COPYING or https://opensource.org/license/mit/.

#ifndef BITCOIN_WALLET_VIACOIN_TAPROOT_H
#define BITCOIN_WALLET_VIACOIN_TAPROOT_H

#include <outputtype.h>
#include <util/string.h>
#include <util/translation.h>

#include <string>
#include <vector>

namespace wallet {
class CWallet;

// Taproot is not active on Viacoin.
// Startup options and help have no wallet, and the standalone wallet tool has no chain.
inline bool WalletTaprootEnabled(const CWallet* /*wallet*/)
{
    return false;
}

inline bool WalletOutputTypeEnabled(const CWallet* wallet, OutputType type)
{
    return type != OutputType::BECH32M || WalletTaprootEnabled(wallet);
}

inline bilingual_str TaprootAddressError()
{
    return _("Cannot create bech32m addresses when Taproot is not active");
}

inline std::string FormatWalletOutputTypes()
{
    std::vector<std::string> types;
    for (OutputType type : OUTPUT_TYPES) {
        if (WalletOutputTypeEnabled(nullptr, type)) types.push_back("\"" + FormatOutputType(type) + "\"");
    }
    return util::Join(types, ", ");
}
} // namespace wallet

#endif // BITCOIN_WALLET_VIACOIN_TAPROOT_H
