#!/usr/bin/env python3
"""Patch Forkgram Telegram Android 13.1.1 source into XeroGram."""
import base64
import os
import re
import sys
import textwrap

ROOT = sys.argv[1]
SERVER_IP = "xerogram.me"
SERVER_PORT = "2398"
RSA_B64 = (
    "MIIBCgKCAQEAsdJ+Oe6HTKGPlDk859JkCmmbMcntLO0GA0GTKQ7WLlkoezegGB6C"
    "2AydJdZLqBHf6bXll1tu+GoIcQoNuMbLU2kGouNoKEwONZNJkBHaV/rRkCEdrHQK"
    "PVxrijImIhinffawFjBWCJoe/vyMITuGtct7BXEo1qb5mVkiZgX/TeXXLRaLMREn"
    "ymRkUREHTQ9XYSZmbe/Eqr8Dq6JyhsDarlBS71aypSpBxDLnKNpjri5DU+cnwKWv"
    "p6HMVjBfORik+0fyiN0vPA4Bz4fSKestOVQILViYLQojbZqQOfp664TakQFojCEV"
    "Omiz6V5FaBuPwheJPAxmE6fP10jK+nRmAQIDAQAB"
)
RSA_FINGERPRINT = "0x604ebca2ec472b3a"


def read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def patch_exact(path, pairs):
    text = read(path)
    for old, new in pairs:
        count = text.count(old)
        if count != 1:
            raise RuntimeError("expected 1 occurrence, got %d in %s: %r" % (count, path, old[:80]))
        text = text.replace(old, new, 1)
    write(path, text)
    print("  patched %s" % os.path.relpath(path, ROOT))


def patch_regex(path, pattern, repl, expected):
    text = read(path)
    text, count = re.subn(pattern, repl, text)
    if count != expected:
        raise RuntimeError("expected %d replacements, got %d in %s" % (expected, count, path))
    write(path, text)
    print("  patched %s (%d)" % (os.path.relpath(path, ROOT), count))


def cpp_pem_block(prefix=""):
    lines = [prefix + '"-----BEGIN RSA PUBLIC KEY-----\\n"']
    for chunk in textwrap.wrap(RSA_B64, 64):
        lines.append('"%s\\n"' % chunk)
    lines.append('"-----END RSA PUBLIC KEY-----"')
    return "\n".join(lines)


def replace_pem_blocks(path, expected, prefix=""):
    text = read(path)
    marker = '"-----BEGIN RSA PUBLIC KEY-----\\n"'
    end_marker = '"-----END RSA PUBLIC KEY-----"'
    cursor = 0
    for _ in range(expected):
        start = text.find(marker, cursor)
        if start < 0:
            raise RuntimeError("PEM block not found in %s" % path)
        end = text.find(end_marker, start)
        if end < 0:
            raise RuntimeError("unterminated PEM block in %s" % path)
        end += len(end_marker)
        line_start = text.rfind("\n", 0, start) + 1
        indent = re.match(r"[ \t]*", text[line_start:start]).group(0)
        block = indent + cpp_pem_block(prefix).replace("\n", "\n" + indent)
        text = text[:line_start] + block + text[end:]
        cursor = line_start + len(block)
    write(path, text)
    print("  patched %s (%d PEM blocks)" % (os.path.relpath(path, ROOT), expected))


def main():
    print("== datacenter addresses ==")
    patch_regex(
        os.path.join(ROOT, "TMessagesProj", "jni", "tgnet", "ConnectionsManager.cpp"),
        r'addAddressAndPort\("[^"]+", 443,',
        'addAddressAndPort("%s", %s,' % (SERVER_IP, SERVER_PORT),
        17,
    )

    print("== hostname resolution for datacenter addresses ==")
    # tgnet resolves hostnames only for WebSocket/proxy connections. The plain
    # TCP path calls inet_pton() on the address and closes the socket with
    # "bad ipv4 xerogram.me" when it is a domain -- the client then retries
    # forever and login hangs. Resolve the hostname here with getaddrinfo().
    old_socket_branch = (
        '        if (ipv6) {\n'
        '            socketAddress6.sin6_family = AF_INET6;\n'
        '            socketAddress6.sin6_port = htons(port);\n'
        '            if (inet_pton(AF_INET6, address.c_str(), &socketAddress6.sin6_addr.s6_addr) != 1) {\n'
        '                if (LOGS_ENABLED) DEBUG_E("connection(%p) bad ipv6 %s", this, address.c_str());\n'
        '                closeSocket(1, -1);\n'
        '                return;\n'
        '            }\n'
        '        } else {\n'
        '            socketAddress.sin_family = AF_INET;\n'
        '            socketAddress.sin_port = htons(port);\n'
        '            if (inet_pton(AF_INET, address.c_str(), &socketAddress.sin_addr.s_addr) != 1) {\n'
        '                if (LOGS_ENABLED) DEBUG_E("connection(%p) bad ipv4 %s", this, address.c_str());\n'
        '                closeSocket(1, -1);\n'
        '                return;\n'
        '            }\n'
        '        }\n'
    )
    new_socket_branch = (
        '        if (ipv6) {\n'
        '            socketAddress6.sin6_family = AF_INET6;\n'
        '            socketAddress6.sin6_port = htons(port);\n'
        '            if (inet_pton(AF_INET6, address.c_str(), &socketAddress6.sin6_addr.s6_addr) != 1) {\n'
        '                struct addrinfo xerogramHints;\n'
        '                memset(&xerogramHints, 0, sizeof(xerogramHints));\n'
        '                xerogramHints.ai_family = AF_INET6;\n'
        '                xerogramHints.ai_socktype = SOCK_STREAM;\n'
        '                struct addrinfo *xerogramResolved = nullptr;\n'
        '                if (getaddrinfo(address.c_str(), nullptr, &xerogramHints, &xerogramResolved) == 0 && xerogramResolved != nullptr) {\n'
        '                    socketAddress6.sin6_addr = ((struct sockaddr_in6 *) xerogramResolved->ai_addr)->sin6_addr;\n'
        '                    freeaddrinfo(xerogramResolved);\n'
        '                } else {\n'
        '                    if (xerogramResolved != nullptr) {\n'
        '                        freeaddrinfo(xerogramResolved);\n'
        '                    }\n'
        '                    if (LOGS_ENABLED) DEBUG_E("connection(%p) bad ipv6 %s", this, address.c_str());\n'
        '                    closeSocket(1, -1);\n'
        '                    return;\n'
        '                }\n'
        '            }\n'
        '        } else {\n'
        '            socketAddress.sin_family = AF_INET;\n'
        '            socketAddress.sin_port = htons(port);\n'
        '            if (inet_pton(AF_INET, address.c_str(), &socketAddress.sin_addr.s_addr) != 1) {\n'
        '                struct addrinfo xerogramHints;\n'
        '                memset(&xerogramHints, 0, sizeof(xerogramHints));\n'
        '                xerogramHints.ai_family = AF_INET;\n'
        '                xerogramHints.ai_socktype = SOCK_STREAM;\n'
        '                struct addrinfo *xerogramResolved = nullptr;\n'
        '                if (getaddrinfo(address.c_str(), nullptr, &xerogramHints, &xerogramResolved) == 0 && xerogramResolved != nullptr) {\n'
        '                    socketAddress.sin_addr.s_addr = ((struct sockaddr_in *) xerogramResolved->ai_addr)->sin_addr.s_addr;\n'
        '                    freeaddrinfo(xerogramResolved);\n'
        '                } else {\n'
        '                    if (xerogramResolved != nullptr) {\n'
        '                        freeaddrinfo(xerogramResolved);\n'
        '                    }\n'
        '                    if (LOGS_ENABLED) DEBUG_E("connection(%p) bad ipv4 %s", this, address.c_str());\n'
        '                    closeSocket(1, -1);\n'
        '                    return;\n'
        '                }\n'
        '            }\n'
        '        }\n'
    )
    patch_exact(
        os.path.join(ROOT, "TMessagesProj", "jni", "tgnet", "ConnectionSocket.cpp"),
        [(old_socket_branch, new_socket_branch)],
    )

    print("== RSA keys ==")
    handshake = os.path.join(ROOT, "TMessagesProj", "jni", "tgnet", "Handshake.cpp")
    replace_pem_blocks(handshake, 2, "serverPublicKeys.emplace_back(")
    patch_exact(handshake, [
        ("0xb25898df208d2603", RSA_FINGERPRINT),
        ("0xd09d1d85de64fd85", RSA_FINGERPRINT),
    ])
    replace_pem_blocks(
        os.path.join(ROOT, "TMessagesProj", "jni", "tgnet", "Datacenter.cpp"),
        1,
    )

    print("== branding ==")
    patch_exact(
        os.path.join(ROOT, "TMessagesProj", "src", "main", "res", "values", "strings.xml"),
        [
            ('<string name="AppName">Fork Client</string>', '<string name="AppName">XeroGram</string>'),
            ('<string name="AppNameBeta">Fork Client</string>', '<string name="AppNameBeta">XeroGram</string>'),
            ('<string name="AppNameFdroid">Forkgram</string>', '<string name="AppNameFdroid">XeroGram</string>'),
        ],
    )

    print("== package ==")
    patch_exact(
        os.path.join(ROOT, "TMessagesProj_App", "build.gradle"),
        [
            ('applicationId = "org.forkclient.messenger"', 'applicationId = "com.xerogram.messenger"'),
            ('applicationId = "org.forkgram.messenger"', 'applicationId = "com.xerogram.messenger"'),
            ('applicationId "org.forkclient.messenger.test"', 'applicationId "com.xerogram.messenger.test"'),
            ('def appSuffix = fdroid ? "" : ".beta"', 'def appSuffix = ""'),
        ],
    )

    print("== wallet visibility ==")
    patch_exact(
        os.path.join(ROOT, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "AppGlobalConfig.java"),
        [
            ('ofBoolean("wallet_available", BuildVars.DEBUG_VERSION)', 'ofBoolean("wallet_available", true)'),
        ],
    )
    patch_exact(
        os.path.join(ROOT, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "SettingsActivity.java"),
        [
            (
                'final boolean walletAbove = getConnectionsManager().getCurrentTime() - 1791538462 < 4 * 7 * 24 * 60 * 60;',
                'final boolean walletAbove = true;',
            ),
        ],
    )

    print("== build config ==")
    patch_exact(
        os.path.join(ROOT, "gradle.properties"),
        [
            ("APP_VERSION_CODE=7237", "APP_VERSION_CODE=7239"),
            ("APP_ID=0", "APP_ID=3893395"),
            ("APP_HASH=0", "APP_HASH=e2adbe11ee0f092ced6043c4e051fdda"),
            (
                "RELEASE_KEY_PASSWORD=android\nRELEASE_KEY_ALIAS=androidkey\nRELEASE_STORE_PASSWORD=android\n",
                "RELEASE_KEYSTORE_FILE=TMessagesProj/config/release.keystore\n"
                "RELEASE_KEY_PASSWORD=XtreegramStore2026\n"
                "RELEASE_KEY_ALIAS=xtreegramkey\n"
                "RELEASE_STORE_PASSWORD=XtreegramStore2026\n",
            ),
        ],
    )
    patch_exact(
        os.path.join(ROOT, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "BuildVars.java"),
        [
            ("public static boolean SUPPORTS_PASSKEYS = true;", "public static boolean SUPPORTS_PASSKEYS = false;"),
        ],
    )

    print("OK: Forkgram source patched for XeroGram")


if __name__ == "__main__":
    main()
