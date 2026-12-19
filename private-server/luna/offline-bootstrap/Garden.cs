using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Web.Script.Serialization;

sealed class Garden : Form {
    sealed class State { public string error,dialog; public int bond,column; public bool spring; }
    readonly Func<string,string> send;
    readonly Image garden,onsen,poses;
    readonly Button[] actions=new Button[4];
    readonly Font body=new Font("Segoe UI",11),title=new Font("Segoe UI",16,FontStyle.Bold);
    readonly Brush dark=new SolidBrush(Color.FromArgb(235,10,24,35)),gold=new SolidBrush(Color.FromArgb(255,205,113));
    State view=new State{dialog="Entrando no jardim…"};
    bool busy;
    public Garden(Func<string,string> send) {
        this.send=send;
        Text="S1 Luna  |  Jardim e onsen";
        var root=Path.GetFullPath(Path.Combine(Application.StartupPath,"..","offline-bootstrap"));
        garden=Image.FromFile(Path.Combine(root,"Garden.jpg"));
        onsen=Image.FromFile(Path.Combine(root,"Onsen.jpg"));
        poses=Image.FromFile(Path.Combine(root,"ZeroResort.png"));
        BackColor=Color.FromArgb(8,19,26);
        FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=MinimizeBox=false;
        StartPosition=FormStartPosition.CenterParent;
        AutoScaleMode=AutoScaleMode.None;
        ClientSize=new Size(920,576);
        DoubleBuffered=KeyPreview=true;
        for(int i=0;i<4;i++) {
            int index=i;
            var b=actions[i]=new Button{FlatStyle=FlatStyle.Flat,Font=body,Cursor=Cursors.Hand};
            b.FlatAppearance.BorderSize=0;
            b.Click+=delegate {
                if(index==3){Close();return;}
                var names=view.spring?new[]{"talk","rest","back"}:new[]{"talk","tea","spring"};
                Fetch("garden "+names[index]);
            };
            Controls.Add(b);
        }
        SetButtons();
        KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Escape)Close();};
        Shown+=delegate {Fetch("garden");};
    }
    void SetButtons() {
        string[] labels=view.spring?new[]{"Conversar","Descansar","Voltar ao jardim","Sair"}:
            new[]{"Conversar","Servir chá","Ir ao onsen","Voltar à vila"};
        for(int i=0;i<4;i++){
            var b=actions[i];
            b.Text=labels[i];
            b.Bounds=view.spring?new Rectangle(689,238+62*i,178,44):new Rectangle(342+139*i,503,130,42);
            b.BackColor=i==2?Color.FromArgb(255,194,81):Color.FromArgb(30,67,85);
            b.ForeColor=i==2?Color.Black:Color.White;
            b.Enabled=i==3 || (!busy && String.IsNullOrEmpty(view.error));
        }
        Invalidate();
    }
    async void Fetch(string command) {
        if(busy)return;
        busy=true;SetButtons();
        try {
            string data=await Task.Run(()=>send(command));
            if(!IsDisposed)view=new JavaScriptSerializer().Deserialize<State>(data);
        } catch(Exception) {
            view=new State{error="Não foi possível abrir o Jardim. Volte ao mapa e tente novamente."};
        } finally {
            busy=false;if(!IsDisposed)SetButtons();
        }
    }
    protected override void OnPaint(PaintEventArgs e) {
        var g=e.Graphics;
        g.InterpolationMode=InterpolationMode.HighQualityBicubic;
        g.TextRenderingHint=System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
        g.DrawImage(view.spring?onsen:garden,ClientRectangle);
        int[] cuts={0,625,1212,1774};
        int col=view.spring?2:(view.column==0?0:1);
        var pose=new Rectangle(cuts[col],0,cuts[col+1]-cuts[col],887);
        int h=view.spring?362:539;
        var dest=new Rectangle(view.spring?252:-4,view.spring?137:37,h*pose.Width/887,h);
        g.DrawImage(poses,dest,pose,GraphicsUnit.Pixel);
        if(view.spring) {
            g.FillRectangle(dark,680,150,195,60);
            g.DrawString("Zero Four",title,gold,693,152);
            g.DrawString("Vínculo  "+view.bond+" / 100",body,Brushes.White,695,184);
            g.FillRectangle(dark,85,389,568,114);
            g.DrawString("Zero Four",title,gold,101,396);
            g.DrawString(view.error??view.dialog,body,Brushes.White,new RectangleF(104,432,530,68));
        } else {
            g.FillRectangle(dark,0,18,214,49);
            g.DrawString("Jardim da Lua",title,gold,21,27);
            g.FillRectangle(dark,318,355,593,207);
            g.DrawString("Zero Four",title,gold,342,372);
            g.DrawString("Vínculo  "+view.bond+" / 100",body,gold,739,380);
            g.DrawString(view.error??view.dialog,body,Brushes.White,new RectangleF(344,416,535,82));
        }
    }
    protected override void Dispose(bool disposing){
        if(disposing){garden.Dispose();onsen.Dispose();poses.Dispose();body.Dispose();title.Dispose();dark.Dispose();gold.Dispose();}
        base.Dispose(disposing);
    }
}
