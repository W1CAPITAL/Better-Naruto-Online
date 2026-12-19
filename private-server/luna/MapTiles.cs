// Build-time rasterizer. The game reads the resulting tiles, not the panoramas.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.IO.Compression;
using System.Linq;

static class MapTiles {
    static readonly ImageCodecInfo Jpeg = ImageCodecInfo.GetImageEncoders().First(c => c.MimeType=="image/jpeg");
    static void Write(ZipArchive target, string key, Bitmap image) {
        var entry = target.CreateEntry(key,CompressionLevel.NoCompression);
        entry.LastWriteTime = new DateTimeOffset(2026,1,1,0,0,0,TimeSpan.Zero);
        using (var buffer = new MemoryStream()) {
            if (key.EndsWith(".png")) image.Save(buffer, ImageFormat.Png);
            else using (var settings = new EncoderParameters(1)) {
                settings.Param[0]=new EncoderParameter(Encoder.Quality,94L);
                image.Save(buffer,Jpeg,settings);
            }
            using (var output = entry.Open()) buffer.WriteTo(output);
        }
    }

    static Bitmap Scale(Image source, int w, int h, bool fit) {
        var result = new Bitmap(w,h,PixelFormat.Format32bppArgb);
        double scale = Math.Min((double)w/source.Width,(double)h/source.Height);
        int dw=fit ? (int)Math.Round(source.Width*scale) : w;
        int dh=fit ? (int)Math.Round(source.Height*scale) : h;
        using (var g=Graphics.FromImage(result))
        using (var attrs=new ImageAttributes()) {
            attrs.SetWrapMode(WrapMode.TileFlipXY);
            g.CompositingMode=CompositingMode.SourceCopy;
            g.InterpolationMode=InterpolationMode.HighQualityBicubic;
            g.PixelOffsetMode=PixelOffsetMode.HighQuality;
            g.DrawImage(source,new Rectangle((w-dw)/2,(h-dh)/2,dw,dh),0,0,source.Width,source.Height,GraphicsUnit.Pixel,attrs);
        }
        return result;
    }

    static void Main(string[] args) {
        using (var source=ZipFile.OpenRead(args[0]))
        using (var target=ZipFile.Open(args[1],ZipArchiveMode.Create)) {
            foreach (var group in File.ReadLines(args[2]).Select(s => s.Split('\t')).GroupBy(row => row[0])) {
                var row=group.First();
                using (var stream=source.GetEntry(group.Key).Open())
                using (var image=Image.FromStream(stream))
                using (var canvas=Scale(image,int.Parse(row[1]),int.Parse(row[2]),row.Length==4)) {
                    if (row.Length==4) { Write(target,row[3],canvas); continue; }
                    foreach (var tile in group) {
                        var rect=new Rectangle(int.Parse(tile[4]),int.Parse(tile[5]),int.Parse(tile[6]),int.Parse(tile[7]));
                        using (var block=canvas.Clone(rect,PixelFormat.Format24bppRgb)) Write(target,tile[3],block);
                    }
                }
            }
        }
    }
}
