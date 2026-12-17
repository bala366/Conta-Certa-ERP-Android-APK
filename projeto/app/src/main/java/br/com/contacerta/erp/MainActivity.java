package br.com.contacerta.erp;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.webkit.*;
import android.view.WindowInsets;
import android.widget.Toast;
import com.chaquo.python.Python;
import org.json.JSONObject;
import java.io.*;
import java.util.concurrent.*;

public class MainActivity extends Activity {
    private static final ExecutorService worker=Executors.newSingleThreadExecutor();
    private WebView web;
    private File root;
    private String request;
    private int callback;
    private boolean selecting;
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        root=new File(getFilesDir(),"bases");root.mkdirs();
        web=new WebView(this);
        web.setOnApplyWindowInsetsListener((v,w)->{
            v.setPadding(w.getSystemWindowInsetLeft(),w.getSystemWindowInsetTop(),w.getSystemWindowInsetRight(),w.getSystemWindowInsetBottom());
            return w.consumeSystemWindowInsets();
        });
        WebSettings settings=web.getSettings();
        settings.setAllowFileAccess(false);settings.setAllowContentAccess(false);
        settings.setJavaScriptEnabled(true);settings.setBlockNetworkLoads(true);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return true;}
        });
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new Bridge(),"ERP");
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }
    private String execute(String json){
        return Python.getInstance().getModule("erp").callAttr("call",root.getAbsolutePath(),json).toString();
    }
    private void reply(int n,String value){
        runOnUiThread(()->{ if(!isDestroyed()) web.evaluateJavascript("receive("+n+","+value+")",null); });
    }
    private void error(int n,String msg){reply(n,"{\"error\":"+JSONObject.quote(msg)+"}");}
    public final class Bridge {
        @JavascriptInterface public void minimize(){runOnUiThread(()->moveTaskToBack(true));}
        @JavascriptInterface public void send(int n,String json){
            worker.execute(()->{
                try {
                    JSONObject p=new JSONObject(json);
                    String op=p.getString("op");
                    if(op.equals("import")){choose(n,json,null,null);return;}
                    String result=execute(json);
                    if((op.equals("backup")||op.equals("pdf"))&&!new JSONObject(result).has("error")){
                        boolean pdf=op.equals("pdf");
                        String title=pdf?p.getString("ref").replaceAll("[^a-zA-Z0-9_-]","_")+".pdf":"Conta_Certa_V053_"+System.currentTimeMillis()+".zip";
                        choose(n,json,pdf?"application/pdf":"application/zip",title);
                    } else reply(n,result);
                } catch(Exception e){error(n,"Não foi possível executar a operação. "+e.getMessage());}
            });
        }
    }
    private void choose(int n,String json,String type,String title){
        runOnUiThread(()->{
            if(selecting){error(n,"Conclua a seleção anterior.");return;}
            selecting=true;request=json;callback=n;
            try{
                Intent i=new Intent(type==null?Intent.ACTION_OPEN_DOCUMENT:Intent.ACTION_CREATE_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);i.setType(type==null?"*/*":type);
                if(title!=null)i.putExtra(Intent.EXTRA_TITLE,title);
                startActivityForResult(i,type==null?40:41);
            }catch(Exception e){selecting=false;error(n,"Seletor de arquivos indisponível.");}
        });
    }
    private void transfer(InputStream in,OutputStream out)throws IOException {
        byte[] buf=new byte[65536];long size=0;int n;
        while((n=in.read(buf))!=-1){
            size+=n;if(size>1100000000L)throw new IOException("Arquivo maior que 1 GB.");
            out.write(buf,0,n);
        }
        out.flush();
    }
    @Override protected void onActivityResult(int code,int status,Intent data){
        super.onActivityResult(code,status,data);
        if(!selecting)return;
        selecting=false;int n=callback;String json=request;
        if(status!=RESULT_OK||data==null||data.getData()==null){error(n,"Seleção cancelada. Nenhum arquivo transferido.");return;}
        worker.execute(()->{
            File file=new File(root,code==40?"entrada":"saida");
            try {
                if(code==40){
                    try(InputStream in=getContentResolver().openInputStream(data.getData());OutputStream out=new FileOutputStream(file)){transfer(in,out);}
                    reply(n,execute(json));
                }else{
                    try(InputStream in=new FileInputStream(file);OutputStream out=getContentResolver().openOutputStream(data.getData(),"wt")){transfer(in,out);}
                    reply(n,"{\"data\":true}");
                }
            }catch(Exception e){error(n,"Falha de transferência. "+e.getMessage());}
            finally{file.delete();}
        });
    }
    @Override public void onBackPressed(){web.evaluateJavascript("voltar()",null);}
    @Override protected void onDestroy(){web.destroy();super.onDestroy();}
}
