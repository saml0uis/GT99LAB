using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Reflection;

partial class Player {
    const int Start = 0x3683000, ReaderRva = Start+0x140000, Capacity=0x136000;
    readonly MemoryStream bank = new MemoryStream();
    readonly MemoryStream kits = new MemoryStream();
    readonly MemoryStream paint = new MemoryStream();
    readonly MemoryStream slots = new MemoryStream();
    readonly List<int> offsets = new List<int>();
    readonly List<string> pages = new List<string>();
    readonly List<string> names = new List<string>();
    readonly List<int> counts = new List<int>();
    readonly List<string> league = new List<string>();
    readonly Dictionary<string,string> routes = new Dictionary<string,string>();
    static Stream Resource(string name) => Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    static byte[] Ascii(string s) => Encoding.ASCII.GetBytes(s);
    static byte[] Wide(string s) => Encoding.Unicode.GetBytes(s+"\0");
    static void Pad(BinaryWriter w,string s,int size) {
        w.Write(Ascii(s)); w.Write(new byte[size-s.Length]);
    }
    static void ShortText(BinaryWriter w,string s) {
        Check(s.Length>=1 && s.Length<=100,"Invalid field identifier");
        w.Write((byte)s.Length);w.Write(Ascii(s));
    }
    void Route(BinaryWriter w,string name,string value) {
        Check(name.Length<=64 && value.Length<=384,"Route overflow");
        long next=bank.Position+1024;
        w.Write(Wide(name));bank.Position+=132-(name.Length+1)*2;
        w.Write(Wide(value));bank.Position=next;
    }
    static string Quote(string s) => "\""+s.Replace("\\","\\\\").Replace("\"","\\\"")+"\"";
    static string Tile(string id,string name,string subtitle,int y,bool open) {
        return "{\"id\":\""+id+"\",\"name\":"+Quote(name)+",\"title\":["+Quote(name)+"],\"title_style\":\"tile-title\",\"sub\":["+Quote(subtitle)+"],\"fill\":\"photo\",\"rect\":[0,"+y+",1400,110],"+
            (open?"\"opens\":\"Custom Events\"":"\"screen\":\"events-open\"")+
            ",\"pictures\":[{\"kind\":\"art\",\"id\":\"tile.events\",\"titles\":[\"gt4\",\"gt2\",\"gt1\"]}],\"picture_fill\":\"scrim\"}";
    }
    static string Count(int i,string s) => i+" "+s+(i==1?"":"s");
    void Menu(BinaryWriter w) {
        // Copy spans of the verified decoded rsVO menu at run time.
        bank.Position=0x34004;
        int cursor=0, length=26053;
        Action<int,int,string> splice=(at,skip,s)=>{
            w.Write(at-cursor);w.Write(skip);w.Write(s.Length);w.Write(Ascii(s));
            cursor=at+skip;length+=s.Length-skip;
        };
        int[] rects={9819,10252,10637,11008,11437,11859};
        for(int i=0;i<6;i++)splice(rects[i],i==0?17:19,"[0,"+(118*i)+",1400,110]");
        splice(12179,0,","+Tile("custom-events","Custom Events",Count(names.Count,"event pack"),708,true));
        var tiles=names.Select((name,i)=>Tile("custom-pack-"+(i+1),name,Count(counts[i],"event"),128*i,false));
        splice(16560,0,",{\"name\":\"Custom Events\",\"parent\":\"Leagues\",\"ghost\":\"CUSTOM\",\"tiles\":["+String.Join(",",tiles)+"]}");
        splice(26053,0,"");
        Check(bank.Position<=0x36000,"Menu is too large");
        bank.Position=0x34000;w.Write(length);
    }
    byte[] Data(byte[] stock) {
        var w=new BinaryWriter(bank);
        int prefix=4+4*offsets.Count;
        w.Write(offsets.Count);
        foreach(int off in offsets)w.Write(prefix+off);
        w.Write(kits.ToArray());Check(bank.Position<=0x20000,"Grid capacity");
        bank.Position=0x20000;w.Write(slots.ToArray());Check(bank.Position<=0x29000,"Slot capacity");
        bank.Position=0x29000;w.Write(paint.ToArray());w.Write((byte)0);
        Check(bank.Position<=0x30000,"Paint capacity");
        bank.Position=0x30000;
        Route(w,"GT99_PAGES",String.Concat(pages.Select(s=>s.PadRight(64))));
        foreach(var r in routes)Route(w,r.Key,r.Value);
        Menu(w);
        bank.Position=0x36000;
        var extra=Ascii("\n"+String.Join("\n",league)+"\n");
        w.Write(48474+extra.Length);w.Write(stock,47251168,48474);w.Write(extra);
        Check(bank.Position<=Capacity,"League capacity");
        bank.SetLength(Capacity);
        return bank.ToArray();
    }
    static int Align(int n) => (n+511)&~511;
    byte[] Build(byte[] stock,byte[] readerImage) {
        Check(stock.Length==57074688 && Hash(stock)==Original,"Unknown original");
        var data=BitConverter.GetBytes(readerImage.Length).Concat(readerImage).ToArray();
        using(var reader=new BinaryReader(Resource("plan"))){
            int size=reader.ReadInt32(), n=reader.ReadInt32();
            var code=reader.ReadBytes(size);
            var result=new byte[stock.Length+Align(size)+Align(data.Length)+512];
            Buffer.BlockCopy(stock,0,result,0,stock.Length);
            using(var w=new BinaryWriter(new MemoryStream(result))){
                for(int i=0;i<n;i++){
                    int pos=reader.ReadInt32(),len=reader.ReadInt32();
                    foreach(byte required in reader.ReadBytes(len))Check(result[pos++]==required,"Wrong GT99 instruction");
                    w.BaseStream.Position=pos-len;w.Write(reader.ReadBytes(len));
                }
                Check(BitConverter.ToUInt16(stock,134)==9 && BitConverter.ToInt32(stock,208)==0x3673000 &&
                      stock.Skip(752).Take(120).All(v=>v==0),"Unexpected 0.9.3 sections");
                w.BaseStream.Position=134;w.Write((ushort)12);
                w.BaseStream.Position=208;w.Write(ReaderRva+((data.Length+4095)&~4095));
                int header=752, file=stock.Length;
                Action<string,int,int,byte[]> add=(name,rva,flags,raw)=>{
                    w.BaseStream.Position=header;Pad(w,name,8);w.Write(rva==Start?ReaderRva-Start:rva==0x3673000?Start-rva:raw.Length);w.Write(rva);
                    w.Write(Align(raw.Length));w.Write(file);w.Write(new byte[12]);w.Write(flags);
                    w.BaseStream.Position=file;w.Write(raw);header+=40;file+=Align(raw.Length);
                };
                add(".rival",0x3673000,0x60000020,code);
                // Initialized once by the verified reader. Never executable.
                add(".events",Start,unchecked((int)0xc0000040),new byte[4]);
                add(".reader",ReaderRva,0x40000040,data);
            }
            return result;
        }
    }
}

