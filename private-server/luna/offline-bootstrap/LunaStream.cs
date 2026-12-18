using System;
using System.IO;
using System.Net;
using System.Net.WebSockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

static class LunaStream {
    static async Task Receive(ClientWebSocket socket) {
        var bytes=new byte[4096];
        while(socket.State==WebSocketState.Open) {
            int at=0;
            WebSocketReceiveResult result;
            do {
                if(at==bytes.Length) throw new InvalidDataException();
                result=await socket.ReceiveAsync(new ArraySegment<byte>(bytes,at,bytes.Length-at),CancellationToken.None);
                if(result.MessageType==WebSocketMessageType.Close)return;
                if(result.MessageType!=WebSocketMessageType.Text)throw new InvalidDataException();
                at+=result.Count;
            }while(!result.EndOfMessage);
            Console.WriteLine(Encoding.UTF8.GetString(bytes,0,at));
            Console.Out.Flush();
        }
    }
    static async Task Run() {
        var uri=new Uri(Console.ReadLine());
        if(uri.Scheme!="wss"||uri.Port!=443||uri.UserInfo!=""||uri.AbsolutePath!="/v1/live")throw new InvalidDataException();
        string token=Console.ReadLine();
        ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
        using(var socket=new ClientWebSocket()) {
            socket.Options.SetRequestHeader("Authorization","Bearer "+token);
            socket.Options.KeepAliveInterval=TimeSpan.FromSeconds(25);
            using(var timeout=new CancellationTokenSource(12000))await socket.ConnectAsync(uri,timeout.Token);
            var incoming=Receive(socket);
            while(!incoming.IsCompleted){
                var line=Task.Run(()=>Console.ReadLine());
                if(await Task.WhenAny(incoming,line)==incoming)break;
                string scene=await line;
                if(scene==null)return;
                await socket.SendAsync(new ArraySegment<byte>(Encoding.ASCII.GetBytes(scene)),
                          WebSocketMessageType.Text,true,CancellationToken.None);
            }
            await incoming;
        }
    }
    static int Main(){
        if(!Console.IsInputRedirected||!Console.IsOutputRedirected)return 2;
        Console.OutputEncoding=new UTF8Encoding(false);
        try{Run().GetAwaiter().GetResult();return 0;}
        catch(Exception e){Console.Error.WriteLine(e.GetType().Name);return 1;}
    }
}
