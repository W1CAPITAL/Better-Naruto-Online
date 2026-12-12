package br.davi.narutoair.portal;

import android.app.*;
import android.content.*;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Build;
import android.provider.MediaStore;
import android.webkit.*;
import android.widget.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** UI-thread only. Attached to the same Activity as the portal, even before AIR INIT. */
public final class PlayPanel {
    private static final class State {
        int check;
        String page="",last="",status="";
        long since;
    }
    private static final Map<Object,State> sessions=Collections.synchronizedMap(new WeakHashMap<>());
    private static volatile boolean recent;
    private static volatile long recentUntil;
    private static void toast(Context a,String message){Toast.makeText(a,message,Toast.LENGTH_SHORT).show();}
    public static void copy(Object activity,boolean inventory) {
        Activity a=(Activity)activity;
        try {
            String content=inventory?PlayTrace.json():PlayTrace.summary();
            ClipboardManager clipboard=(ClipboardManager)a.getSystemService(Context.CLIPBOARD_SERVICE);
            clipboard.setPrimaryClip(ClipData.newPlainText("BNO",content));
            toast(a,inventory?"Inventário copiado":"Logs copiados");
        } catch(Exception e){toast(a,"Falha ao copiar. Use Salvar no Android 10 ou mais recente.");}
    }
    private static void save(final Activity a,boolean inventory) {
        final String text=inventory?PlayTrace.json():PlayTrace.summary();
        final String file="BNO-"+(inventory?"recursos-":"logs-")+System.currentTimeMillis()+(inventory?".json":".txt");
        new Thread(new Runnable(){public void run(){
            Uri uri=null;
            try {
                ContentValues fields=new ContentValues();
                fields.put(MediaStore.MediaColumns.DISPLAY_NAME,file);
                fields.put(MediaStore.MediaColumns.MIME_TYPE,file.endsWith(".json")?"application/json":"text/plain");
                fields.put(MediaStore.MediaColumns.IS_PENDING,1);
                ContentResolver resolver=a.getContentResolver();
                uri=resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,fields);
                if(uri==null)throw new IOException();
                try(OutputStream out=resolver.openOutputStream(uri)){
                    if(out==null)throw new IOException();
                    out.write(text.getBytes(StandardCharsets.UTF_8));
                }
                fields.clear();fields.put(MediaStore.MediaColumns.IS_PENDING,0);
                if(resolver.update(uri,fields,null,null)<1)throw new IOException();
                a.runOnUiThread(()->toast(a,"Salvo em Downloads • "+file));
            } catch(Exception err){
                if(uri!=null)try{a.getContentResolver().delete(uri,null,null);}catch(Exception ignored){}
                a.runOnUiThread(()->toast(a,"Falha ao salvar. Use Copiar."));
            }
        }},"BNO-export").start();
    }
    public static void open(Object activity,final boolean inventory) {
        final Activity a=(Activity)activity;
        a.runOnUiThread(()->{
            if(a==null || a.isFinishing() || a.isDestroyed())return;
            LinearLayout body=new LinearLayout(a);
            body.setOrientation(LinearLayout.VERTICAL);
            TextView text=new TextView(a);
            text.setTextSize(12);text.setTextIsSelectable(true);text.setTypeface(Typeface.MONOSPACE);
            int gap=(int)(a.getResources().getDisplayMetrics().density*16);
            text.setPadding(gap,gap/2,gap,gap/2);
            ScrollView scroll=new ScrollView(a);
            scroll.addView(text);
            if(inventory){
                LinearLayout actions=new LinearLayout(a);
                Button toggle=new Button(a),clear=new Button(a);
                toggle.setText(PlayTrace.active()?"Pausar":"Retomar");
                toggle.setOnClickListener(v->{PlayTrace.toggle();toggle.setText(PlayTrace.active()?"Pausar":"Retomar");text.setText(PlayTrace.preview());});
                clear.setText("Limpar");
                clear.setOnClickListener(v->new AlertDialog.Builder(a).setMessage("Apagar o inventário desta sessão?")
                    .setPositiveButton("Limpar",(d,w)->{PlayTrace.clear();text.setText(PlayTrace.preview());})
                    .setNegativeButton("Cancelar",null).show());
                actions.addView(toggle);actions.addView(clear);body.addView(actions);
            }
            text.setText(inventory?PlayTrace.preview():PlayTrace.summary());
            body.addView(scroll,new LinearLayout.LayoutParams(-1,0,1f));
            AlertDialog.Builder b=new AlertDialog.Builder(a).setTitle(inventory?"Scraper • últimos 30 registros":"BNO • diagnóstico")
                .setView(body).setPositiveButton("Copiar",(d,w)->copy(a,inventory)).setNegativeButton("Fechar",null);
            if(Build.VERSION.SDK_INT>=29)b.setNeutralButton("Salvar",(d,w)->save(a,inventory));
            AlertDialog dialog=b.show();
            dialog.getWindow().setLayout((int)(a.getResources().getDisplayMetrics().widthPixels*.88f),
                (int)(a.getResources().getDisplayMetrics().heightPixels*.93f));
            scroll.post(()->scroll.fullScroll(android.view.View.FOCUS_DOWN));
        });
    }
    public static void links(Object activity,Runnable w1,Runnable w2,Runnable support) {
        new AlertDialog.Builder((Activity)activity).setTitle("Better Naruto Online • 1.3.22")
            .setItems(new String[]{"GitHub W1","GitHub W2","Suporte"},(d,i)->(i==0?w1:i==1?w2:support).run()).show();
    }
    public static void confirmed(){recent=true;recentUntil=android.os.SystemClock.elapsedRealtime()+300000;}
    public static void reset(){recent=false;recentUntil=0;sessions.clear();}
    public static void release(Object key){sessions.remove(key);}
    private static String stage(String url) {
        if(url==null)return "";
        Uri uri=Uri.parse(url);
        if(!"https".equals(uri.getScheme()) || uri.getUserInfo()!=null || (uri.getPort()!=-1 && uri.getPort()!=443))return "";
        String host=uri.getHost();
        if("naruto.narutowebgame.com".equals(host))
            return "/pt/serverlist/".equals(uri.getPath()) || "/pt/serverlist".equals(uri.getPath())?"LISTA":"PORTAL";
        if("naruto-pt.oasgames.com".equals(host) || "gamebox3.narutowebgame.com".equals(host))return "PORTAL";
        return "";
    }
    public static void probe(Object key,Object web,Object label,boolean restricted){
        if(!(web instanceof WebView) || !(label instanceof TextView))return;
        final WebView view=(WebView)web;
        final TextView title=(TextView)label;
        State value=sessions.get(key);
        if(value==null){value=new State();sessions.put(key,value);}
        final State s=value;
        final int check=++s.check;
        if(restricted)return;
        final String url=view.getUrl(), page=stage(url);
        if(!page.equals(s.page)){s.page=page;s.last="";if(!page.isEmpty())PlayTrace.event(page);}
        if(page.isEmpty()){title.setText("BNO • 1.3.22\nAguardando portal");return;}
        if(PlayTrace.active())view.evaluateJavascript(
            "(function(){return window.performance&&performance.getEntriesByType?performance.getEntriesByType('resource').length:0})()",
            count->{if(sessions.get(key)==s && s.check==check && count!=null && count.matches("[0-9]{1,6}") && url.equals(view.getUrl()))PlayTrace.web(Integer.parseInt(count));});
        view.evaluateJavascript(PortalStatus.SCRIPT,reply->{
            if(sessions.get(key)!=s || check!=s.check || !view.isShown() || !url.equals(view.getUrl()))return;
            long now=android.os.SystemClock.elapsedRealtime();
            boolean signed="\"signed\"".equals(reply),server="\"server\"".equals(reply),form="\"form\"".equals(reply);
            String next=signed?"CONTA":server?"SERVIDOR":form?"LOGIN":"AGUARDANDO";
            if(!next.equals(s.last)){
                s.since=now;s.last=next;PlayTrace.event(next);
                if(signed || server)CookieManager.getInstance().flush();
            }
            if(signed)confirmed();
            boolean stale=server && now-s.since>=25000;
            String status=signed?"Conectado":stale?"Sem resposta • Recarregar":server?"Abrindo servidor…":
                recent && now<recentUntil?"Sessão recente":form?"Login disponível":"Aguardando confirmação";
            if(!status.equals(s.status)){
                s.status=status;if(stale)PlayTrace.event("SEM_RESPOSTA");
            }
            title.setText("BNO • 1.3.22\n"+status);
            title.setTextColor(stale?0xffffb54a:signed?0xff80efbb:0xfffafafa);
        });
    }
}
