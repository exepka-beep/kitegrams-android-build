#!/usr/bin/env python3
"""Send KiteGrams GRAM transfers as internal ledger envelopes on Android.

The Android wallet now has a device-local recovery phrase, so the send flow
reaches wallet.sendTransfer. Stock Telegram still posts a signed TON BOC there,
but telesrv's ledger expects a version-2 JSON envelope instead. This patch
swaps only the regular GRAM transfer payload; TonConnect and NFT deposits keep
their original code paths.

Usage: patch_wallet_ledger_envelope.py <path to forkgram checkout>
"""
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
RELATIVE_PATH = "TMessagesProj/src/main/java/org/telegram/ui/Wallet/GramWallet.java"

MARKER = "KiteGrams: custodial ledger send"

SEND_OLD = '''                    } else {
                        engine.prepareSend(phrase, address, amount, comment, comment_recipient_public_key, relayer_address, onPrepared);
                    }
'''

SEND_NEW = '''                    } else {
                        // KiteGrams: custodial ledger send. telesrv accepts a
                        // version-2 JSON envelope instead of a signed TON BOC.
                        try {
                            TL_wallet.sendTransfer transfer = new TL_wallet.sendTransfer();
                            transfer.user_id = new TLRPC.TL_inputUserEmpty();
                            transfer.random_id = random_id;
                            JSONObject envelope = new JSONObject();
                            envelope.put("version", 2);
                            envelope.put("recipient_address", address);
                            envelope.put("random_id", random_id);
                            envelope.put("amount_nanoton", amount);
                            if (!TextUtils.isEmpty(comment)) {
                                envelope.put("comment", comment);
                            }
                            transfer.data_normal = envelope.toString().getBytes(StandardCharsets.UTF_8);
                            transfer.data_gasless = null;
                            transfer.normalMessageBodyHash = "kitegrams-ledger";
                            onPrepared.run(transfer, null, null);
                        } catch (Exception e) {
                            onPrepared.run(null, null, e.getMessage());
                        }
                    }
'''


def main() -> int:
    if ROOT is None:
        print("usage: patch_wallet_ledger_envelope.py <source-dir>", file=sys.stderr)
        return 2
    path = ROOT / RELATIVE_PATH
    source = path.read_text(encoding="utf-8")
    if MARKER in source:
        print("android ledger envelope patch: already applied")
        return 0
    count = source.count(SEND_OLD)
    if count != 1:
        raise SystemExit(f"regular GRAM send: expected 1 anchor, found {count}")
    path.write_text(source.replace(SEND_OLD, SEND_NEW, 1), encoding="utf-8", newline="\n")
    print(f"android ledger envelope patch: patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
