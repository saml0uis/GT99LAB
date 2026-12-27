using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Windows.Forms;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;

partial class Player {
    const string Original="21b71d34a7c3946bec9318a795dd2dc41867dbc88dd95f6ed786e3b9b989a599";
    const string GameVolume="09912d22264c949dd9801c25cc0bfc4dd7844f618febcae572aea674bd5cea55";
    const string Home="EVENTS/GT99LAB/", Backup=Home+"game.093.original", History=Home+"progress-ids.txt";
    class Stamp { public int size; public long time; public byte[] bytes; }
    readonly Dictionary<string,Stamp> checks=new Dictionary<string,Stamp>();
    readonly string root;
    static void Check(bool yes,string why){if(!yes)throw new InvalidDataException(why);}
    static string Hash(byte[] b){
        using(var h=new SHA256Cng())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();
    }
    Player(string location) {
        var path=Path.GetFullPath(location);
        root=Path.GetFileName(path).Equals("game.exe",StringComparison.OrdinalIgnoreCase)?Path.GetDirectoryName(path):path;
        Check(!root.StartsWith(@"\\")&&Directory.Exists(root),"Select a local GT99 directory");
        for(var d=new DirectoryInfo(root);d!=null;d=d.Parent)Check((d.Attributes&FileAttributes.ReparsePoint)==0,"Linked install");
    }
    string Local(string name){
        string p=root;
        foreach(var item in name.Split('/')){
            Check(item!="" && item!="." && item!=".." && item.IndexOfAny(Path.GetInvalidFileNameChars())<0,"Invalid path");
            p=Path.Combine(p,item);
            try{Check((File.GetAttributes(p)&FileAttributes.ReparsePoint)==0,"Linked path "+item);}
            catch(FileNotFoundException){}catch(DirectoryNotFoundException){}
        }
        return p;
    }
    byte[] Read(string name,long max) {
        var f=new FileInfo(Local(name));
        Check(f.Exists&&f.Length<=max,"Missing or oversized "+name+". Check installed titles and files.");
        return File.ReadAllBytes(f.FullName);
    }
    void Track(string file,byte[] bytes=null){
        var f=new FileInfo(Local(file));
        Check(f.Exists && f.Length>0 && f.Length<=268435456,"Missing or invalid "+file);
        checks[file]=new Stamp{size=(int)f.Length,time=f.LastWriteTimeUtc.ToFileTimeUtc(),bytes=bytes??new byte[0]};
    }
    void Verify(string file,string sha){
        if(!checks.ContainsKey(file))Track(file);
        var c=checks[file];var b=Read(file,268435456);
        Check(Hash(b)==sha && new FileInfo(Local(file)).LastWriteTimeUtc.ToFileTimeUtc()==c.time,
              "Different or changed "+file+". Use matching content or adapt the editable JSON in Studio and re-export.");
    }
    void Put(string name,byte[] data,bool replace=false,string expected=null){
        string dest=Local(name);
        if(!replace && File.Exists(dest)){
            Check(Hash(Read(name,data.Length))==Hash(data),"Existing file mismatch "+name);return;
        }
        string tmp=Local(Home+Guid.NewGuid().ToString("N")+".part");
        using(var f=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            f.Write(data,0,data.Length);f.Flush(true);
        }
        Check(Hash(File.ReadAllBytes(tmp))==Hash(data),"Staging readback failed");
        if(expected!=null)Check(Hash(Read(name,70000000))==expected,"Game changed during installation");
        if(replace && File.Exists(dest))File.Replace(tmp,dest,null);
        else File.Move(tmp,dest);
    }
    const string Previous="e15cb09690ed429a0cd286b340248af920428560ad1b056237d2c0e3c3848479";
    const string PreviousReader="0ffe7a8e916fee74853e3521fdaaf6d70a06a7a238749af41d13511d24b8dcfc";
    const string Reader=Home+"Reader.exe", Status=Home+"status.txt";
    const string Head="GT99LAB/1 ";
    static byte[] Self()=>File.ReadAllBytes(System.Reflection.Assembly.GetExecutingAssembly().Location);
    void Installed(string id,byte[] current){
        string record=Home+id+".installed";
        Check(File.Exists(Local(record)) && Encoding.ASCII.GetString(Read(record,1000000)).StartsWith(Head+id+(id==Previous?"\nRC7\n":"\nRC8\n"),StringComparison.Ordinal)
            && Encoding.ASCII.GetString(current,752,6)==".rival" && Encoding.ASCII.GetString(current,792,7)==".events"
            && Encoding.ASCII.GetString(current,832,7)==".reader","Unknown game.exe. Restore prior patches with their matching tool first. Original Windows 0.9.3 required.");
    }
    void Ledger(){
        var ledger=Encoding.ASCII.GetString(Read(History,1000000)).Split('\n');
        Check(ledger.Length>=2 && ledger[0]=="GT99LAB/1" && ledger.Last()=="","Bad ID ledger");
        foreach(var entry in ledger.Skip(1).Take(ledger.Length-2)){
            Check(Match(entry,"gtl-event-custom-[a-z0-9-]{1,47} pack-[a-z0-9-]{1,64} [0-9a-f]{64}"),"Invalid ID history");
            history.Add(entry.Split(' ')[0],entry.Substring(entry.IndexOf(' ')+1));
        }
    }
    void Shared(){
        Verify("content/game/game.ovf",GameVolume);
        Verify("content/game/index.ovi","7220a4f50d1b3b964e5f4ca136caf1e86f6274c15afcbbcbd6c2c2e9a08df1fd");
        Check(File.Exists(Local("content/gt2/gt2/index.ovi")),"GT2 career content required.");
        if(!File.Exists(Local("game.cfg")))return;
        foreach(var row in Encoding.UTF8.GetString(Read("game.cfg",1048576)).Split('\n')){
            var cells=row.Trim().Split('=');
            if(cells[0].Trim()=="mixed-fields")Check(cells.Length==2 && cells[1].Trim()=="on","Set mixed-fields = on in GT99.");
            if(cells[0].Trim()=="debug-grid")Check(cells.Length==2 && cells[1].Trim()=="standard","Set debug-grid = standard in GT99.");
        }
    }
    string Run(string command){
        Check(command=="install"||command=="restore","Use install or restore");
        Check(Process.GetProcessesByName("game").Length==0,"Close GT99 first.");
        string exe="game.exe";
        var current=Read(exe,70000000);
        var old=Hash(current);
        bool pristine=old==Original;
        if(!pristine)Installed(old,current);
        if(pristine && command=="restore")return "Original game.exe already present.";
        var stock=pristine?current:Read(Backup,57074688);
        Check(Hash(stock)==Original,"Missing or damaged original backup. Reinstall official 0.9.3.");
        Check(root.Length<=180,"Choose a shorter installation path.");
        if(command=="install"){
            Shared();
            Directory.CreateDirectory(Local("EVENTS"));Directory.CreateDirectory(Local("EVENTS/GT99LAB"));
        }
        using(var l=new FileStream(Local(Home+"sync.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
            var self=Self();
            if(command=="restore"){
                Put(exe,stock,true,old);
                Check(Hash(Read(exe,57074688))==Original,"Restore readback failed");
                if(File.Exists(Local(Reader)) && new FileInfo(Local(Reader)).Length<=1000000 &&
                   Hash(Read(Reader,1000000))==(old==Previous?PreviousReader:Hash(self)))File.Delete(Local(Reader));
                return "Restored original 0.9.3. Packs, ID history and backup retained.";
            }
            if(File.Exists(Local(Backup))){
                Check(Hash(Read(Backup,57074688))==Original,"Invalid original backup");
                Check(File.Exists(Local(History)),"Missing ID history. Recover EVENTS/GT99LAB from backup first.");
            }
            if(File.Exists(Local(History)))Ledger();
            else Put(History,Ascii("GT99LAB/1\n"));
            Check(!File.Exists(Local(Reader+".config")),"Unexpected Reader.exe.config. Use a clean installation.");
            if(old==Previous){
                Check(Hash(Read(Reader,1000000))==PreviousReader,"Repair or restore with RC7 first.");
                return "Compatible RC7 Player already installed. Drop exported JSON into EVENTS.";
            }
            byte[] output=Build(stock,self);
            string id=Hash(output);
            Check(pristine || old==id,"A different Player release is installed. Restore it first.");
            Put(Backup,stock);
            Put(Reader,self);
            Put(Home+id+".installed",Ascii(Head+id+"\nRC8\n"));
            if(pristine)Put(exe,output,true,old);
            Check(Hash(Read(exe,70000000))==id,"Readback failed. Keep the verified backup.");
            return "Installed. Drop exported JSON files into EVENTS. Start game.exe normally. Open Leagues > Custom Events.";
        }
    }
    // Boot data moves through a private, anonymous mapping inherited by this
    // process alone. Never deserialize a previous launch's intermediate data.
    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    static extern IntPtr MapViewOfFile(IntPtr section,uint access,uint high,uint low,UIntPtr size);
    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    static extern bool UnmapViewOfFile(IntPtr address);
    static int Startup(string token){
        if(!Match(token,"[A-F0-9]{16}"))return 1;
        var path=System.Reflection.Assembly.GetExecutingAssembly().Location;
        var d=Directory.GetParent(path);
        if(d==null || d.Parent==null || d.Parent.Parent==null)return 1;
        var p=new Player(d.Parent.Parent.FullName);
        if(!String.Equals(path,p.Local(Reader),StringComparison.OrdinalIgnoreCase))return 1;
        var ptr=MapViewOfFile(new IntPtr(Int64.Parse(token,NumberStyles.HexNumber)),2,0,0,new UIntPtr(Capacity));
        if(ptr==IntPtr.Zero)return 1;
        try{
            using(var l=new FileStream(p.Local(Home+"sync.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
                var log=new StringBuilder(DateTime.UtcNow.ToString("u")+"    GT99LAB Player 0.1.0-rc.8\n");
                try{
                    byte[] data=p.Discover(log);
                    p.Put(Status,Encoding.UTF8.GetBytes(log.ToString()),true);
                    if(data==null)return 0;
                    Check(data.Length==Capacity,"Bad session size");
                    System.Runtime.InteropServices.Marshal.Copy(data,0,ptr,data.Length);
                    return 27;
                }catch(Exception err){
                    log.AppendLine("STOCK   "+err.Message);
                    p.Put(Status,Encoding.UTF8.GetBytes(log.ToString()),true);return 1;
                }
            }
        }finally{UnmapViewOfFile(ptr);}
    }
    byte[] Discover(StringBuilder log){
        var files=Directory.EnumerateFiles(Local("EVENTS")).Where(path=>String.Equals(Path.GetExtension(path),".json",StringComparison.OrdinalIgnoreCase)).Take(129).ToArray();
        Check(files.Length<=128,"Too many files in EVENTS. Keep at most 128 JSON files.");
        if(files.Length==0){log.AppendLine("STOCK   No JSON packs in EVENTS.");return null;}
        var stock=Read(Backup,57074688);
        Check(Hash(stock)==Original,"Damaged backup. Restore from a clean copy.");
        Shared();Ledger();
        var selected=new List<Rows>();
        byte[] ready=null;
        Player accepted=null;
        // Reconstruct a bounded candidate from scratch. A rejected file cannot
        // reserve an ID or leave partially populated route, slot or paint tables.
        foreach(var path in files.OrderBy(f=>f,StringComparer.OrdinalIgnoreCase)){
            string name=Path.GetFileName(path);
            try{
                Check(selected.Count<6,"Six active packs already. Move unwanted JSON files out of EVENTS.");
                var next=Decode(Read("EVENTS/"+name,2000000));
                var candidate=new Player(root);
                candidate.Stock(stock);
                foreach(var entry in history)candidate.history.Add(entry.Key,entry.Value);
                foreach(var pack in selected.Concat(new[]{next})){
                    pack.pos=0;candidate.Pack(pack);
                }
                var session=candidate.Data(stock);
                foreach(var item in candidate.checks){
                    var info=new FileInfo(Local(item.Key));
                    Check(info.Exists && info.Length==item.Value.size && info.LastWriteTimeUtc.ToFileTimeUtc()==item.Value.time,"Content changed while loading. Restart GT99.");
                }
                log.AppendLine("ACTIVE  "+name+"    "+candidate.names.Last()+"   "+candidate.counts.Last()+" event(s)");
                selected.Add(next);accepted=candidate;ready=session;
            }catch(Exception err){
                string why=err.Message.Replace('\r',' ').Replace('\n',' ');
                log.AppendLine("SKIP    "+name+"    "+why.Substring(0,Math.Min(320,why.Length)));
            }
        }
        if(accepted==null){log.AppendLine("STOCK   No compatible packs.");return null;}
        if(accepted.history.Count!=history.Count){
            var ledger=Ascii("GT99LAB/1\n"+String.Concat(accepted.history.OrderBy(x=>x.Key,StringComparer.Ordinal).Select(x=>x.Key+" "+x.Value+"\n")));
            Check(ledger.Length<=1000000,"Progress history full");
            Put(History,ledger,true);
        }
        log.AppendLine("READY   "+accepted.routes.Count+" event(s), "+accepted.offsets.Count+" fitted rivals");
        return ready;
    }


    [STAThread]
    static int Main(string[] args){
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        if(args.Length>0){
            try{
                if(args.Length==2 && args[0]=="--events")return Startup(args[1]);
                Check(args.Length==2,"Player install|restore <folder>");Console.WriteLine(new Player(args[1]).Run(args[0]));return 0;}
            catch(Exception ex){Console.Error.WriteLine(ex.Message);return 1;}
        }
        if(Path.GetFileName(System.Reflection.Assembly.GetExecutingAssembly().Location).Equals("Reader.exe",StringComparison.OrdinalIgnoreCase))return 1;
        Application.EnableVisualStyles();
        var form=new Form{Text="GT99LAB Player   /   0.1.0-rc.8",Font=new Font("Segoe UI",10),ClientSize=new Size(650,366),FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,StartPosition=FormStartPosition.CenterScreen};
        var view=new FlowLayoutPanel{AutoScroll=true,Dock=DockStyle.Fill,Padding=new Padding(20),BackColor=Color.FromArgb(21,28,40),ForeColor=Color.White};
        form.Controls.Add(view);
        var path=new TextBox{Width=454,ReadOnly=true};
        var status=new Label{Width=590,Height=125,ForeColor=Color.LightSkyBlue,Text="Select game.exe, then Install. Keep a separate backup of your career. Only use trusted packs."};
        Action<string,Action> button=(label,action)=>{
            var b=new Button{Text=label,Width=144,Height=34,FlatStyle=FlatStyle.Flat,ForeColor=Color.White};
            b.Click+=(s,e)=>{try{form.UseWaitCursor=true;action();}catch(Exception err){status.Text=err.Message;}finally{form.UseWaitCursor=false;}};
            view.Controls.Add(b);
        };
        view.Controls.Add(new Label{Text="GT99LAB    //    EVENT PLAYER     •     GT99 0.9.3",Width=594,Height=40,Font=new Font("Segoe UI",15,FontStyle.Bold)});
        view.Controls.Add(path);
        button("Select game.exe",()=>{using(var d=new OpenFileDialog{Filter="GT99|game.exe",Title="Select GT99 0.9.3 game.exe"})if(d.ShowDialog()==DialogResult.OK)path.Text=d.FileName;});
        view.Controls.Add(new Label{Text="Install once. Drop pack JSONs into EVENTS and start GT99 normally.\nLeagues → Custom Events     /     View report for skipped packs.",Width=590,Height=62,Padding=new Padding(0,8,0,0)});
        Action<string> run=cmd=>{
            Check(path.Text.Length>0,"Select game.exe first.");
            if(MessageBox.Show((cmd=="install"?"Back up game.exe and install automatic JSON loading?":"Restore the original executable?")+"\n"+path.Text,"GT99LAB",MessageBoxButtons.OKCancel)!=DialogResult.OK)return;
            status.Text=new Player(path.Text).Run(cmd);
        };
        button("Install",()=>run("install"));
        button("Open EVENTS",()=>{Check(path.Text.Length>0,"Select game.exe first.");var d=new Player(path.Text).Local("EVENTS");Check(Directory.Exists(d),"Install first.");Process.Start(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"explorer.exe"),"\""+d+"\"");});
        button("View report",()=>{
            Check(path.Text.Length>0,"Select game.exe first.");
            var p=new Player(path.Text);
            string content=Encoding.UTF8.GetString(p.Read(Status,128000));
            using(var report=new Form{Text="GT99LAB   /   Last launch",ClientSize=new Size(700,360),StartPosition=FormStartPosition.CenterParent}){
                report.Controls.Add(new TextBox{Dock=DockStyle.Fill,Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Text=content.Replace("\n",Environment.NewLine)});
                report.ShowDialog(form);
            }
        });
        button("Restore",()=>run("restore"));
        view.Controls.Add(status);
        Application.Run(form);return 0;
    }
}


