package br.davi.narutoair.portal;

import java.io.IOException;

/**
 * Recognize the legacy 19-byte module header supported by the W1 0.4.0 inspector.
 * Called only at AIR import. The download, cache and original byte array stay unchanged.
 */
public final class PlayModule {
    public static byte[] atImport(byte[] source) throws IOException {
        if(source.length<8 || source[0]!='Z' || source[1]!='W' || source[2]!='S' || source[3]!=0 ||
            source[4]!=-1 || source[5]!=-1 || source[6]!=-1 || source[7]!=-1)return source;
        if(source.length<29 || source.length>32*1024*1024)throw new IOException("Module size");
        byte[] swf=new byte[source.length-11];
        for(int i=0;i<3;i++)swf[i]=(byte)((source[8+4*i]&15)|((source[10+4*i]&15)<<4));
        for(int i=0;i<5;i++)swf[3+i]=source[9+2*i];
        if(swf[0]!='Z' || swf[1]!='W' || swf[2]!='S' || (swf[3]&255)<13)throw new IOException("Unsupported module");
        System.arraycopy(source,19,swf,8,source.length-19);
        for(int i=9;i<Math.min(136,swf.length);i+=2)swf[i]^=0xff;
        int packed=(swf[8]&255)|((swf[9]&255)<<8)|((swf[10]&255)<<16)|(swf[11]<<24);
        if(packed!=swf.length-17)throw new IOException("Truncated module");
        // EntryCompatibility still validates expanded size, dictionary, tags and ABC before use.
        return swf;
    }
}
