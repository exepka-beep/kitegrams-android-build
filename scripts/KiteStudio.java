package org.telegram.ui;

import android.graphics.*;
import android.view.View;
import android.view.ViewGroup;
import android.util.LruCache;
import android.os.SystemClock;
import org.telegram.ui.ActionBar.SimpleTextView;
import org.telegram.messenger.AndroidUtilities;
import org.json.JSONObject;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_bots;
import org.telegram.messenger.ApplicationLoader;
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
    // Only called by the image and profile executors, never by the main thread.
    private static JSONObject request(int account, JSONObject payload) throws Exception {
        TL_bots.invokeWebViewCustomMethod req=new TL_bots.invokeWebViewCustomMethod();
        req.bot=new TLRPC.TL_inputUserSelf();
        req.custom_method="kite.profile.studio.v1";
        req.params=new TLRPC.TL_dataJSON();
        req.params.data=payload.toString();
        CountDownLatch ready=new CountDownLatch(1);
        String[] result={null};
        ConnectionsManager manager=ConnectionsManager.getInstance(account);
        int id=manager.sendRequest(req,(answer,error)->{
            if(answer instanceof TLRPC.TL_dataJSON)result[0]=((TLRPC.TL_dataJSON)answer).data;
            ready.countDown();
        });
        if(!ready.await(10,TimeUnit.SECONDS)){
            manager.cancelRequest(id,true);
            throw new IOException();
        }
        if(result[0]==null)throw new IOException();
        JSONObject data=new JSONObject(result[0]);
        if(data.has("error"))throw new IOException();
        return data;
    }
    private static byte[] imageBytes(int account,String url) throws Exception {
        if(!url.startsWith(BASE))throw new IOException();
        String path=url.substring(BASE.length());
        if(path.matches("art/(avatar|name)[0-9]{1,2}[.]png")){
            try(InputStream in=ApplicationLoader.applicationContext.getAssets().open("kite_studio/"+path.substring(4));
                ByteArrayOutputStream buf=new ByteArrayOutputStream()){
                byte[] block=new byte[8192];
                for(int n;(n=in.read(block))!=-1;)buf.write(block,0,n);
                return buf.toByteArray();
            }catch(IOException ignored){}
        }
        try {
            ByteArrayOutputStream bytes=new ByteArrayOutputStream();
            int size;
            do {
                JSONObject part=request(account,new JSONObject().put("op","asset").put("path",path).put("offset",bytes.size()));
                size=part.getInt("size");
                if(size<=0||size>1500000)throw new IOException();
                byte[] chunk=android.util.Base64.decode(part.getString("bytes"),android.util.Base64.DEFAULT);
                if(chunk.length<=0 || bytes.size()+chunk.length>size)throw new IOException();
                bytes.write(chunk);
            }while(bytes.size()<size);
            return bytes.toByteArray();
        }catch(Exception e){return read(url,1500000);}
    }
    static Bitmap bitmap(int account,String url) {
        if (url.isEmpty()) return null;
        Bitmap cached=images.get(url);
        if(cached!=null) return cached;
        try {
            byte[] data=imageBytes(account,url);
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
        Bitmap avatar,banner;
        RibbonDrawable name;
        String tags="",avatarUrl="";
        int[] bg,gradient,wallet;
        Style(int account, JSONObject j, boolean card) {
            wallet=colors(j.optString("wallet"));
            if(card) return;
            org.json.JSONArray values=j.optJSONArray("tags");
            if(values!=null) {
                StringBuilder list=new StringBuilder();
                for(int i=0;i<values.length();i++) {
                    if(list.length()>0) list.append("  ·  ");
                    list.append(values.optString(i));
                }
                tags=list.toString();
            }
            bg=colors(j.optString("background"));
            gradient=colors(j.optString("gradient"));
            avatarUrl=j.optString("avatar");
            avatar=bitmap(account,avatarUrl);
            Bitmap art=bitmap(account,j.optString("name"));
            if(art!=null) name=new RibbonDrawable(art);
            banner=bitmap(account,j.optString("banner"));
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
    public void start(int account,long id, View view, boolean wallet, Runnable update) {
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
                        JSONObject profile;
                        try{profile=request(account,new JSONObject().put("op","profile").put("peer",id));}
                        catch(Exception e){profile=new JSONObject(new String(read(BASE+"profile/"+id,16384),"UTF-8"));}
                        value=new Style(account,profile,wallet);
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
    public void bindCard(int account,ViewGroup face,long id) {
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
        start(account,id,card,true,()->card.invalidate());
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
    public String tags() {return s==null ? "" : s.tags;}
    public boolean hasNameFrame() {return s!=null && s.name!=null;}

    // Pixel coordinates of the opening in each built-in 304px frame.
    private static final int[][] holes={{154,174,99},{156,174,103},{150,158,111},{152,154,105},{156,160,108},{152,158,99},{152,158,103},{152,160,121},{144,160,113},{150,134,109},{152,146,95},{142,134,104},{152,166,105},{150,158,113},{149,150,119},{152,156,123},{150,152,111},{146,154,127},{152,162,112},{164,150,111},{144,158,117},{154,154,117},{152,154,115},{144,146,111},{168,164,99},{152,154,103},{140,152,101},{154,158,121},{152,148,119},{144,152,121},{152,134,115},{152,152,119},{138,152,113},{152,152,115},{155,150,116},{138,150,121}};
    static void frameBounds(RectF out,float x,float y,float size,String path) {
        String file=path.substring(path.lastIndexOf('/')+1);
        if(file.startsWith("avatar") && file.endsWith(".png") && file.length()>10) {
            try {
                int n=Integer.parseInt(file.substring(6,file.length()-4));
                if(n>0 && n<=holes.length) {
                    int[] v=holes[n-1];
                    float scale=size/(2*v[2]);
                    float left=x-v[0]*scale,top=y-v[1]*scale;
                    out.set(left,top,left+304*scale,top+304*scale);
                    return;
                }
            } catch(NumberFormatException ignored) {}
        }
        float r=size*.625f;
        out.set(x-r,y-r,x+r,y+r);
    }

    // Keep both ends and the thin borders intact as the center grows.
    static final class RibbonDrawable extends android.graphics.drawable.Drawable {
        private final Bitmap image;
        private final Paint paint=new Paint(Paint.FILTER_BITMAP_FLAG);
        private final Rect src=new Rect();
        private final RectF dst=new RectF();
        private final int[] sx,sy;
        private final int[] dx=new int[4],dy=new int[4];
        RibbonDrawable(Bitmap bitmap) {
            image=bitmap;
            int w=image.getWidth(),h=image.getHeight();
            int x=Math.round(w*(50f/176)),y=Math.round(Math.min(w*(9f/176),h*.30f));
            sx=new int[]{0,x,w-x,w};
            sy=new int[]{0,y,h-y,h};
        }
        public void setAlpha(int a){paint.setAlpha(a);}
        public void setColorFilter(ColorFilter filter){paint.setColorFilter(filter);}
        public int getOpacity(){return PixelFormat.TRANSLUCENT;}
        public void draw(Canvas c) {
            Rect b=getBounds();
            if(b.isEmpty())return;
            int x=Math.min(dp(50),b.width()/2),y=Math.min(dp(9),b.height()/2);
            dx[0]=b.left;dx[1]=b.left+x;dx[2]=b.right-x;dx[3]=b.right;
            dy[0]=b.top;dy[1]=b.top+y;dy[2]=b.bottom-y;dy[3]=b.bottom;
            for(int i=0;i<3;i++)for(int j=0;j<3;j++){
                src.set(sx[i],sy[j],sx[i+1],sy[j+1]);
                dst.set(dx[i],dy[j],dx[i+1],dy[j+1]);
                if(!src.isEmpty()&&!dst.isEmpty())c.drawBitmap(image,src,dst,paint);
            }
        }
    }

    public void overlay(Canvas c,View parent,View avatar,SimpleTextView title) {
        if(s==null || avatar==null || title==null || title.getAlpha()<.1f)return;
        float size=avatar.getWidth()*avatar.getScaleX();
        if(size<=dp(55) || size>=dp(150))return;
        if(s.avatar!=null) {
            parent.getLocationInWindow(origin);
            avatar.getLocationInWindow(loc);
            frameBounds(rect,loc[0]-origin[0]+size/2,loc[1]-origin[1]+size/2,size,s.avatarUrl);
            p.setAlpha((int)(255*avatar.getAlpha()));
            c.drawBitmap(s.avatar,null,rect,p);
            p.setAlpha(255);
        }
        if(s.name!=null && title.getWidth()>0 && title.getText()!=null) {
            float w=Math.min(title.getExactWidth(),title.getWidth())*title.getScaleX();
            float x=title.getX()+w/2;
            float y=title.getY()+(title.getPaddingTop()+title.getTextHeight()*.5f)*title.getScaleY();
            int width=Math.min(parent.getWidth()-dp(8),Math.max(dp(122),Math.round(w)+dp(106)));
            int left=Math.max(dp(4),Math.min(parent.getWidth()-width-dp(4),Math.round(x-width/2f)));
            s.name.setBounds(left,Math.round(y)-dp(19),left+width,Math.round(y)+dp(19));
            s.name.setAlpha((int)(255*title.getAlpha()));
            s.name.draw(c);
        }
    }
}
