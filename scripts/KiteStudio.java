package org.telegram.ui;

import android.graphics.*;
import android.view.View;
import android.view.ViewGroup;
import android.util.LruCache;
import android.os.SystemClock;
import org.telegram.ui.ActionBar.SimpleTextView;
import org.telegram.messenger.AndroidUtilities;
import org.json.JSONObject;
import java.net.*;
import java.io.*;
import java.util.concurrent.*;
import static org.telegram.messenger.AndroidUtilities.dp;

public final class KiteStudio {
    private static final String BASE = "https://kitegrams.duckdns.org/studio/";
    private static final ExecutorService queue = Executors.newFixedThreadPool(3);
    private static final LruCache<String,Bitmap> images = new LruCache<String,Bitmap>(8192) {
        protected int sizeOf(String key, Bitmap value) { return 1 + value.getByteCount()/1024; }
    };
    public static void open(android.app.Activity activity, long uid) {
        if (activity == null) return;
        try {
            activity.startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW,
                android.net.Uri.parse(BASE+"?id="+uid)));
        } catch (RuntimeException e) {
            android.widget.Toast.makeText(activity,"@kitegramsbot · /studio",android.widget.Toast.LENGTH_LONG).show();
        }
    }

    private static byte[] read(String url, int max) throws Exception {
        if (!url.startsWith(BASE)) throw new IOException();
        HttpURLConnection c = (HttpURLConnection)new URL(url).openConnection();
        c.setInstanceFollowRedirects(false);
        c.setConnectTimeout(5000);
        c.setReadTimeout(7000);
        try {
            if(c.getResponseCode()!=200) throw new IOException();
            try(InputStream in=c.getInputStream(); ByteArrayOutputStream buf=new ByteArrayOutputStream()) {
                byte[] block=new byte[8192];
                for(int n;(n=in.read(block))!=-1;) {
                    if(buf.size()+n>max) throw new IOException();
                    buf.write(block,0,n);
                }
                return buf.toByteArray();
            }
        } finally { c.disconnect(); }
    }
    private static Bitmap bitmap(String url) {
        if (url.isEmpty()) return null;
        Bitmap cached=images.get(url);
        if(cached!=null) return cached;
        try {
            byte[] data=read(url,1500000);
            BitmapFactory.Options o=new BitmapFactory.Options();
            o.inJustDecodeBounds=true;
            BitmapFactory.decodeByteArray(data,0,data.length,o);
            if(o.outWidth>1600 || o.outHeight>1200) return null;
            Bitmap b=BitmapFactory.decodeByteArray(data,0,data.length);
            if(b!=null) images.put(url,b);
            return b;
        } catch(Exception e) {return null;}
    }
    private static int[] colors(String s) {
        if(s.isEmpty()) return null;
        String[] parts=s.split(",");
        if(parts.length<2) return null;
        int[] c=new int[parts.length];
        for(int i=0;i<parts.length;i++) c[i]=Color.parseColor(parts[i]);
        return c;
    }
    private static final class Style {
        Bitmap avatar,name,badge,banner;
        String tag="";
        int[] bg,gradient,wallet;
        Style(JSONObject j, boolean card) {
            wallet=colors(j.optString("wallet"));
            if(card) return;
            tag=j.optString("tag");
            bg=colors(j.optString("background"));
            gradient=colors(j.optString("gradient"));
            avatar=bitmap(j.optString("avatar"));
            name=bitmap(j.optString("name"));
            badge=bitmap(j.optString("badge"));
            banner=bitmap(j.optString("banner"));
        }
    }
    private Style s;
    private Runnable tick;
    private View host,card;
    private long user;
    public void stop() {
        if(host!=null && tick!=null) host.removeCallbacks(tick);
        tick=null; host=null;
    }
    public void start(long id, View view, boolean wallet, Runnable update) {
        if(view==null || id<=0) return;
        if(tick!=null && user==id && host==view) return;
        stop();
        if(id!=user) s=null;
        user=id; host=view;
        tick=new Runnable() {
            public void run() {
                if(tick!=this) return;
                queue.execute(()->{
                    Style value=null;
                    try {
                        value=new Style(new JSONObject(new String(read(BASE+"profile/"+id,16384),"UTF-8")),wallet);
                    } catch(Exception ignored) {}
                    final Style result=value;
                    AndroidUtilities.runOnUIThread(()->{
                        if(tick!=this) return;
                        if(result!=null) {
                            s=result;
                            update.run();
                        }
                        if(tick==this) view.postDelayed(this,45000);
                    });
                });
            }
        };
        tick.run();
    }
    public void bindCard(ViewGroup face,long id) {
        if(face==null || id<=0) return;
        if(card==null || card.getParent()!=face) {
            stop();
            card=new View(face.getContext()) {
                protected void onDraw(Canvas c) {
                    if(s==null || s.wallet==null) return;
                    p.setShader(new LinearGradient(0,0,getWidth(),getHeight(),s.wallet,null,Shader.TileMode.CLAMP));
                    p.setAlpha(222);
                    float r=getWidth()*.055f;
                    c.drawRoundRect(0,0,getWidth(),getHeight(),r,r,p);
                    p.setShader(null);p.setAlpha(255);
                }
            };
            face.addView(card,0,new ViewGroup.LayoutParams(-1,-1));
        }
        start(id,card,true,()->card.invalidate());
    }
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final RectF rect=new RectF();
    private final int[] loc=new int[2],origin=new int[2];
    private float wave() {return (float)Math.sin((SystemClock.uptimeMillis()%6000)*Math.PI/3000);}
    public void background(Canvas c,View view,int h) {
        if(s==null || h<=0) return;
        int w=view.getWidth();
        if(s.banner!=null) {
            int k=c.save();
            c.clipRect(0,0,w,h);
            float f=Math.max((float)w/s.banner.getWidth(),(float)h/s.banner.getHeight());
            float x=(w-s.banner.getWidth()*f)/2,y=(h-s.banner.getHeight()*f)/2;
            rect.set(x,y,w-x,h-y);
            c.drawBitmap(s.banner,null,rect,p);
            c.drawColor(0x55000000);
            c.restoreToCount(k);
        } else if(s.bg!=null) {
            p.setShader(new LinearGradient(w*.35f*wave(),0,w,h,s.bg,null,Shader.TileMode.MIRROR));
            c.drawRect(0,0,w,h,p);
            p.setShader(null);
            if(tick!=null) view.postInvalidateDelayed(40);
        }
    }
    public void shader(SimpleTextView v) {
        if(s==null || s.gradient==null) return;
        float w=Math.max(dp(25),v.getTextWidth());
        float start=w*.65f*wave();
        v.getTextPaint().setShader(new LinearGradient(start,0,start+w,0,s.gradient,null,Shader.TileMode.MIRROR));
        if(tick!=null) v.postInvalidateDelayed(40);
    }
    private void draw(Canvas c,Bitmap b,float x,float y,float w,float h) {
        if(b==null || w<=0 || h<=0) return;
        rect.set(x-w/2,y-h/2,x+w/2,y+h/2);
        c.drawBitmap(b,null,rect,p);
    }
    public void overlay(Canvas c,View parent,View avatar,SimpleTextView title,SimpleTextView status) {
        if(s==null || avatar==null || title==null || status==null || title.getAlpha()<.1f) return;
        parent.getLocationInWindow(origin);
        avatar.getLocationInWindow(loc);
        float size=avatar.getWidth()*avatar.getScaleX();
        if(size>dp(46) && size<dp(150)) {
            p.setAlpha((int)(255*avatar.getAlpha()));
            draw(c,s.avatar,loc[0]-origin[0]+size/2,loc[1]-origin[1]+size/2,size*1.25f,size*1.25f);
        }
        p.setAlpha((int)(255*title.getAlpha()));
        float w=title.getTextWidth()*title.getScaleX();
        float x=title.getTextStartX()+w/2;
        float y=title.getY()+title.getPaddingTop()+title.getTextHeight()*title.getScaleY()/2;
        draw(c,s.name,x,y,w+dp(46),dp(32));
        float bx=x-w/2-dp(15);
        if(bx<dp(10)) bx=x+w/2+dp(32);
        draw(c,s.badge,bx,y,dp(19),dp(19));
        p.setAlpha(255);
        if(!s.tag.isEmpty() && size>dp(55) && status.getAlpha()>.5f) {
            float left=Math.max(x+w*.0f+dp(5),status.getX()+status.getTextWidth()*status.getScaleX()+dp(5));
            float available=parent.getWidth()-left-dp(9);
            if(available<dp(46)) return;
            p.setTextSize(dp(11));p.setFakeBoldText(true);
            float tw=p.measureText(s.tag);
            if(tw>available-dp(12)) p.setTextScaleX((available-dp(12))/tw);
            float ty=Math.max(y+dp(18),status.getY()+status.getPaddingTop()+status.getTextHeight()/2f);
            rect.set(left,ty-dp(8),left+p.measureText(s.tag)+dp(12),ty+dp(8));
            p.setColor(0xb321173e);
            c.drawRoundRect(rect,dp(8),dp(8),p);
            p.setColor(Color.WHITE);
            c.drawText(s.tag,left+dp(6),ty-(p.ascent()+p.descent())/2,p);
            p.setTextScaleX(1);p.setFakeBoldText(false);
        }
    }
}
