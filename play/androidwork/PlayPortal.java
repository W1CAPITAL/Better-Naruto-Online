import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import org.jf.dexlib2.Opcode;
import org.jf.dexlib2.builder.MutableMethodImplementation;
import org.jf.dexlib2.builder.instruction.*;
import org.jf.dexlib2.iface.*;
import org.jf.dexlib2.iface.instruction.*;
import org.jf.dexlib2.iface.reference.StringReference;
import org.jf.dexlib2.immutable.*;
import org.jf.dexlib2.immutable.reference.*;

/** Only the maintainer's own W2 portal. The AIR runtime and game are not rewritten here. */
final class PlayPortal {
    static final String OWNER = "Lbr/davi/narutoair/portal/PortalContext;";
    private static final String WEBVIEW = "Landroid/webkit/WebView;";
    private static final String OLD_MARK = "window.__naSafeCaptured[abs]=true;";
    private static final String SEND = "window.NarutoAirNative.capture(JSON.stringify(payload));";
    private static final String READY = "payload.browser=window.__naBrowserCapture(owner);";
    private static int scripts, popups, probes, partial;
    private static final Set<String> variants = new TreeSet<>();

    static String adjust(String s) {
        if (s.startsWith("(function(){try{var out={page:location.href,cookie:")) {
            // The former fallback supplied a URL without the browser state required by AIR.
            probes++;
            return "(function(){if(window.__naSafeScan)window.__naSafeScan();return null;})();";
        }
        if (!s.contains(OLD_MARK)) return s;
        if (!s.contains(READY) || !s.contains(SEND)) throw new IllegalArgumentException("Portal inesperado");
        scripts++;
        String gate = "if(location.hostname!=='naruto-pt.oasgames.com'||location.port||!/^https?:$/.test(location.protocol))continue;"
            + "var entry=new URL(abs);"
            + "if(!/^https?:$/.test(entry.protocol)||entry.host!=='cdnnaruto-pt.oasgames.com'||entry.username||entry.password"
            + "||!/^\\/PT_NarutoAlpha[0-9.]+Build[0-9]+\\/entry\\.swf$/.test(entry.pathname))continue;"
            + "entry.protocol='https:';entry.hash='';abs=entry.href;";
        String result = s.replace(OLD_MARK, "")
            .replace("if(window.__naSafeCaptured[abs])continue;",gate+"if(window.__naSafeCaptured[abs])continue;")
            .replace(READY,READY+"if(!payload.browser||!payload.browser.ready)continue;")
            .replace("if(window.NarutoAirNative&&window.NarutoAirNative.capture)"+SEND,
                "if(window.NarutoAirNative&&window.NarutoAirNative.capture){"+SEND+OLD_MARK+"}");
        if(!result.contains(gate) || !result.contains(SEND+OLD_MARK))throw new IllegalStateException("Entrega incompleta");
        variants.add(result);
        return result;
    }

    static ClassDef adapt(ClassDef c) {
        if (!OWNER.equals(c.getType())) return c;
        List<Method> out = new ArrayList<>();
        for (Method m:c.getMethods()) {
            MethodImplementation code=m.getImplementation();
            if (code==null) {out.add(m);continue;}
            MutableMethodImplementation edit=new MutableMethodImplementation(code);
            boolean changed=false;
            if(m.getName().equals("lambda$captureNetworkSwf$10")) {
                // Resource observation alone has no page identity. Leave the launch to the page.
                edit=new MutableMethodImplementation(code.getRegisterCount());
                edit.addInstruction(new BuilderInstruction10x(Opcode.RETURN_VOID));
                partial++;changed=true;
            }
            for (int i=0;i<edit.getInstructions().size();i++) {
                Instruction op=edit.getInstructions().get(i);
                if(op.getOpcode()!=Opcode.CONST_STRING)continue;
                String value=((StringReference)((ReferenceInstruction)op).getReference()).getString();
                String updated=adjust(value);
                if(m.getName().equals("installDocumentStartAdapter")){
                    if(value.equals("https://*.oasgames.com"))updated="https://naruto-pt.oasgames.com";
                    if(value.equals("https://*.narutowebgame.com"))updated="https://gamebox3.narutowebgame.com";
                }
                if(updated.equals(value))continue;
                edit.replaceInstruction(i,new BuilderInstruction21c(Opcode.CONST_STRING,
                    ((OneRegisterInstruction)op).getRegisterA(),new ImmutableStringReference(updated)));
                changed=true;
            }
            if(m.getName().equals("configurePopupWebView") && m.getParameterTypes().toString().equals("["+WEBVIEW+"]")){
                int last=edit.getInstructions().size()-1;
                if(edit.getInstructions().get(last).getOpcode()!=Opcode.RETURN_VOID)throw new IllegalStateException("Popup inesperado");
                int self=code.getRegisterCount()-2;
                edit.addInstruction(last,new BuilderInstruction35c(Opcode.INVOKE_DIRECT,2,self,self+1,0,0,0,
                    new ImmutableMethodReference(OWNER,"installDocumentStartAdapter",List.of(WEBVIEW),"V")));
                popups++;changed=true;
            }
            out.add(changed?new ImmutableMethod(m.getDefiningClass(),m.getName(),m.getParameters(),m.getReturnType(),
                    m.getAccessFlags(),m.getAnnotations(),m.getHiddenApiRestrictions(),edit):m);
        }
        if(scripts<3 || variants.size()!=3 || popups!=1 || probes!=1 || partial!=1)
            throw new IllegalStateException("Portal incompatível "+scripts+"/"+variants.size()+"/"+popups+"/"+probes+"/"+partial);
        return new ImmutableClassDef(c.getType(),c.getAccessFlags(),c.getSuperclass(),c.getInterfaces(),
            c.getSourceFile(),c.getAnnotations(),c.getFields(),out);
    }

    static void check(Path folder) throws IOException {
        if(variants.size()!=3)throw new IOException("Portal ausente");
        for(String s:variants)if(s.startsWith("// Installed in")) {
            Files.writeString(folder.resolve("adapter.js"),s);
            return;
        }
        throw new IOException("Adaptador ausente");
    }
}
