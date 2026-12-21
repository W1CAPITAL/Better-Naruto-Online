using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

// Coordinates in the local trim portraits of the five mains. The original PNGs stay intact.
static class HeroArt {
    public static readonly string[][] Palettes={
        new[]{"#273348","#673F36","#BA483B","#D8A039","#CCDBE9","#674887","#227476"},
        new[]{"#FFE1C1","#ECB48B","#C7805D","#94573E","#643C32"},
        new[]{"#63503D","#279897","#628CB9","#BD5442","#9266CF","#D99837"},
        new[]{"#233954","#7D3444","#126E72","#644288","#425946","#A35A2D"}
    };
    // face center X, eye centers, crown cut, chin, hair bounds, portrait crop
    static readonly int[][] Model={
        new[]{159,151,125,187,137,86,186,102,214,49,1,221},
        new[]{109,88,104,129,97,68,159,42,189,15,0,186},
        new[]{147,118,150,158,133,105,199,89,199,38,14,224},
        new[]{105,114,105,139,117,85,157,33,211,7,0,188},
        new[]{148,129,107,164,111,69,164,77,224,43,0,206}
    };
    // The sprite sheets contain independently drawn poses. All frames in a
    // sequence share the same pixel scale, including crouches and falls.
    public static void Sprites(string source,bool world) {
        var sheet=Zero(source,null);
        if(sheet.PixelWidth!=1254 || sheet.PixelHeight!=1254)
            throw new InvalidOperationException("Dimensões do atlas incompatíveis.");
        int[] cols=world?new[]{5,266,510,745,1010,1253}:new[]{2,310,613,928,1253};
        int[] rows=world?new[]{6,249,501,748,999,1252}:new[]{4,314,617,939,1252};
        bool onsen=System.IO.Path.GetFileName(source).StartsWith("ZeroOnsen");
        if(onsen && world){
            rows=new[]{0,252,501,748,997,1254};
        }
        if(onsen && !world) {
            cols=new[]{0,300,611,926,1254};
            rows=new[]{0,315,618,937,1254};
        }
        int count=rows.Length-1;
        using(var output=new System.IO.BinaryWriter(Console.OpenStandardOutput())) {
            for(int j=0;j<count;j++)for(int i=0;i<count;i++) {
                int x=cols[i],y=rows[j],width=cols[i+1]-x,height=rows[j+1]-y;
                var cell=new CroppedBitmap(sheet,new Int32Rect(x,y,width,height));
                var raw=new FormatConvertedBitmap(cell,PixelFormats.Pbgra32,null,0);
                var pixels=new byte[width*height*4];
                raw.CopyPixels(pixels,width*4,0);
                int left=width,right=0,top=height,bottom=0;
                for(int b=0;b<height;b++)for(int a=0;a<width;a++){
                    if(pixels[(b*width+a)*4+3]<64) continue;
                    left=Math.Min(left,a);right=Math.Max(right,a);
                    top=Math.Min(top,b);bottom=Math.Max(bottom,b);
                }
                if(right<=left || bottom<=top) throw new InvalidOperationException("Quadro vazio.");
                double scale=world?.55:.59;
                int w=(int)Math.Ceiling((right-left+1)*scale),h=(int)Math.Ceiling((bottom-top+1)*scale);
                var visual=new DrawingVisual();
                RenderOptions.SetBitmapScalingMode(visual,BitmapScalingMode.HighQuality);
                using(var dc=visual.RenderOpen()){
                    dc.DrawImage(cell,new Rect(-left*scale,-top*scale,width*scale,height*scale));
                }
                var target=new RenderTargetBitmap(w,h,96,96,PixelFormats.Pbgra32);
                target.Render(visual);
                var enc=new PngBitmapEncoder();
                enc.Frames.Add(BitmapFrame.Create(target));
                using(var buf=new System.IO.MemoryStream()){
                    enc.Save(buf);
                    output.Write((int)buf.Length);
                    output.Write(buf.ToArray());
                }
            }
        }
    }
    static byte Channel(byte c,double bright) {
        return (byte)Math.Max(0,Math.Min(255,bright*(c+25)));
    }
    static readonly Dictionary<string,BitmapSource> Sources=new Dictionary<string,BitmapSource>();
    // Native TempTaskView paints textures at their intrinsic resolution.
    public static BitmapSource EventTitle(string path,string portrait) {
        var src=Zero(path,null);
        var drawing=new DrawingVisual();
        RenderOptions.SetBitmapScalingMode(drawing,BitmapScalingMode.HighQuality);
        using(var dc= drawing.RenderOpen()){
            bool gift=!String.IsNullOrEmpty(portrait);
            double left=gift?92:0, available=554-left;
            double scale=Math.Min(available/src.PixelWidth,150.0/src.PixelHeight);
            double w=src.PixelWidth*scale,h=src.PixelHeight*scale;
            dc.DrawImage(src,new Rect(left+(available-w)/2,(90-h)/2,w,h));
            if(gift){
                var icon=Zero(portrait,null);
                dc.DrawRoundedRectangle(Brushes.MidnightBlue,new Pen(Brushes.Goldenrod,2),new Rect(2,4,88,81),9,9);
                dc.DrawImage(icon,new Rect(5,7,82,75));
            }
        }
        var target=new RenderTargetBitmap(554,90,96,96,PixelFormats.Pbgra32);
        target.Render(drawing);target.Freeze();return target;
    }
    public static BitmapSource Zero(string path,string size,int column=-1) {
        BitmapSource src;
        if(!Sources.TryGetValue(path,out src)) {
            var raw=new BitmapImage();
            raw.BeginInit();
            raw.CacheOption=BitmapCacheOption.OnLoad;
            raw.UriSource=new Uri(path,UriKind.Absolute);
            raw.EndInit();raw.Freeze();
            src=raw;Sources[path]=src;
        }
        if(column>=0) {
            int[] cuts={0,625,1212,1774};
            src=new CroppedBitmap(src,new Int32Rect(cuts[column],0,cuts[column+1]-cuts[column],src.PixelHeight));
        }
        if(String.IsNullOrEmpty(size)) return src;
        int w=330,h=495;
        double scale=w/(double)src.PixelWidth;
        double x=0,y=0;
        if(size.StartsWith("head_")){
            string[] parts=size.Split('_');
            w=Math.Max(1,Math.Min(512,Int32.Parse(parts[1])));
            h=Math.Max(1,Math.Min(512,Int32.Parse(parts[2])));
            // The eye line of ZeroFour.png is at (380,303) on the 1024x1536 canvas.
            scale=Math.Max(w/750.0,h/540.0);
            x=w*.5-380*scale;y=h*.51-303*scale;
            if(column>=0) {
                scale=Math.Max(w/420.0,h/312.0);
                x=w*.5-(new[]{261,229,231})[column]*scale;y=h*.51-180*scale;
            }
            if(System.IO.Path.GetFileName(path)=="ZeroOnsen.png"){
                scale=Math.Max(w/368.0,h/316.0);
                x=w*.5-450*scale;y=h*.51-167*scale;
            }
            if(w>2*h) {
                double ratio=h/(double)w;
                x=(x-w*.5)*ratio+w*.29;
                y=(y-h*.51)*ratio+h*.51;
                scale*=ratio;
            }
        } else if(size.StartsWith("figure_")){
            string[] parts=size.Split('_');
            w=Int32.Parse(parts[1]);h=Int32.Parse(parts[2]);
            scale=Math.Min(w/(double)src.PixelWidth,h/(double)src.PixelHeight);
            x=(w-src.PixelWidth*scale)/2;y=h-src.PixelHeight*scale;
            if(w==812 && h==583){
                scale=348.0/src.PixelHeight;
                x=545-src.PixelWidth*scale/2;y=h-75-src.PixelHeight*scale;
            }
        } else if(size.EndsWith("H120")){
            w=80;h=120;scale=w/(double)src.PixelWidth;
        }
        var picture=new DrawingVisual();
        RenderOptions.SetBitmapScalingMode(picture,BitmapScalingMode.HighQuality);
        using(var dc=picture.RenderOpen())
            dc.DrawImage(src,new Rect(x,y,src.PixelWidth*scale,src.PixelHeight*scale));
        var result=new RenderTargetBitmap(w,h,96,96,PixelFormats.Pbgra32);
        result.Render(picture);result.Freeze();return result;
    }
    public static BitmapSource Render(int[] value,int body,bool head,string path) {
        if(String.IsNullOrEmpty(path)) return null;
        BitmapSource src;
        if(!Sources.TryGetValue(path,out src)) {
            var raw=new BitmapImage();
            raw.BeginInit();raw.UriSource=new Uri(path);raw.CacheOption=BitmapCacheOption.OnLoad;raw.EndInit();
            src=new FormatConvertedBitmap(raw,PixelFormats.Bgra32,null,0);
            src.Freeze(); Sources[path]=src;
        }
        int w=src.PixelWidth,h=src.PixelHeight;
        var data=new byte[w*h*4];
        src.CopyPixels(data,w*4,0);
        int[] m=Model[body-1];
        var shades=new Color[4];
        for(int i=0;i<4;i++) shades[i]=(Color)ColorConverter.ConvertFromString(Palettes[i][value[i+3]]);
        for(int y=0;y<h;y++) for(int x=0;x<w;x++) {
            int k=4*(w*y+x);
            if(data[k+3]==0)continue;
            int r=data[k+2],g=data[k+1],b=data[k];
            int light=(r*2+g*4+b)/7;
            if(light<18)continue;
            bool eye=(x-m[1])*(x-m[1])+(y-m[2])*(y-m[2])<=28 ||
                     (x-m[3])*(x-m[3])+(y-m[4])*(y-m[4])<=26;
            bool skin=r>g+6 && g>=b && r>107 && r-b<108 && g>r*.59;
            bool hair=x>=m[7] && x<=m[8] && y<=m[6] &&
                (body==1?b>=r+22 && g>r:body==2?r<92 && g<80 && b<76:
                 body==3?r>b+76 && g>b+55:body==4?y<94 && b>=r && r>150:
                 g<r*.73 && r>b+42);
            int tint=eye && light<175?2:hair?0:skin && y<m[6]+28?1:y>=m[6]+30 && !skin?3:-1;
            if(tint<0)continue;
            double bright=tint==2?.58+light/236.0:tint==0?.58+light/394.0:
                            tint==1?.27+light/340.0:.35+light/191.0;
            Color color=shades[tint];
            data[k]=Channel(color.B,bright);
            data[k+1]=Channel(color.G,bright);
            data[k+2]=Channel(color.R,bright);
        }
        // Different silhouettes for the native hair, face and build. Blend at the neck.
        var pixels=new byte[w*h*4];
        for(int y=0;y<h;y++){
            double hair=1-Math.Max(0,Math.Min(1,(y-m[5]+24)/44.0));
            double torso=Math.Max(0,Math.Min(1,(y-m[6])/60.0));
            double scale=hair*new[]{1,.93,1.07,1.12}[value[0]]+
                (1-hair-torso)*new[]{1,.95,1.04,1.09}[value[1]]+torso*new[]{1,.89,1.1}[value[2]];
            for(int x=0;x<w;x++) {
                int sx=(int)Math.Round(m[0]+(x-m[0])/scale);
                if(sx<0||sx>=w)continue;
                int a=(sx+w*y)*4,o=(x+w*y)*4;
                pixels[o]=data[a];pixels[o+1]=data[a+1];pixels[o+2]=data[a+2];pixels[o+3]=data[a+3];
            }
        }
        BitmapSource result=BitmapSource.Create(w,h,96,96,PixelFormats.Bgra32,null,pixels,w*4);
        if(head){
            var crop=new Int32Rect(m[9],m[10],Math.Min(w-m[9],m[11]),Math.Min(h-m[10],m[11]*10/11));
            if(crop.Width>0 && crop.Height>0)result=new CroppedBitmap(result,crop);
        }
        result.Freeze();
        return result;
    }
}
