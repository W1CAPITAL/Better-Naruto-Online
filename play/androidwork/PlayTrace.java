package br.davi.narutoair.portal;

import java.util.*;
import java.util.regex.Pattern;

/** Per-process, bounded diagnostics. No HTTP headers, sessions, request bodies or raw page text. */
public final class PlayTrace {
    private static final long START=System.nanoTime();
    private static final Pattern RESOURCE=Pattern.compile(
        "/PT_NarutoAlpha[0-9.]+Build[0-9]+/(?:(?:assets|flash|config|maps?)/[a-zA-Z0-9_./-]+\\.(?:map|cfg|jpg|jpeg|png|swf|xml|pkg|bin|mp3|flv|bmp|dat|db)|entry\\.swf|resource\\.cfg|version\\.txt)",Pattern.CASE_INSENSITIVE);
    private static final Pattern AIR=Pattern.compile(
        "(?:ERRO|AVISO)_AIR_-?[0-9]{1,6}|TIPO_AIR_(?:Outro|Error|TypeError|RangeError|ReferenceError|ArgumentError|VerifyError|SyntaxError|SecurityError|IOError|EOFError|MemoryError|IllegalOperationError|ScriptTimeoutError|ErrorEvent|IOErrorEvent|SecurityErrorEvent)"+
        "|CONTEXTO_(?:INDEFINIDA|ADAPTADOR_SWF|PORTAL|MAPA|CONFIG_XML|BATALHA|ACESSO|LEITURA)|RECURSO_BATALHA|MAPA_RECEBIDO|MODULOS|SWF_(?:CABECALHO|LEITURA|IMPORTACAO)");
    private static final ArrayDeque<String> milestones=new ArrayDeque<>();
    private static final ArrayDeque<String> events=new ArrayDeque<>();
    private static final ArrayDeque<String> records=new ArrayDeque<>();
    private static final Set<String> eventsAllowed=new HashSet<>(Arrays.asList(
        "PORTAL","LISTA","CONTA","SERVIDOR","LOGIN","SAIR","AGUARDANDO","SEM_RESPOSTA","RECARREGAR",
        "WEBVIEW_OK","WEBVIEW_FALLBACK","ENDERECO_ENTRADA","ENTRADA","SAIDA_AIR","SESSAO_INCOMPLETA","SESSAO_OK","DOWNLOAD",
        "VALIDACAO","INICIO_AIR","AIR_OK","MODULOS","MAPA_PENDENTE","FALHA_MAPA","MAPA_RECEBIDO",
        "ERRO_PORTAL","ERRO_CLIENTE","ERRO_ACESSO","ERRO_REDE","ERRO_CARGA","TEMPO_ESGOTADO",
        "FILA_CHEIA","PAUSA","RETOMADA","BLOQUEIO","VERIFICACAO","CAPTURA_ON","CAPTURA_OFF","APLICATIVO"));
    private static int requests,errors,discarded,webRequests,outputErrors;
    private static boolean capturing=true;
    private static String lastFailure="–",lastMap="–";
    private static long now(){return (System.nanoTime()-START)/1000000;}
    public static synchronized void event(String value) {
        if(value==null || value.length()>50)return;
        if(AIR.matcher(value).matches()){
            if(capturing){
                if(milestones.size()>=60)milestones.removeFirst();
                milestones.addLast("{\"ms\":"+now()+",\"evento\":\""+value+"\"}");
            }
        }else if(!eventsAllowed.contains(value) && !value.matches("HTTP_[1-5][0-9]{2}|PROGRESSO_[0-9]{1,3}"))return;
        if(events.size()>=90)events.removeFirst();
        events.addLast("+"+now()+" ms  "+value);
    }
    public static synchronized void record(String path,String step,int status,long bytes) {
        if(path==null || path.length()>220 || path.contains("..") || path.contains("//") || !(RESOURCE.matcher(path).matches() || path.equals("/assets/user/ninja/propertyIcon/defConfig.xml")))return;
        if(!Arrays.asList("REQUEST","HTTP","COMPLETE","CACHE","LOCAL","ERROR","BUSY","OUTPUT_ERROR","TIMEOUT","TRUNCATED","TLS_ERROR","SOCKET_ERROR").contains(step))return;
        if(step.equals("REQUEST"))requests++;
        if(step.equals("OUTPUT_ERROR")){
            outputErrors++;event("SAIDA_AIR");
        }else if((step.equals("HTTP") && status>=400) || (status<400 &&
                 Arrays.asList("ERROR","BUSY","TIMEOUT","TRUNCATED","TLS_ERROR","SOCKET_ERROR").contains(step))){
            errors++;lastFailure=step+" "+status+" "+path;
            event("ERRO_REDE");
        }
        if(path.endsWith("/MapInfo.map"))lastMap=step+" "+path;
        if(!capturing || step.equals("HTTP") && status<400)return;
        if(records.size()>=2000){records.removeFirst();discarded++;}
        records.addLast("{\"ms\":"+now()+",\"fase\":\""+step+"\",\"http\":"+status+",\"bytes\":"+Math.max(0,bytes)+",\"recurso\":\""+path+"\"}");
    }
    public static synchronized void web(int count){
        if(capturing && count>=0 && count<=999999)webRequests=count;
    }
    public static synchronized String summary(){
        StringBuilder report=new StringBuilder("BNO Play 1.3.23 • Android\nRecursos na página: "+webRequests+"\nRecursos do jogo solicitados: "+requests+" • Falhas: "+errors+" • Erros de entrega ao AIR: "+outputErrors+
            "\nMapa: "+lastMap+"\nÚltima falha: "+lastFailure+"\n");
        for(String event:events)report.append('\n').append(event);
        return report.toString();
    }
    public static synchronized String json(){
        StringBuilder out=new StringBuilder("{\"versao\":\"1.3.23\",\"recursosDaPagina\":"+webRequests+",\"descartados\":"+discarded+",\"eventosAIR\":[");
        boolean first=true;
        for(String row:milestones){if(!first)out.append(',');out.append(row);first=false;}
        out.append("],\"registros\":[");
        first=true;
        for(String row:records){if(!first)out.append(',');out.append('\n').append(row);first=false;}
        return out.append("\n]}").toString();
    }
    public static synchronized String preview(){
        StringBuilder out=new StringBuilder("Página: "+webRequests+" recursos • Jogo: "+records.size()+" registros • "+discarded+" descartados\n");
        int skip=Math.max(0,records.size()-30);
        for(String row:records)if(skip--<=0)out.append('\n').append(row);
        return out.toString();
    }
    public static synchronized boolean active(){return capturing;}
    public static synchronized void toggle(){capturing=!capturing;event(capturing?"CAPTURA_ON":"CAPTURA_OFF");}
    public static synchronized void clear(){records.clear();milestones.clear();discarded=0;webRequests=0;}
}
