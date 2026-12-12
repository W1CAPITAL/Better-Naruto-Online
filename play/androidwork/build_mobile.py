"""Player build. Uses the runtime and native portal of Davi's 1.3.21 Play package."""
from pathlib import Path
from zipfile import ZipFile
import json, io, hashlib, sys, os, struct, subprocess, zlib, tempfile
root = Path(__file__).resolve().parent.parent
work=root/"androidwork"
mobile=root/"mobile"
def run(*args):
    subprocess.run(list(map(str,args)),check=True,cwd=root)
def javac(*args):
    run("java","-m","jdk.compiler/com.sun.tools.javac.Main",*args)
def newdex(tmp,tools,base,platform,libs):
    webkit=libs/"webkit.aar"
    core=libs/"core.aar"
    for package,sha in [(webkit,"27bc203135f05b984fc218d5a9c709f0949a19a488615f2349ebdcd9e6f722a2"),
                        (core,"76c7cfbe596fe3c09a6983bf1c89e889299c08ac9a3b52ce5182a088d056647e")]:
        if hashlib.sha256(package.read_bytes()).hexdigest()!=sha:raise ValueError(package.name)
    (tmp/"webkit.jar").write_bytes(ZipFile(webkit).read("classes.jar"))
    pair=ZipFile(io.BytesIO(ZipFile(core).read("classes.jar"))).read("androidx/core/util/Pair.class")
    (tmp/"Pair.class").write_bytes(pair)
    status=tmp/"PortalStatus.java"
    status.write_text("package br.davi.narutoair.portal; final class PortalStatus { static final String SCRIPT="+
        json.dumps((work/"portal-status.js").read_text())+"; }")
    cp=os.pathsep.join([str(libs/"dexlib2-2.5.2.jar"),str(libs/"guava-27.1-android.jar"),str(tmp)])
    javac("-cp",cp,"-d",tmp,work/"Assemble.java",work/"PlayPortal.java")
    classes=tmp/"transport"
    bridge=tmp/"bridge"
    classes.mkdir()
    bridge.mkdir()
    # Build-time signatures only. Decoder and the native Android implementations stay in the base.
    decoder=tmp/"Decoder.java"
    decoder.write_text("""package SevenZip.Compression.LZMA;
    public class Decoder {
        public native boolean SetDecoderProperties(byte[] b);
        public native boolean Code(java.io.InputStream in,java.io.OutputStream out,long n) throws java.io.IOException;
    }""")
    javac("-source","8","-target","8","-Xlint:-options","-d",classes,decoder,work/"PlayTrace.java",work/"PlayModule.java",*sorted((mobile/"test-stubs").rglob("*.java")),
          *sorted((mobile/"transport-src").rglob("*.java")))
    javac("-source","8","-target","8","-Xlint:-options","-cp",os.pathsep.join(map(str,(platform,classes))),
          "-d",classes,work/"PlayPanel.java",status)
    javac("-source","8","-target","8","-Xlint:-options","-cp",classes,"-d",bridge,*sorted((mobile/"bridge-tests/stubs").rglob("*.java")),
          *sorted((mobile/"bridge-src").rglob("*.java")))
    include=[]
    for path in (classes,bridge):
        for f in sorted((path/"br/davi/narutoair/portal").glob("*.class")):
            if f.stem.split("$")[0] in {"RuntimeTransport","StaticAssetCache","AudioResourceLog","MobilePortalContext","KaguyaBridge","KaguyaResources","PlayPanel","AdaptSwfBytes","PlayModule","PlayTrace","PortalBranding","PortalHealth","PortalStatus"}:
                include.append(f)
    dex=tmp/"out"
    dex.mkdir()
    run("java","-cp",tools/"lib/d8.jar","com.android.tools.r8.D8","--release","--min-api","24","--lib",platform,"--output",dex,*include,tmp/"webkit.jar",tmp/"Pair.class")
    (tmp/"base.dex").write_bytes(base.read("classes.dex"))
    run("java","-cp",cp,"Assemble",tmp/"base.dex",dex/"classes.dex",tmp/"merged.dex")
    run("node",work/"test-portal.mjs",tmp/"adapter.js")
    return (tmp/"merged.dex").read_bytes()

def rename(b,old,new,encoding="ascii"):
    a=old.encode(encoding)
    c=new.encode(encoding)
    if len(a)!=len(c) or a not in b:raise ValueError("Pacote base incompatível: "+old)
    return b.replace(a,c)

def package(base,swf,merged,filename):
    # Fixed-width resource strings preserve the compiled manifest's pool offsets.
    old="c71bno2026"
    new="c71bno1322"
    merged=rename(merged,old,new)
    merged=merged[:12]+hashlib.sha1(merged[32:]).digest()+merged[32:]
    merged=merged[:8]+struct.pack("<I",zlib.adler32(merged[12:]))+merged[12:]
    with ZipFile(filename,"w") as out:
        for info in base.infolist():
            name=info.filename
            if name.startswith(("META-INF/","assets/mods/storm/")):continue
            b=base.read(info)
            if name=="classes.dex":b=merged
            elif name=="AndroidManifest.xml":
                b=rename(b,old,new,"utf-16-le")
                b=rename(b,"1.3.21 Better Naruto Online BR","1.3.22 Better Naruto Online BR","utf-16-le")
                code=struct.pack("<II",0x10000008,1003021)
                if b.count(code)!=1:raise ValueError("Código de versão incompatível")
                b=b.replace(code,struct.pack("<II",0x10000008,1003022))
            elif name=="resources.arsc":
                b=rename(b,old,new,"utf-16-le")
                b=rename(b,"Naruto Online BR - BNO Mobile","Naruto Online BR - BNO 1.3.22")
            elif name=="assets/META-INF/AIR/application.xml":
                b=(mobile/"NarutoAir-app.xml").read_bytes()
            elif name=="assets/NarutoAir.swf":b=swf
            info.extra=b""
            out.writestr(info,b)

        out.writestr("assets/licenses/androidx.txt",b"AndroidX WebKit 1.9.0 and Core Pair 1.1.0 - The Android Open Source Project\n"+(work/"Apache-2.0.txt").read_bytes())

def build(apk,output,flex,tools,key,platform,libs):
    if hashlib.sha256(apk.read_bytes()).hexdigest()!="037cb8a57e1450789804d4f06075ef00d68f5db1ff5e4f812366255d8d249df1":
        raise ValueError("Use a base Play 1.3.21 indicada.")
    with tempfile.TemporaryDirectory() as tmpdir, ZipFile(apk) as base:
        tmp=Path(tmpdir)
        swf=tmp/"NarutoAir.swf"
        run("java","-Dflexlib="+str(flex/"frameworks"),"-jar",flex/"lib/mxmlc.jar","+configname=air",
            "-debug=false","-static-link-runtime-shared-libraries=true","-swf-version=51","-output="+str(swf),mobile/"src/NarutoAir.as")
        merged=newdex(tmp,tools,base,platform,libs)
        package(base,swf.read_bytes(),merged,tmp/"unsigned.apk")
        run(tools/"zipalign","-P","16","-f","4",tmp/"unsigned.apk",tmp/"aligned.apk")
        run("java","-jar",tools/"lib/apksigner.jar","sign","--ks",key,"--ks-pass","env:BNO_ANDROID_PASSWORD",
            "--v4-signing-enabled","false","--out",output,tmp/"aligned.apk")
    run("java","-jar",tools/"lib/apksigner.jar","verify","--verbose","--print-certs",output)
    run(tools/"zipalign","-c","-P","16","4",output)
    print(output.name,output.stat().st_size,hashlib.sha256(output.read_bytes()).hexdigest())
if __name__=="__main__": build(*(Path(s).resolve() for s in sys.argv[1:]))

