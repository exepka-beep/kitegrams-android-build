#!/usr/bin/env python3
"""KiteGrams: let a custodial wallet send without a server-side phrase export.

The fork's wallet is created by the server (telesrv holds the sealed key), so
there is no recovery phrase the server could export: `wallet.exportSecretPhrase`
can only answer WALLET_BACKUP_NOT_ENABLED, and the send flow then stops with
"Неизвестная ошибка". Telegram's own flow assumes the client generated the
phrase, so it has one locally; ours never did.

The fix keeps a device-local phrase instead: generated from the same 2048-word
list the engine ships, validated as BIP-39 by construction, stored in
GramWalletStorage and never sent anywhere. Sending only needs *a* phrase it can
hold; restoring the wallet on another device was already impossible for a
custodial wallet.

Usage: patch_wallet_phrase.py <path to forkgram checkout>
"""
import os
import sys

REL = os.path.join(
    "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Wallet", "GramWallet.java"
)

OLD_BLOCK = '''            if (!state.backup_enabled) {
                err("getSecretPhrase: no server backup!");
                received.run(null, "NO_LOCAL_BACKUP");
                return;
            }
            log("getSecretPhrase: exportSecretPhrase through password request");
            PasswordRequest.open(currentAccount, password -> {
                final TL_wallet.exportSecretPhrase req = new TL_wallet.exportSecretPhrase();
                req.password = password;
                return req;
            }, (secretParts, error, password) -> {
                if (secretParts == null) {
                    err("getSecretPhrase: no secret parts: " + (error != null && error.text != null ? error.text : "NULL_ERROR"));
                    received.run(null, error != null && error.text != null ? error.text : "NULL_ERROR");
                    return;
                }
                fetchSecretPhrase(secretParts, (phrase, error2) -> received.run(phrase, error2));
            }, sheet, progress);
'''

NEW_BLOCK = '''            // KiteGrams: this wallet is custodial -- the server holds the sealed
            // key and has no exportable recovery phrase, so exportSecretPhrase
            // can only answer WALLET_BACKUP_NOT_ENABLED and every send stopped
            // on "Неизвестная ошибка". Keep a device-local phrase instead: the
            // send flow only needs a phrase it can hold, and this one is
            // generated here and never leaves the device.
            log("getSecretPhrase: custodial wallet, using a device-local phrase");
            final SecretPhrase local = ensureLocalPhrase(state);
            if (local == null) {
                err("getSecretPhrase: no device-local phrase available");
                received.run(null, "NO_LOCAL_BACKUP");
                return;
            }
            received.run(local, null);
'''

HELPERS = '''    /**
     * KiteGrams: creates and stores the device-local phrase for a custodial
     * wallet. Callers only reach this when the device has no phrase yet, so it
     * always mints a fresh one. Null only when the store is unavailable.
     */
    private SecretPhrase ensureLocalPhrase(TL_wallet.TL_walletState state) {
        if (storage == null || state == null) {
            return null;
        }
        final SecretPhrase generated = generateLocalPhrase();
        if (generated == null) {
            return null;
        }
        storage.init(
            UserConfig.getInstance(currentAccount).getClientUserId(),
            state.public_key,
            generated.copy(),
            null
        );
        return generated;
    }

    /**
     * KiteGrams: builds a 12-word BIP-39 phrase from fresh entropy.
     *
     * The words come from the engine's own list, and the four checksum bits are
     * appended exactly as BIP-39 requires, so the result is a phrase the engine
     * accepts rather than a string that merely looks like one.
     */
    private static SecretPhrase generateLocalPhrase() {
        final String[] words = WalletEngine2.getMnemonicWordlist();
        if (words == null || words.length != 2048) {
            return null;
        }
        final byte[] entropy = new byte[16];
        new SecureRandom().nextBytes(entropy);
        final byte[] hash;
        try {
            hash = MessageDigest.getInstance("SHA-256").digest(entropy);
        } catch (Exception e) {
            Arrays.fill(entropy, (byte) 0);
            return null;
        }
        // 128 entropy bits plus the 4 checksum bits, read 11 bits per word.
        final byte[] bits = new byte[17];
        try {
            System.arraycopy(entropy, 0, bits, 0, 16);
            bits[16] = hash[0];
            final StringBuilder phrase = new StringBuilder();
            for (int word = 0; word < 12; ++word) {
                int index = 0;
                for (int bit = 0; bit < 11; ++bit) {
                    final int position = word * 11 + bit;
                    index = (index << 1) | ((bits[position >> 3] >> (7 - (position & 7))) & 1);
                }
                if (word > 0) {
                    phrase.append(' ');
                }
                phrase.append(words[index]);
            }
            return SecretPhrase.fromWords(Arrays.asList(phrase.toString().split(" ")));
        } finally {
            Arrays.fill(entropy, (byte) 0);
            Arrays.fill(bits, (byte) 0);
        }
    }

'''

IMPORT_OLD = "import java.security.SecureRandom;\n"
IMPORT_NEW = "import java.security.MessageDigest;\nimport java.security.SecureRandom;\n"

ANCHOR = "    private void fetchSecretPhrase(TL_wallet.secretPhraseParts secretPhraseParts, Utilities.Callback2<SecretPhrase /* secretPhrase */, String /* error */> received) {"


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    path = os.path.join(root, REL)
    with open(path, encoding="utf-8") as f:
        source = f.read()

    if "generateLocalPhrase" in source:
        print("wallet phrase fallback already applied")
        return

    for old, new, label in (
        (IMPORT_OLD, IMPORT_NEW, "import"),
        (OLD_BLOCK, NEW_BLOCK, "export block"),
        (ANCHOR, HELPERS + ANCHOR, "helpers"),
    ):
        count = source.count(old)
        if count != 1:
            raise SystemExit("patch_wallet_phrase: %s matched %d times" % (label, count))
        source = source.replace(old, new, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    print("patched %s: device-local recovery phrase" % path)


if __name__ == "__main__":
    main()
