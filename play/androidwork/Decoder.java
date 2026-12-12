// Test-only adapter for the Maven distribution of LZMA. Never packaged.
package SevenZip.Compression.LZMA;
public final class Decoder {
    private final lzma.sdk.lzma.Decoder decoder = new lzma.sdk.lzma.Decoder();
    public boolean SetDecoderProperties(byte[] input){return decoder.setDecoderProperties(input);}
    public boolean Code(java.io.InputStream input,java.io.OutputStream output,long size)throws java.io.IOException{
        return decoder.code(input,output,size);
    }
}
