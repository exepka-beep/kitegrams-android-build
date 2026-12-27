package org.telegram.ui;

import android.content.Context;
import android.content.Intent;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;
import android.net.Uri;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.R;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_bots;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.Theme;
import org.json.*;
import java.util.*;
import java.io.*;
import java.util.concurrent.*;
import static org.telegram.messenger.AndroidUtilities.dp;

public final class KiteEditor extends BaseFragment {
    private static final ExecutorService pool=Executors.newFixedThreadPool(3);
    private Context ctx;
    private LinearLayout body,tabs,grid;
    private FrameLayout hero,face,titleBox;
    private ImageView banner,frame,ribbon;
    private TextView title,tag,apply,photo,card;
    private int bg,fg,blue,muted;
    private boolean busy,ready,all,changed,checkout,gone;
    private int version;
    private String savedPhoto="",name="",kind="avatar";
    private Bitmap source;
    private float zoom=1,ox=.5f,oy=.5f;
    private final Map<String,String> selected=new LinkedHashMap<>();
    private final Set<String> owned=new HashSet<>();
    private final Map<String,JSONObject> items=new LinkedHashMap<>();
    private static final String[] kinds={"avatar","name","gradient","background","wallet"};
    private static final String[] labels={"Аватар","Имя","Градиент","Фон","Карта"};
    private GradientDrawable shape(int color,int r) {
        GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(r));return g;
    }
    private int[] colors(String text) {
        String[] parts=text.split(",");
        int[] c=new int[parts.length];
        for(int i=0;i<c.length;i++)c[i]=Color.parseColor(parts[i]);
        return c;
    }
    private GradientDrawable fill(String text,int r){
        GradientDrawable g=new GradientDrawable(GradientDrawable.Orientation.TL_BR,colors(text));
        g.setCornerRadius(dp(r));return g;
    }
    private TextView label(String t,int size,int color){
        TextView v=new TextView(ctx);v.setText(t);v.setTextSize(size);v.setTextColor(color);v.setGravity(Gravity.CENTER);v.setSingleLine(true);return v;
    }
    private ImageView art(FrameLayout host,int w,int h,int top){
        ImageView v=new ImageView(ctx);
        v.setScaleType(ImageView.ScaleType.FIT_XY);
        FrameLayout.LayoutParams p=new FrameLayout.LayoutParams(w<0?w:dp(w),h<0?h:dp(h),Gravity.TOP|Gravity.CENTER_HORIZONTAL);
        p.topMargin=dp(top);host.addView(v,p);return v;
    }
    private void row(View v,int h){
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,h<0?h:dp(h));
        p.setMargins(dp(12),dp(5),dp(12),0);body.addView(v,p);
    }
    private void image(ImageView target,String url){
        target.setTag(url);target.setImageDrawable(null);
        if(url.isEmpty())return;
        pool.execute(()->{
            Bitmap b=KiteStudio.bitmap(currentAccount,url);
            AndroidUtilities.runOnUIThread(()->{
                if(gone || !url.equals(target.getTag()))return;
                if(target==ribbon && b!=null)target.setImageDrawable(new KiteStudio.RibbonDrawable(b));
                else if(b!=null)target.setImageBitmap(b);
                else if(target!=banner && target!=frame && target!=ribbon){
                    target.setImageResource(android.R.drawable.ic_popup_sync);
                    target.setOnClickListener(v->{v.setOnClickListener(null);v.setClickable(false);image(target,url);});
                }
            });
        });
    }
    @Override public View createView(Context context){
        ctx=context;
        bg=getThemedColor(Theme.key_windowBackgroundWhite);
        fg=getThemedColor(Theme.key_windowBackgroundWhiteBlackText);
        blue=getThemedColor(Theme.key_windowBackgroundWhiteBlueText);
        muted=getThemedColor(Theme.key_windowBackgroundWhiteGrayText);
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setTitle("Оформление профиля");
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick(){
            @Override public void onItemClick(int id){if(id==-1)finishFragment();}
        });
        LinearLayout root=new LinearLayout(ctx);root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(getThemedColor(Theme.key_windowBackgroundGray));
        fragmentView=root;
        ScrollView scroll=new ScrollView(ctx);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        body=new LinearLayout(ctx);body.setOrientation(LinearLayout.VERTICAL);scroll.addView(body);
        hero=new FrameLayout(ctx);body.addView(hero,new LinearLayout.LayoutParams(-1,dp(195)));
        banner=art(hero,-1,-1,0);banner.setScaleType(ImageView.ScaleType.CENTER_CROP);
        TLRPC.User user=getUserConfig().getCurrentUser();
        name=user==null?"":((user.first_name==null?"":user.first_name)+" "+(user.last_name==null?"":user.last_name)).trim();
        if(name.isEmpty())name="KiteGrams";
        face=new FrameLayout(ctx);hero.addView(face,new FrameLayout.LayoutParams(-1,-1));
        TextView letter=label(name.substring(0,name.offsetByCodePoints(0,1)),36,Color.WHITE);
        letter.setBackground(shape(0xff4598de,44));
        FrameLayout.LayoutParams a=new FrameLayout.LayoutParams(dp(84),dp(84),Gravity.TOP|Gravity.CENTER_HORIZONTAL);
        a.topMargin=dp(17);face.addView(letter,a);
        frame=art(face,106,106,6);
        titleBox=new FrameLayout(ctx);
        FrameLayout.LayoutParams n=new FrameLayout.LayoutParams(-2,dp(38),Gravity.TOP|Gravity.CENTER_HORIZONTAL);
        n.topMargin=dp(108);face.addView(titleBox,n);
        title=label(name,21,fg);title.setTypeface(AndroidUtilities.bold());
        title.setMaxWidth(Math.max(dp(72),AndroidUtilities.displaySize.x-dp(130)));
        title.setEllipsize(android.text.TextUtils.TruncateAt.END);
        titleBox.addView(title,new FrameLayout.LayoutParams(-2,-1,Gravity.CENTER));
        titleBox.setPadding(dp(62),0,dp(62),0);
        ribbon=art(face,168,38,108);
        title.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,orr,ob)->{
            int width=Math.max(dp(122),v.getWidth()+dp(106));
            if(ribbon.getLayoutParams().width!=width){
                ribbon.getLayoutParams().width=width;
                ribbon.requestLayout();
            }
        });
        tag=label("в сети",14,muted);tag.setEllipsize(android.text.TextUtils.TruncateAt.END);
        FrameLayout.LayoutParams st=new FrameLayout.LayoutParams(-1,dp(26),Gravity.TOP);
        st.setMargins(dp(8),dp(146),dp(8),0);face.addView(tag,st);
        card=label("💎 128,00 GRAM",22,Color.WHITE);card.setTypeface(AndroidUtilities.bold());
        hero.addView(card,new FrameLayout.LayoutParams(dp(257),dp(156),Gravity.CENTER));
        card.setVisibility(View.GONE);
        photo=label("Установить баннер бесплатно",16,blue);photo.setBackground(shape(bg,12));row(photo,45);
        photo.setOnClickListener(v->choosePhoto());
        TextView exclusive=label("KiteGrams Exclusive · 299 ⭐",16,blue);exclusive.setBackground(shape(bg,12));row(exclusive,45);
        exclusive.setOnClickListener(v->buy("exclusive"));
        HorizontalScrollView bar=new HorizontalScrollView(ctx);bar.setHorizontalScrollBarEnabled(false);
        tabs=new LinearLayout(ctx);bar.addView(tabs);bar.setBackgroundColor(bg);row(bar,46);
        for(int i=0;i<kinds.length;i++){
            final String key=kinds[i];
            TextView tab=label(labels[i],15,muted);tab.setPadding(dp(13),0,dp(13),0);
            tabs.addView(tab,new LinearLayout.LayoutParams(-2,-1));
            tab.setOnClickListener(v->{kind=key;drawTiles();});
        }
        grid=new LinearLayout(ctx);grid.setOrientation(LinearLayout.VERTICAL);row(grid,-2);
        apply=label("Загрузка…",17,Color.WHITE);apply.setTypeface(AndroidUtilities.bold());apply.setBackground(shape(0xff168bed,12));
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,dp(49));p.setMargins(dp(14),dp(8),dp(14),dp(12));root.addView(apply,p);
        apply.setOnClickListener(v->save());
        refresh(false);
        return root;
    }
    private interface Reply {void read(JSONObject d);}
    private JSONObject json(Object... fields){
        JSONObject obj=new JSONObject();
        try{for(int i=0;i<fields.length;i+=2)obj.put((String)fields[i],fields[i+1]);}catch(JSONException e){throw new IllegalArgumentException(e);}
        return obj;
    }
    private void note(String text){Toast.makeText(ctx,text,Toast.LENGTH_SHORT).show();}
    private void call(JSONObject data,Reply reply){
        if(busy||gone)return;
        busy=true;apply.setEnabled(false);
        TL_bots.invokeWebViewCustomMethod req=new TL_bots.invokeWebViewCustomMethod();
        req.bot=new TLRPC.TL_inputUserSelf();
        req.custom_method="kite.profile.studio.v1";
        req.params=new TLRPC.TL_dataJSON();req.params.data=data.toString();
        int id=getConnectionsManager().sendRequest(req,(answer,error)->AndroidUtilities.runOnUIThread(()->{
            if(gone)return;
            busy=false;apply.setEnabled(true);
            if(!ready)apply.setText("Повторить");
            if(!(answer instanceof TLRPC.TL_dataJSON)){note("Не удалось подключиться. Попробуй ещё раз.");return;}
            try{
                JSONObject d=new JSONObject(((TLRPC.TL_dataJSON)answer).data);
                if(d.has("error")){note(d.optString("error"));return;}
                reply.read(d);
            }catch(JSONException e){note("Ошибка ответа сервера");}
        }));
        getConnectionsManager().bindRequestToGuid(id,classGuid);
    }
    private void refresh(boolean preserve){
        call(json("op","me"),d->{
            ready=true;all=d.optBoolean("all");
            items.clear();owned.clear();
            JSONArray list=d.optJSONArray("list"), ids=d.optJSONArray("owned");
            if(list!=null)for(int i=0;i<list.length();i++){JSONObject x=list.optJSONObject(i);if(x!=null)items.put(x.optString("code"),x);}
            if(ids!=null)for(int i=0;i<ids.length();i++)owned.add(ids.optString(i));
            JSONObject style=d.optJSONObject("style");
            if(style!=null){
                if(!preserve)savedPhoto=style.optString("banner");
            }
            if(!preserve){
                version=d.optInt("revision");
                selected.clear();JSONObject sel=d.optJSONObject("selected");
                if(sel!=null)for(String k:kinds)if(sel.has(k))selected.put(k,sel.optString(k));
            }
            drawTiles();
        });
    }
    private boolean allowed(String code){return code==null||code.isEmpty()||all||owned.contains(code);}
    private String locked(){
        if(!allowed(selected.get(kind)))return selected.get(kind);
        for(String code:selected.values())if(!allowed(code))return code;
        return null;
    }
    private String value(String k){JSONObject it=items.get(selected.get(k));return it==null?"":it.optString("value");}
    private void preview(){
        boolean wallet=kind.equals("wallet");
        card.setVisibility(wallet?View.VISIBLE:View.GONE);face.setVisibility(wallet?View.GONE:View.VISIBLE);
        card.setBackground(fill(value("wallet").isEmpty()?"#008cff,#0a5ecf":value("wallet"),16));
        boolean has=changed?source!=null:!savedPhoto.isEmpty();
        banner.setVisibility(wallet?View.GONE:View.VISIBLE);
        if(changed){banner.setTag(null);banner.setImageBitmap(source==null?null:crop());}
        else image(banner,savedPhoto);
        photo.setText(has?"Изменить баннер":"Установить баннер бесплатно");
        String color=value("background");
        hero.setBackground(color.isEmpty()||wallet?null:fill(color,0));
        title.setTextColor(has||!color.isEmpty()?Color.WHITE:fg);
        tag.setTextColor(has||!color.isEmpty()?Color.WHITE:muted);
        String grad=value("gradient");
        title.getPaint().setShader(grad.isEmpty()?null:new LinearGradient(0,0,Math.max(1,title.getPaint().measureText(name)),0,colors(grad),null,Shader.TileMode.MIRROR));
        title.invalidate();
        RectF bounds=new RectF();
        KiteStudio.frameBounds(bounds,0,dp(17)+dp(84)*.5f,dp(84),value("avatar"));
        FrameLayout.LayoutParams placement=(FrameLayout.LayoutParams)frame.getLayoutParams();
        placement.width=placement.height=Math.round(bounds.width());
        placement.topMargin=Math.round(bounds.top);
        frame.setTranslationX(bounds.centerX());
        frame.setLayoutParams(placement);
        image(frame,value("avatar"));image(ribbon,value("name"));
        if(ready)apply.setText(locked()==null?"Применить":"Открыть за 99 ⭐");
    }
    private void drawTiles(){
        if(tabs==null)return;
        for(int i=0;i<kinds.length;i++){
            TextView t=(TextView)tabs.getChildAt(i);
            t.setTextColor(kinds[i].equals(kind)?blue:muted);
            t.setTypeface(kinds[i].equals(kind)?AndroidUtilities.bold():Typeface.DEFAULT);
        }
        grid.removeAllViews();
        List<String> codes=new ArrayList<>();codes.add("");
        for(JSONObject item:items.values())if(kind.equals(item.optString("kind")))codes.add(item.optString("code"));
        int columns=kind.equals("name")?2:3;
        for(int i=0;i<codes.size();i+=columns){
            LinearLayout row=new LinearLayout(ctx);grid.addView(row,new LinearLayout.LayoutParams(-1,dp(columns==2?94:116)));
            for(int j=0;j<columns;j++){
                FrameLayout box=new FrameLayout(ctx);
                LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);lp.setMargins(dp(3),dp(3),dp(3),dp(3));row.addView(box,lp);
                if(i+j>=codes.size())continue;
                String code=codes.get(i+j);
                GradientDrawable g=shape(bg,12);
                if(code.equals(selected.containsKey(kind)?selected.get(kind):""))g.setStroke(dp(2),blue);
                box.setBackground(g);
                if(code.isEmpty())box.addView(label("Нет",15,muted),new FrameLayout.LayoutParams(-1,-1));
                else{
                    JSONObject item=items.get(code);String url=item.optString("value");
                    box.setContentDescription(item.optString("title")+(allowed(code)?"":" · 99 звёзд"));
                    if(url.startsWith("https://")){
                        ImageView pic=art(box,-1,-1,0);pic.setScaleType(ImageView.ScaleType.FIT_CENTER);
                        pic.setBackground(shape(0x127b899b,12));
                        int gap=dp(9);pic.setPadding(gap,gap,gap,gap);image(pic,url);
                    }else{
                        View swatch=new View(ctx);swatch.setBackground(fill(url,11));
                        FrameLayout.LayoutParams params=new FrameLayout.LayoutParams(-1,-1);params.setMargins(dp(12),dp(17),dp(12),dp(17));box.addView(swatch,params);
                    }
                    if(!allowed(code)){
                        TextView lock=label("🔒",12,Color.WHITE);lock.setBackground(shape(0xbf202026,12));
                        FrameLayout.LayoutParams params=new FrameLayout.LayoutParams(dp(23),dp(23),Gravity.RIGHT|Gravity.TOP);
                        params.setMargins(0,dp(5),dp(5),0);box.addView(lock,params);
                    }
                }
                box.setOnClickListener(v->{
                    if(code.isEmpty())selected.remove(kind);else selected.put(kind,code);
                    if(kind.equals("background")&&!code.isEmpty()){changed=true;source=null;}
                    drawTiles();((ScrollView)body.getParent()).smoothScrollTo(0,0);
                });
            }
        }
        preview();
    }
    private void buy(String code){
        if(!ready||busy)return;
        boolean pass="exclusive".equals(code);
        AlertDialog.Builder b=new AlertDialog.Builder(getParentActivity());
        b.setTitle(pass?"KiteGrams Exclusive":items.get(code).optString("title"));
        b.setMessage(pass?"Весь каталог и тег 🏴‍☠️Exclusive на 30 дней. Без автопродления.":"Это оформление останется у тебя навсегда.");
        b.setNegativeButton("Отмена",null);
        b.setPositiveButton(pass?"Купить за 299 ⭐":"Купить за 99 ⭐",(dialog,which)->call(json("op","invoice","code",code),d->{
            String url=d.optString("url");
            if(!url.startsWith("https://t.me/"))return;
            checkout=true;
            Intent open=new Intent(Intent.ACTION_VIEW,Uri.parse(url));
            try{getParentActivity().startActivity(new Intent(open).setPackage("org.telegram.messenger"));}
            catch(Exception e){try{getParentActivity().startActivity(Intent.createChooser(open,"Оплатить в Telegram"));}catch(Exception ignored){note("Открой Telegram");}}
        }));
        showDialog(b.create());
    }
    private void save(){
        if(!ready){refresh(false);return;}
        if(locked()!=null){buy(locked());return;}
        JSONObject data=json("op","save","selected",new JSONObject(selected),"revision",version);
        if(changed)try{
            Object content=JSONObject.NULL;
            if(source!=null){
                ByteArrayOutputStream out=new ByteArrayOutputStream();
                Bitmap cropped=crop();
                for(int quality:new int[]{82,70,56,42}){
                    out.reset();
                    cropped.compress(Bitmap.CompressFormat.JPEG,quality,out);
                    if(out.size()<430000)break;
                }
                if(out.size()>=430000){note("Выбери другое фото");return;}
                content=android.util.Base64.encodeToString(out.toByteArray(),android.util.Base64.NO_WRAP);
            }
            data.put("banner",content);
        }catch(JSONException e){note("Не удалось обработать фото");return;}
        call(data,d->{note("Оформление сохранено");finishFragment();});
    }
    private void choosePhoto(){
        if(!ready)return;
        AlertDialog.Builder b=new AlertDialog.Builder(getParentActivity());
        b.setTitle("Баннер профиля");
        b.setItems(new CharSequence[]{"Выбрать фото","Подогнать фото","Убрать баннер"},(d,i)->{
            if(i==0){Intent picker=new Intent(Intent.ACTION_OPEN_DOCUMENT);picker.addCategory(Intent.CATEGORY_OPENABLE);picker.setType("image/*");startActivityForResult(picker,732);}
            else if(i==1){if(source!=null)adjust();else note("Сначала выбери фото");}
            else{source=null;changed=true;preview();}
        });showDialog(b.create());
    }
    private Bitmap crop(){
        float scale=Math.max(900f/source.getWidth(),540f/source.getHeight())*zoom;
        float w=source.getWidth()*scale,h=source.getHeight()*scale,x=(900-w)*ox,y=(540-h)*oy;
        Bitmap result=Bitmap.createBitmap(900,540,Bitmap.Config.ARGB_8888);
        new Canvas(result).drawBitmap(source,null,new RectF(x,y,x+w,y+h),new Paint(Paint.FILTER_BITMAP_FLAG));
        return result;
    }
    private void adjust(){
        LinearLayout group=new LinearLayout(ctx);group.setOrientation(LinearLayout.VERTICAL);
        ImageView image=new ImageView(ctx);group.addView(image,new LinearLayout.LayoutParams(-1,dp(166)));image.setImageBitmap(crop());
        String[] names={"Масштаб","По горизонтали","По вертикали"};
        for(int j=0;j<3;j++){
            final int index=j;group.addView(label(names[j],14,fg));
            SeekBar slider=new SeekBar(ctx);slider.setMax(100);
            slider.setProgress(Math.round((index==0?(zoom-1)/3:index==1?ox:oy)*100));
            slider.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
                public void onStartTrackingTouch(SeekBar s){}
                public void onStopTrackingTouch(SeekBar s){}
                public void onProgressChanged(SeekBar s,int p,boolean fromUser){
                    if(index==0)zoom=1+p*.03f;else if(index==1)ox=p*.01f;else oy=p*.01f;
                    image.setImageBitmap(crop());
                }
            });
            group.addView(slider,new LinearLayout.LayoutParams(-1,dp(40)));
        }
        AlertDialog.Builder b=new AlertDialog.Builder(getParentActivity());b.setView(group);
        b.setPositiveButton("Готово",(d,w)->preview());showDialog(b.create());
    }
    @Override public void onActivityResultFragment(int requestCode,int resultCode,Intent data){
        super.onActivityResultFragment(requestCode,resultCode,data);
        if(requestCode!=732||resultCode!=android.app.Activity.RESULT_OK||data==null||data.getData()==null)return;
        Uri uri=data.getData();
        pool.execute(()->{
            try{
                BitmapFactory.Options o=new BitmapFactory.Options();o.inJustDecodeBounds=true;
                try(InputStream in=ctx.getContentResolver().openInputStream(uri)){BitmapFactory.decodeStream(in,null,o);}
                o.inJustDecodeBounds=false;o.inSampleSize=1;
                while(Math.max(o.outWidth,o.outHeight)/o.inSampleSize>2200)o.inSampleSize*=2;
                Bitmap b;
                try(InputStream in=ctx.getContentResolver().openInputStream(uri)){b=BitmapFactory.decodeStream(in,null,o);}
                if(b==null)throw new IOException();
                if(android.os.Build.VERSION.SDK_INT>=24)try(InputStream in=ctx.getContentResolver().openInputStream(uri)){
                    int dir=new android.media.ExifInterface(in).getAttributeInt("Orientation",1);
                    Matrix m=new Matrix();m.postRotate(dir==6?90:dir==3?180:dir==8?270:0);
                    if(!m.isIdentity())b=Bitmap.createBitmap(b,0,0,b.getWidth(),b.getHeight(),m,true);
                }catch(Exception ignored){}
                final Bitmap result=b;
                AndroidUtilities.runOnUIThread(()->{
                    if(gone)return;changed=true;source=result;ox=oy=.5f;zoom=1;
                    for(String key:kinds)if(!allowed(selected.get(key)))selected.remove(key);
                    selected.remove("background");kind="background";drawTiles();adjust();
                });
            }catch(Exception e){AndroidUtilities.runOnUIThread(()->{if(!gone)note("Не удалось открыть фото");});}
        });
    }
    @Override public void onResume(){super.onResume();if(checkout){checkout=false;refresh(true);}}
    @Override public void onFragmentDestroy(){gone=true;super.onFragmentDestroy();}
}
