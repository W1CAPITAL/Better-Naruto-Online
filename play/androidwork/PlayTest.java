package br.davi.narutoair.portal;
import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.zip.*;
import static java.nio.charset.StandardCharsets.ISO_8859_1;

/** Offline only. Exercises the actual loopback service with a deterministic HTTPS fixture. */
public class PlayTest {
    static final String ORIGIN="https://cdnnaruto-pt.oasgames.com";
    static final String BUILD="/PT_NarutoAlpha6.00Build300/";
    static final String MAP=BUILD+"assets/scene/map/10055/MapInfo.map";
    static final String XML="/assets/user/ninja/propertyIcon/defConfig.xml";
    static final String SHORT=BUILD+"assets/battle/effect/fixture-short.swf";
    static final String SLOW=BUILD+"assets/battle/effect/fixture-timeout.swf";
    static Map<String,byte[]> all=new LinkedHashMap<>();
    static AtomicInteger tries=new AtomicInteger();
    static void require(boolean value,String reason){if(!value)throw new AssertionError(reason);}
    static void server(){
        URL.setURLStreamHandlerFactory(protocol->!"https".equals(protocol)?null:new URLStreamHandler(){
            protected int getDefaultPort(){return 443;}
            protected URLConnection openConnection(URL url){
                require("cdnnaruto-pt.oasgames.com".equals(url.getHost()),"host unexpected");
                return new HttpURLConnection(url){
                    byte[] data=all.get(url.getPath());
                    public void connect(){}public void disconnect(){}public boolean usingProxy(){return false;}
                    public int getResponseCode()throws IOException{
                        if(SLOW.equals(url.getPath()))throw new SocketTimeoutException("SECRET");
                        if(SHORT.equals(url.getPath()))return 200;
                        return data==null?404:MAP.equals(url.getPath()) && tries.incrementAndGet()==1?503:200;}
                    public String getContentType(){return url.getPath().endsWith(".map")?"text/plain":"application/octet-stream";}
                    public long getContentLengthLong(){return SHORT.equals(url.getPath())?4:data==null?0:data.length;}
                    public String getHeaderField(String name){return name.equalsIgnoreCase("Content-Length")?""+getContentLengthLong():null;}
                    public InputStream getInputStream()throws IOException{
                        if(SHORT.equals(url.getPath()))return new ByteArrayInputStream(new byte[2]);
                        if(data==null)throw new FileNotFoundException();
                        return new ByteArrayInputStream(data);
                    }
                };
            }
        });
    }
    static Socket send(ServerSocket listener,String path)throws Exception{
        Socket client=new Socket("127.0.0.1",listener.getLocalPort());client.setSoTimeout(6000);
        client.getOutputStream().write(("GET "+path+" HTTP/1.1\r\nHost: localhost\r\n\r\n").getBytes(ISO_8859_1));
        RuntimeTransport.submit(new PortalContext(),listener.accept(),ORIGIN,ORIGIN,"BNO-Test");
        return client;
    }
    static void receive(Socket client,String path)throws Exception {
        try(Socket socket=client) {
            byte[] payload=socket.getInputStream().readAllBytes();
            int cut=new String(payload,0,Math.min(payload.length,2048),ISO_8859_1).indexOf("\r\n\r\n");
            require(cut>0 && new String(payload,0,cut,ISO_8859_1).startsWith("HTTP/1.1 200"),"HTTP failed "+path);
            require(Arrays.equals(all.get(path),Arrays.copyOfRange(payload,cut+4,payload.length)),"resource corrupted");
        }
    }
    static void diagnostics()throws Exception{
        PlayTrace.clear();
        try(ServerSocket listener=new ServerSocket(0,8,InetAddress.getByName("127.0.0.1"))){
            for(String path:new String[]{XML+"?token=SECRET",SHORT,SLOW}){
                try(Socket client=send(listener,path)){client.getInputStream().readAllBytes();}
            }
        }
        // Deterministic broken local output after the fixture has returned HTTP 200.
        Socket downstream=new Socket(){
            public InetAddress getInetAddress(){return InetAddress.getLoopbackAddress();}
            public void setSoTimeout(int timeout){}
            public InputStream getInputStream(){return new ByteArrayInputStream(("GET "+MAP+" HTTP/1.1\r\nHost: localhost\r\n\r\n").getBytes(ISO_8859_1));}
            public OutputStream getOutputStream(){return new OutputStream(){
                public void write(int value)throws IOException{throw new SocketException("SECRET");}
            };}
        };
        RuntimeTransport.handle(new PortalContext(),downstream,ORIGIN,ORIGIN,"BNO-Test");
        PlayTrace.event("TIPO_AIR_Error");PlayTrace.event("CONTEXTO_INDEFINIDA");PlayTrace.event("AVISO_AIR_0");
        PlayTrace.event("TIPO_AIR_SECRET");PlayTrace.event("CONTEXTO_SECRET");
        String json=PlayTrace.json();
        for(String token:new String[]{XML,"\"http\":404","\"fase\":\"TRUNCATED\",\"http\":200,\"bytes\":2",
             "\"fase\":\"TIMEOUT\"","\"fase\":\"OUTPUT_ERROR\",\"http\":200","\"eventosAIR\"","AVISO_AIR_0","TIPO_AIR_Error","CONTEXTO_INDEFINIDA"})
            require(json.contains(token),"Missing "+token);
        require(!json.contains("SECRET") && !PlayTrace.summary().contains("SECRET"),"raw diagnostic leak");
        require(PlayTrace.summary().contains("Erros de entrega ao AIR: 1"),"downstream error not isolated");
        System.out.println("PASS mission diagnostics, unversioned XML, HTTP, timeout, short reads, AIR write error, safe events.");
    }
    public static void main(String[] args)throws Exception{
        int adapted=0,wrapped=0,failed=0;
        if(args.length>0)try(ZipFile archive=new ZipFile(args[0])){
            String prefix="resources/upstream/cdnnaruto-pt.oasgames.com";
            for(Enumeration<? extends ZipEntry> it=archive.entries();it.hasMoreElements();){
                ZipEntry entry=it.nextElement();String name=entry.getName();
                if(!name.startsWith(prefix+"/") || entry.isDirectory())continue;
                byte[] data;
                try(InputStream in=archive.getInputStream(entry)){data=EntryCompatibility.readBounded(in,16*1024*1024);}
                all.put(name.substring(prefix.length()),data);
                if(name.endsWith(".swf")){
                    try {
                        byte[] original=data.clone();
                        byte[] module=PlayModule.atImport(data);
                        if(module!=data)wrapped++;
                        EntryCompatibility.Result result=EntryCompatibility.adapt(module);
                        require(result.bytes[3]!=0 && Arrays.equals(original,data),"module handling");
                        require(PlayModule.atImport(module)==module,"double header conversion");
                        adapted++;
                    }
                    catch(Exception ex){failed++; System.out.println("Adapter failed for "+name.substring(name.lastIndexOf('/')+1)+": "+ex.getClass().getSimpleName()+" "+ex.getMessage());}
                }
            }
        }else{
            all.put(MAP,new byte[4000]);
            for(int i=0;i<125;i++)all.put(BUILD+"assets/scene/map/10055/ImgItem/"+i+".jpg",new byte[3000+i]);
        }
        if(wrapped>0){
            byte[] first=all.values().stream().filter(a->a.length>30&&a[0]=='Z'&&a[1]=='W'&&a[2]=='S'&&a[3]==0).findFirst().get();
            try{PlayModule.atImport(Arrays.copyOf(first,first.length-1));throw new AssertionError("truncated header");}
            catch(IOException expected){}
        }
        require(all.containsKey(MAP),"No map 10055 in fixture");
        server();Map<String,List<String>> maps=new TreeMap<>();
        try(ServerSocket listener=new ServerSocket(0,160,InetAddress.getByName("127.0.0.1"))){
            for(String path:all.keySet()){
                receive(send(listener,path),path);
                if(path.contains("/assets/scene/map/"))maps.computeIfAbsent(path.split("/")[5],k->new ArrayList<>()).add(path);
            }
            require(tries.get()==2,"503 GET retry");
            for(List<String> list:maps.values()){
                List<Socket> sockets=new ArrayList<>();
                for(String path:list)sockets.add(send(listener,path));
                for(int i=0;i<list.size();i++)receive(sockets.get(i),list.get(i));
            }
        }
        System.out.println("PASS "+all.size()+" individual transfers; "+maps.size()+" maps, "+maps.values().stream().mapToInt(List::size).sum()+" burst transfers. SWFs adapted="+adapted+" with legacy header="+wrapped+" failed="+failed);
        require(PlayTrace.json().contains("MapInfo.map"),"capture is empty");
        require(!PlayTrace.summary().contains("FILA_CHEIA"),"overloaded queue");
        diagnostics();
        PlayTrace.event("login=SECRET");
        PlayTrace.record(MAP+"?ticket=SECRET","REQUEST",0,0);
        PlayTrace.record("/account/SECRET","COMPLETE",200,10);
        PlayTrace.record(MAP,"SECRET",200,10);
        require(!PlayTrace.summary().contains("SECRET")&&!PlayTrace.json().contains("SECRET"),"sensitive text");
        PlayTrace.clear();PlayTrace.toggle();
        PlayTrace.record(MAP,"REQUEST",0,0);
        PlayTrace.event("AVISO_AIR_0");
        require(!PlayTrace.json().contains("MapInfo") && !PlayTrace.json().contains("AVISO_AIR_0"),"paused");
        PlayTrace.toggle();
        for(int i=0;i<2008;i++)PlayTrace.record(MAP,"COMPLETE",200,i);
        require(PlayTrace.json().contains("\"descartados\":8"),"bounded list");
        System.out.println("PASS local JSON capture, privacy filters, pause, clear and 2,000-row limit.");
        require(failed==0,"incompatible SWFs");
    }
}
