using System;
using System.Drawing;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Threading.Tasks;

sealed class Hall : Form
{
    class Row {
        public string id,title,cost;
        public bool taken;
        public int count,total,coupons;
    }
    class View {
        public string error,message;
        public int day,slot,credited,coupons,money,gold;
        public int[] weekly;
        public Row[] rows;
    }
    static readonly Color Ink=Color.FromArgb(13,26,41), Gold=Color.FromArgb(255,199,92);
    readonly FlowLayoutPanel cards=new FlowLayoutPanel {Dock=DockStyle.Fill,AutoScroll=true,WrapContents=false,FlowDirection=FlowDirection.TopDown};
    readonly Label balance=new Label {AutoSize=true,ForeColor=Gold,Location=new Point(306,21)};
    readonly Label note=new Label {Dock=DockStyle.Bottom,Height=44,TextAlign=ContentAlignment.MiddleLeft,ForeColor=Gold};
    readonly Func<string,string> send;
    bool busy;
    static Button Action(string title,int x,int w) {
        var b=new Button {Text=title,Location=new Point(x,9),Size=new Size(w,39),FlatStyle=FlatStyle.Flat,
            BackColor=Gold,ForeColor=Ink,Cursor=Cursors.Hand};
        b.FlatAppearance.BorderSize=0;
        return b;
    }
    public Hall(Func<string,string> send,bool store) {
        this.send=send;
        Text="S1 Luna  |  Salão de benefícios e loja";
        Font=new Font("Segoe UI",10,FontStyle.Bold);
        ClientSize=new Size(756,582);
        FormBorderStyle=FormBorderStyle.FixedDialog;
        Padding=new Padding(16,6,16,6);
        StartPosition=FormStartPosition.CenterParent;
        MaximizeBox=MinimizeBox=false;
        BackColor=Ink;
        ForeColor=Color.White;
        var top=new Panel {Dock=DockStyle.Top,Height=60};
        var benefits=Action("Benefícios   F9",0,137);
        var shop=Action("Loja   F10",146,120);
        top.Controls.AddRange(new Control[]{benefits,shop,balance});
        Controls.AddRange(new Control[]{cards,note,top});
        benefits.Click+=delegate { Fetch("hall"); };
        shop.Click+=delegate { Fetch("loja"); };
        Shown+=delegate { Fetch(store?"loja":"hall"); };
        KeyPreview=true;
        KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Escape)Close();};
    }
    async void Fetch(string command) {
        if(busy)return;
        busy=true;
        note.Text="Consultando o S1…";
        cards.Enabled=false;
        try {
            string text=await Task.Run(()=>send(command));
            if(IsDisposed)return;
            var data=new JavaScriptSerializer().Deserialize<View>(text);
            if(!String.IsNullOrEmpty(data.error)) { note.Text=data.error;return; }
            Render(data,command.StartsWith("loja"));
        } catch(Exception) {
            if(!IsDisposed)note.Text="Não foi possível confirmar. Volte ao mapa e reabra o painel.";
        } finally {busy=false;if(!IsDisposed)cards.Enabled=true;}
    }
    void Render(View data,bool shop) {
        balance.Text=data.money+" ryos     "+data.coupons+" cupons     "+data.gold+" lingotes";
        cards.SuspendLayout();
        while(cards.Controls.Count>0)cards.Controls[0].Dispose();
        if(!shop) {
            var week=new Panel {Size=new Size(692,79)};
            for(int i=0;i<7;i++) {
                var day=new Label {Location=new Point(i*99,4),Size=new Size(94,68),TextAlign=ContentAlignment.MiddleCenter,
                    Text="Dia "+(i+1)+"\n+"+data.weekly[i]+" cupons",BackColor=i==data.slot?Gold:Color.FromArgb(32,60,82),
                    ForeColor=i==data.slot?Ink:Color.White};
                week.Controls.Add(day);
            }
            cards.Controls.Add(week);
        }
        foreach(var row in data.rows) {
            var line=new Panel {BackColor=Color.FromArgb(24,44,65),Size=new Size(692,57)};
            var name=new Label {Text=row.title,Location=new Point(13,0),Size=new Size(316,57),TextAlign=ContentAlignment.MiddleLeft};
            var cost=new Label {Text=shop?row.count+"/"+row.total+"    "+row.cost:row.count+"/"+row.total+"    +"+row.coupons+" cupons",
                Location=new Point(330,0),Size=new Size(205,57),TextAlign=ContentAlignment.MiddleLeft,ForeColor=Gold};
            var action=Action(shop?"Comprar 1":row.taken?"Resgatado":row.count<row.total?"Pendente":"Resgatar",548,130);
            action.Enabled=shop?row.count>0:(!row.taken && row.count>=row.total);
            if(!action.Enabled)action.BackColor=Color.FromArgb(160,180,190);
            action.Click+=delegate {
                if(shop && MessageBox.Show(this,"Comprar "+row.title+" por "+row.cost+"?","Loja S1",MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
                Fetch(shop?"loja "+row.id:"hall "+row.id+" "+data.day);
            };
            line.Controls.AddRange(new Control[]{name,cost,action});
            cards.Controls.Add(line);
        }
        note.Text=data.message??(shop?"Ofertas por hora. O preço é por unidade.":"Metas renovadas às 00:00 UTC. Um resgate de login por dia. Esc para voltar ao jogo.");
        cards.ResumeLayout();
    }
}
