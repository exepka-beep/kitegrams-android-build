import pathlib,sys
def patch(root):
    ui=pathlib.Path(root)/'TMessagesProj/src/main/java/org/telegram/ui'
    def read(name):
        return (ui/name).read_text(encoding="utf-8")
    def write(name,s):
        (ui/name).write_text(s,encoding="utf-8")
    def once(s,x,y):
        if s.count(x)!=1: raise ValueError(x)
        return s.replace(x,y)
    s=read("SettingsActivity.java")
    start=s.index('        {\n            items.add(UItem.asShadow(null));\n            items.add(UItem.asHeader("XeroGram"));')
    end=s.index('        }',start)
    assert 'ForkCheckUpdate' in s[start:end]
    s=s[:start]+s[end+len('        }\n'):]
    s=''.join(line for line in s.splitlines(True) if 'R.string.AskAQuestion' not in line)
    s=s[:s.index('            case 98:')]+s[s.index('            case 18:',s.index('            case 98:')):]
    write("SettingsActivity.java",s)
    s=read("ProfileActivity.java")
    start=s.index('                forkHeaderRow = rowCount++;')
    end=s.index('                forkSectionCell = rowCount++;',start)
    s=s[:start]+s[end+len('                forkSectionCell = rowCount++;\n'):]
    s=once(s,'                questionRow = rowCount++;','')
    s=''.join(line for line in s.splitlines(True) if not ('new SearchResult(' in line and ('R.string.AskAQuestion' in line or 'new ForkSettingsActivity(' in line or 'R.string.ForkCheckUpdate' in line)))
    write("ProfileActivity.java",s)
    s=read("SelectAnimatedEmojiDialog.java")
    head="    public void onEmojiClick(View view, AnimatedEmojiSpan span) {"
    s=once(s,head,"""    private boolean xeroStatusCommitted;

"""+head+"""
        if (type == TYPE_EMOJI_STATUS || type == TYPE_EMOJI_STATUS_TOP || type == TYPE_EMOJI_STATUS_CHANNEL || type == TYPE_EMOJI_STATUS_CHANNEL_TOP) {
            if (!isAttached || xeroStatusCommitted || emojiSelectAnimator != null) return;
            if (view instanceof ImageViewEmoji) {
                ImageViewEmoji cell = (ImageViewEmoji) view;
                if (cell.starGift != null) {
                    final TL_stars.TL_starGiftUnique chosen = cell.starGift;
                    if (span == null || span.document == null || chosen.id == 0) return;
                    xeroStatusCommitted = true;
                    incrementHintUse();
                    if (selectedDocumentIds.contains(chosen.id)) {
                        onEmojiSelected(view, null, null, null, null);
                    } else {
                        onEmojiSelected(view, span.documentId, span.document, chosen, null);
                    }
                    return;
                }
            }
        }""")
    s=once(s,'        isAttached = true;\n        NotificationCenter.getInstance(currentAccount).addObserver(this, NotificationCenter.featuredEmojiDidLoad);','        xeroStatusCommitted = false;\n        isAttached = true;\n        NotificationCenter.getInstance(currentAccount).addObserver(this, NotificationCenter.featuredEmojiDidLoad);')
    a='                    final TL_stars.TL_starGiftUnique gift = ((ImageViewEmoji) view).starGift;'
    s=once(s,a,'''                    if (xeroStatusCommitted || emojiSelectAnimator != null || !isAttached) return false;
                    final AnimatedEmojiSpan pickedSpan = ((ImageViewEmoji) view).span;
'''+a)
    s=once(s,'''                            status.document_id = ((ImageViewEmoji) view).span.documentId;
                            onEmojiSelected(view, status.document_id, ((ImageViewEmoji) view).span.document, gift, date);''','''                            if (xeroStatusCommitted) return;
                            xeroStatusCommitted = true;
                            status.document_id = pickedSpan.documentId;
                            onEmojiSelected(view, status.document_id, pickedSpan.document, gift, date);''')
    s=once(s,'''                        onEmojiSelected(view, span.documentId, document, imageView.starGift, null);
                    });''','''                        if (isAttached && !xeroStatusCommitted) onEmojiSelected(view, span.documentId, document, null, null);
                    });''')
    write("SelectAnimatedEmojiDialog.java",s)
if __name__=="__main__":
    patch(sys.argv[1])
