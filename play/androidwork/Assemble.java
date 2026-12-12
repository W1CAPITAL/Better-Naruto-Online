import java.io.*;
import java.util.*;
import org.jf.dexlib2.*;
import org.jf.dexlib2.iface.*;
import org.jf.dexlib2.iface.instruction.*;
import org.jf.dexlib2.iface.reference.*;
import org.jf.dexlib2.writer.pool.DexPool;

public class Assemble {
    static final String BASE="Lbr/davi/narutoair/portal/";
    static final Opcodes API=Opcodes.forApi(24);
    static boolean replace(String id) {
        if (!id.startsWith(BASE)) return false;
        String type=id.substring(BASE.length()).split("[$;]")[0];
        return Arrays.asList("StaticAssetCache", "RuntimeTransport", "AudioResourceLog", "MobilePortalContext",
               "KaguyaBridge", "KaguyaResources", "CaptureBridge", "CaptureStore", "CaptureExport",
               "StormBridge", "StormResources", "AdaptSwfBytes","PlayModule","PlayTrace", "PlayPanel", "PortalBranding", "PortalHealth", "PortalStatus").contains(type);
    }

    public static void main(String[] args) throws Exception {
        Map<String,ClassDef> classes=new TreeMap<>();
        DexFile old=DexFileFactory.loadDexFile(args[0],API);
        for (ClassDef c:old.getClasses()) {
            if (!replace(c.getType())) classes.put(c.getType(),PlayPortal.adapt(c));
        }
        PlayPortal.check(new File(args[2]).toPath().getParent());
        DexFile additions=DexFileFactory.loadDexFile(args[1],API);
        for(ClassDef c:additions.getClasses()){
            if(!replace(c.getType()) && !c.getType().startsWith("Landroidx/") && !c.getType().startsWith("Lorg/chromium/support_lib_boundary/"))throw new IOException("Classe fora da lista "+c);
            if(classes.put(c.getType(),c)!=null)throw new IOException("Classe duplicada "+c);
        }
        Set<String> definitions=new HashSet<>();
        for(ClassDef c:classes.values()){
            for(Method m:c.getMethods())definitions.add(m.toString());
            for(Field f:c.getFields())definitions.add(f.toString());
        }
        Set<String> errors=new TreeSet<>();
        for(ClassDef c:classes.values()){
            for(Method m:c.getMethods()){
                if(m.getImplementation()==null)continue;
                for(Instruction ins:m.getImplementation().getInstructions()) {
                    if(!(ins instanceof ReferenceInstruction))continue;
                    Reference ref=((ReferenceInstruction)ins).getReference();
                    if(!(ref instanceof MethodReference) && !(ref instanceof FieldReference))continue;
                    String name=ref.toString();
                    if(!name.startsWith(BASE) || !(replace(c.getType()) || replace(name)))continue;
                    if(!definitions.contains(name))errors.add(name);
                }
            }
        }
        if(!errors.isEmpty())throw new IOException("Referências incompatíveis "+errors);
        DexPool pool=new DexPool(API);
        for(ClassDef c:classes.values())pool.internClass(c);
        org.jf.dexlib2.writer.io.FileDataStore output=new org.jf.dexlib2.writer.io.FileDataStore(new File(args[2]));
        try{pool.writeTo(output);}finally{output.close();}
        System.out.println("DEX "+classes.size()+" classes, "+additions.getClasses().size()+" recompiladas");
    }
}
