from pathlib import Path
import sys


root = Path(sys.argv[1]) / "TMessagesProj/src/main"


def patch(path, old, new):
    source = path.read_text(encoding="utf-8")
    if source.count(old) != 1:
        raise RuntimeError(f"Unexpected source in {path}: {old.strip()}")
    path.write_text(source.replace(old, new), encoding="utf-8")


browser = root / "java/org/telegram/messenger/browser/Browser.java"
patch(browser,
      """        final int currentAccount = UserConfig.selectedAccount;
        boolean[] forceBrowser = new boolean[]{false};""",
      """        uri = normalizeKiteLink(uri);
        final int currentAccount = UserConfig.selectedAccount;
        boolean[] forceBrowser = new boolean[]{false};""")
patch(browser,
      """    public static boolean isInternalUri(Uri uri, boolean all, boolean[] forceBrowser) {
        String host = AndroidUtilities.getHostAuthority(uri);""",
      """    private static final Pattern KITE_PEER_PATH = Pattern.compile(
        "^/(?:nft/[a-zA-Z0-9_-]+|(?:joinchat|joinchannel)/[a-zA-Z0-9_-]+|\\\\+[a-zA-Z0-9_-]+|c/[0-9]+(?:/[0-9]+){1,2}|(?!(?:nft|joinchat|joinchannel|c|s)(?:/|$))[a-zA-Z0-9_]{1,32}(?:/[0-9]+){0,2})/?$"
    );
    private static final Pattern KITE_WEB_PATH = Pattern.compile(
        "^/(?:admin|api|app|assets|bot|bots|debug|docs|download|fragment|healthz|login|metrics|oauth|privacy|serverless|shop|static|terms|wallet|web)(?:/|$)",
        Pattern.CASE_INSENSITIVE
    );
    private static final Pattern KITE_APP_ROUTE = Pattern.compile(
        "^(?:resolve|user|join|nft|privatepost|openmessage|contact)$"
    );

    public static Uri normalizeKiteLink(Uri uri) {
        if (uri == null || !uri.isHierarchical()) return uri;
        final String scheme = uri.getScheme();
        final String host = uri.getHost();
        if (host == null || uri.getUserInfo() != null || uri.getPort() != -1) return uri;
        final String path = uri.getPath();
        if (("kitegrams".equalsIgnoreCase(scheme) || "kitegrams-compat".equalsIgnoreCase(scheme))
                && KITE_APP_ROUTE.matcher(host).matches() && (TextUtils.isEmpty(path) || "/".equals(path))) {
            return uri.buildUpon().scheme("tg").build();
        }
        if (!"http".equalsIgnoreCase(scheme) && !"https".equalsIgnoreCase(scheme)) return uri;
        final boolean local = "kitegrams.duckdns.org".equalsIgnoreCase(host);
        final boolean publicPreview = ("t.me".equalsIgnoreCase(host) || "telegram.me".equalsIgnoreCase(host)
                || "telegram.dog".equalsIgnoreCase(host)) && path != null && path.startsWith("/s/");
        if ((!local && !publicPreview) || path == null) return uri;
        final boolean preview = path.startsWith("/s/");
        final String route = preview ? path.substring(2) : path;
        if (!KITE_PEER_PATH.matcher(route).matches() || (local && KITE_WEB_PATH.matcher(route).find())) return uri;
        String encodedPath = uri.getEncodedPath();
        if (encodedPath == null || encodedPath.toLowerCase(java.util.Locale.ROOT).contains("%2f")) return uri;
        if (preview) {
            if (!encodedPath.startsWith("/s/")) return uri;
            encodedPath = encodedPath.substring(2);
        }
        if (encodedPath.startsWith("/joinchannel/")) {
            encodedPath = "/joinchat/" + encodedPath.substring("/joinchannel/".length());
        }
        if (encodedPath.endsWith("/")) encodedPath = encodedPath.substring(0, encodedPath.length() - 1);
        return uri.buildUpon().scheme("https").encodedAuthority("t.me").encodedPath(encodedPath).build();
    }

    public static boolean isInternalUri(Uri uri, boolean all, boolean[] forceBrowser) {
        uri = normalizeKiteLink(uri);
        if (uri == null) return false;
        String host = AndroidUtilities.getHostAuthority(uri);""")
patch(root / "java/org/telegram/ui/LaunchActivity.java",
      """                } else if (Intent.ACTION_VIEW.equals(intent.getAction())) {
                    Uri data = intent.getData();""",
      """                } else if (Intent.ACTION_VIEW.equals(intent.getAction())) {
                    Uri data = Browser.normalizeKiteLink(intent.getData());""")
patch(root / "AndroidManifest.xml",
      '                <data android:scheme="tg" />',
      '''                <data android:scheme="tg" />
                <data android:scheme="kitegrams" />
                <data android:scheme="kitegrams-compat" />''')
