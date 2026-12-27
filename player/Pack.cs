using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Globalization;
using System.Collections.Generic;
using System.Text.RegularExpressions;

partial class Player {
    readonly HashSet<string> parts=new HashSet<string>(new StreamReader(Resource("allowed")).ReadToEnd().Split('\n'));
    readonly Dictionary<string,string> history=new Dictionary<string,string>();
    readonly HashSet<string> packIds=new HashSet<string>(),tags=new HashSet<string>(),countries=new HashSet<string>();
    readonly HashSet<string> reserved=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    readonly Dictionary<string,string> titles=new Dictionary<string,string>();
    readonly HashSet<string> required=new HashSet<string>();
    readonly HashSet<string> supplied=new HashSet<string>();
    static bool Match(string s,string p) => Regex.IsMatch(s,@"\A(?:"+p+@")\z",RegexOptions.CultureInvariant);
    static int Num(string s,int min,int max) {
        int n;
        Check(Match(s,"0|[1-9][0-9]{0,8}") && Int32.TryParse(s,out n),"Invalid integer");
        n=Int32.Parse(s,CultureInfo.InvariantCulture);
        Check(min<=n && n<=max,"Number outside "+min+" to "+max);
        return n;
    }
    static decimal Pace(string s){
        Check(Match(s,@"[1-9]\d{0,2}(\.\d{1,2})?"),"Invalid pace");
        return Decimal.Parse(s,CultureInfo.InvariantCulture);
    }
    static void Label(string name,int n){
        Check(name.Length>0 && name.Length<=n && name.Trim()==name,"Invalid display name");
    }
    void Stock(byte[] raw){
        foreach(var row in Encoding.UTF8.GetString(raw,47251168,48474).Split('\n')){
            var v=row.TrimEnd('\r').Split('\t');
            if(v[0]=="tag")tags.Add(v[1]);
            if(v[0]=="rule" && v[1]=="countries")countries.UnionWith(v.Skip(2));
            if(v[0]=="event" && v[3]=="open")reserved.Add(v[4]);
        }
    }
    void Require(string type,string id){
        Check(Match(id,"gt[1-4]-[A-Za-z0-9_-]{1,90}"),"Invalid "+type+" ID");
        required.Add(type+"/"+id);
    }
    readonly Dictionary<string,string> indexed=new Dictionary<string,string>(StringComparer.Ordinal);
    void Index(string game,string digest){
        Check(Match(game,"gt[1-4]") && Match(digest,"[a-f0-9]{64}"),"Invalid title");
        if(titles.ContainsKey(game)){
            Check(titles[game]==digest,"Packs need different "+game+" editions");return;
        }
        string prefix="content/"+game+"/"+game+"/";
        Verify(prefix+"index.ovi",digest);
        titles.Add(game,digest);
        var data=Read(prefix+"index.ovi",67108864);
        Check(data.Length>=64 && Encoding.ASCII.GetString(data,0,8)=="OVOLIDX2" && BitConverter.ToInt32(data,8)==2 &&
              Hash(data)==digest,"Invalid "+game+" index");
        int count=BitConverter.ToInt32(data,20);
        long end=BitConverter.ToInt64(data,48);
        Check(count>0 && count<=100000 && end>=64 && end+count*50<=data.Length &&
              end==BitConverter.ToInt64(data,40)+88L*BitConverter.ToInt32(data,16),"Bad OVol directory");
        int pos=(int)end;
        for(int i=0;i<count;i++){
            int n=BitConverter.ToUInt16(data,pos);pos+=2;
            Check(n>0 && n<=512 && pos+n+48<=data.Length,"Truncated OVol directory");
            var key=Encoding.UTF8.GetString(data,pos,n);pos+=n;
            var hash=BitConverter.ToString(data,pos+16,32).Replace("-","").ToLowerInvariant();
            pos+=48;
            indexed.Add(prefix+key,hash);
        }
        Check(pos==data.Length,"Unexpected OVol index trailer");
        foreach(var path in new[]{"catalog/catalog.ovf","career.ovf","menu.ovf","classic.ovf","base.ovf"}){
            if((path=="classic.ovf"||path=="base.ovf") && game!="gt2" && !indexed.ContainsKey(prefix+path))continue;
            Check(indexed.ContainsKey(prefix+path),"Incomplete "+game+" index. Repair the title in GT99.");
            Verify(prefix+path,indexed[prefix+path]);
        }
    }
    void Rule(string[] v){
        Check(v.Length>=3 && v.Distinct().Count()==v.Length,"Empty or duplicate rule values");
        var key=v[1];var val=v[2];
        if(key=="cars"){foreach(var c in v.Skip(2))Require("cars",c);return;}
        if(key=="tags"||key=="not_tags"||key=="countries"){
            Check(v.Skip(2).All((key=="countries"?countries:tags).Contains),"Unknown tag or country");return;
        }
        Check(v.Length==3,"Invalid rule arity");
        switch(key){
            case "car_kind":Check(val=="road"||val=="race",key);break;
            case "drivetrain":Check(Match(val,"FF|FR|MR|4WD"),key);break;
            case "aspiration":Check(val=="na"||val=="turbo",key);break;
            case "tires_max":Check(val=="normal"||val=="sports",key);break;
            case "tuning":Check(val=="none"||val=="racing_modification",key);break;
            case "tyres_fitted":Num(val,1,6);break;
            case "rm_converted":Check(val=="1",key);break;
            case "weight_min_kg":case "weight_max_kg":case "power_min":case "power_max":
            case "length_max_mm":case "year_min":case "year_max":Num(val,1,99999);break;
            default:throw new InvalidDataException("Unknown entry rule "+key);
        }
    }
    static readonly Dictionary<string,string> tyres=new Dictionary<string,string>{
        {"TSP","sports"},{"THD","hard"},{"TMD","medium"},{"TSF","soft"},{"TSS","super_soft"}};
    void Slot(string[] s) {
        Check(s.Length>=13 && s.Length<=28 && offsets.Count<180,"Invalid slot");
        string c=s[1],body=s[2];bool rm=body!=c;
        Require("cars",c);Require("cars",body);
        Check(c.Length>=9 && c.Length<=12 && c.Length==body.Length,"Unknown model format");
        int ps=Num(s[3],1,99999), kg=Num(s[4],1,99999), af=Num(s[5],0,65535),ar=Num(s[6],0,65535);
        int component=Num(s[7],0,65535), f=Num(s[8],0,255),r=Num(s[9],0,255);
        Check(Match(s[10],"-|(?:[0-9a-f]{2}){1,32}"),"Invalid paints");
        var paints=s[10]=="-"?new byte[0]:Enumerable.Range(0,s[10].Length/2).Select(i=>Convert.ToByte(s[10].Substring(2*i,2),16)).ToArray();
        if(rm){
            var id=String.Join(" ",new[]{c,body,s[7],s[8],s[9],s[10]});
            Check(parts.Contains(Hash(Ascii(id))),"Unsupported RM selector or paint mapping for "+c+". Use the verified edition or isolated mode.");
            if(paints.Length==2){
                var w=new BinaryWriter(paint);w.Write((byte)c.Length);Pad(w,c,11);Pad(w,body,11);w.Write(paints);
            }
            paints=new byte[0];
        } else {
            Check(component+f+r==0 && paints.Distinct().Count()==paints.Length,"Unexpected road parameters");
            Check(c.StartsWith("gt2-")?paints.All(x=>x>=32 && x<=126):paints.Select((x,i)=>x==i).All(v=>v),"Bad paint order");
        }
        var serials=s.Skip(12).ToArray();
        Check(serials.All(p=>parts.Contains(p)&&p.Contains("-")) && serials.Distinct().Count()==serials.Length,"Unknown or duplicate part serial");
        var compounds=serials.Select(p=>p.Split('-')[1]).Where(tyres.ContainsKey).ToArray();
        Check(compounds.Length<=1 && (compounds.Length==0?"normal":tyres[compounds[0]])==s[11],"Tyre mismatch");
        int i=offsets.Count;offsets.Add((int)kits.Position);
        var a=new BinaryWriter(kits);ShortText(a,c);a.Write((byte)paints.Length);a.Write(paints);
        a.Write((byte)(serials.Length+1));foreach(string p in serials)ShortText(a,p);
        ShortText(a,"GTXGRID1"+(char)(65+i/16)+(char)(65+i%16));
        var slot=new BinaryWriter(slots);
        slot.Write((byte)(rm?1:0));slot.Write((byte)c.Length);slot.Write((ushort)0);Pad(slot,c,12);Pad(slot,body,12);
        slot.Write(ps);slot.Write(kg);slot.Write(af);slot.Write(ar);
        slot.Write(new byte[28]);slot.Write((ushort)component);slot.Write(new byte[52]);slot.Write((byte)f);slot.Write((byte)r);
        slot.Write(new byte[64]);Check(slots.Length==(i+1)*192,"Slot size");
    }
    class Rows {
        public string[][] rows;
        public int pos;
        public bool At(string k)=>pos<rows.Length && rows[pos][0]==k;
        public string[] Take(string k,int n=0){
            Check(At(k) && (n==0||rows[pos].Length==n),"Expected "+k+" on line "+(pos+1));
            return rows[pos++];
        }
        public string Slice(int first)=>String.Join("\n",rows.Skip(first).Take(pos-first).Select(v=>String.Join("\t",v)));
    }
    void Pack(Rows q) {
        var h=q.Take("GT99LAB/1",4);string pack=h[2],page=h[3];Label(page,24);
        Check(h[1]=="093" && Match(pack,"pack-[a-z0-9-]{1,64}") && packIds.Add(pack) && reserved.Add(page),"Duplicate or invalid pack ID, version or page "+page);
        names.Add(page);required.Clear();supplied.Clear();
        var installed=new HashSet<string>();
        while(q.At("index")){
            var v=q.Take("index",3);Check(installed.Add(v[1]),"Duplicate index");Index(v[1],v[2]);
        }
        while(q.At("cars")||q.At("courses")){
            var v=q.Take(q.At("cars")?"cars":"courses",3);var id=v[1];
            Check(Match(id,"gt[1-4]-[A-Za-z0-9_-]{1,90}") && installed.Contains(id.Substring(0,3)) &&
                  supplied.Add(v[0]+"/"+id) && Match(v[2],"[0-9a-f]{64}"),"Invalid content dependency "+id);
            string g=id.Substring(0,3);string path="content/"+g+"/"+g+"/"+v[0]+"/"+id+".ovf";
            Check(indexed.ContainsKey(path) && indexed[path]==v[2],"Missing or incompatible "+id+" in "+g+" index. Adapt in Studio and re-export.");
            Verify(path,v[2]);
        }
        q.Take("league",1);
        var ids=new List<string>();var grids=new Dictionary<string,int>();var rounds=new Dictionary<string,int>();
        var definitions=new Dictionary<string,string>();
        while(q.At("event")){
            int start=q.pos;
            var v=q.Take("event",5);string id="gtl-event-"+v[1];Label(v[2],48);
            Check(Match(id,"gtl-event-custom-[a-z0-9-]{1,47}")&&v[3]=="open"&&v[4]==page&&
                  routes.Count+ids.Count<12&&!routes.ContainsKey(id)&&!ids.Contains(id),"Duplicate ID or more than 12 events at "+id);
            ids.Add(id);
            bool gated=false;
            if(q.At("rule")&&q.rows[q.pos].Length>1&&q.rows[q.pos][1]=="requires_win"){
                string prev=q.Take("rule",3)[2];
                Check(rounds.ContainsKey(prev)&&rounds[prev]==1 && q.Take("rule",3).SequenceEqual(new[]{"rule","requires_place","1"}),"Invalid win dependency");
                gated=true;
            }
            var keys=new HashSet<string>();
            while(q.At("rule")){
                var rule=q.Take("rule");Rule(rule);Check(keys.Add(rule[1]),"Duplicate rule");
            }
            Check(!(keys.Contains("tires_max")&&keys.Contains("tyres_fitted")),"Conflicting tyre rules");
            if(q.At("part-tier"))Num(q.Take("part-tier",2)[1],0,5);
            int grid=Num(q.Take("grid",2)[1],6,16);Check(new[]{6,8,10,12,16}.Contains(grid),"Invalid grid");grids[id]=grid;
            Check(Match(q.Take("level",2)[1],"b|a|ic|ib|ia|s"),"Invalid level");q.Take("apart",1);
            v=q.Take("pace",3);Check(Pace(v[1])<=Pace(v[2])&&Pace(v[2])<=999,"Invalid pace");
            int count=0;
            while(q.At("race")){
                v=q.Take("race",3);Num(v[1],1,255);Require("courses",v[2]);count++;
            }
            Check(count>=1&&count<=10&&(!gated||count==1),"Invalid round count");rounds.Add(id,count);
            foreach(string s in q.Take("pays",7).Skip(1))Num(s,0,500000);
            if(count>1)Num(q.Take("title",2)[1],1,500000);
            if(q.At("prize"))Require("cars",q.Take("prize",2)[1]);
            league.Add(q.Slice(start));definitions[id]=q.Slice(start+1);
        }
        Check(ids.Count>0,"Empty event pack");pages.Add(ids[0]);counts.Add(ids.Count);
        foreach(string id in ids){
            int start=q.pos;var f=q.Take("field",3);int count=grids[id]-1;
            Check(f[1]==id&&(f[2]=="native"||f[2]=="fitted"),"Missing field for "+id);
            if(f[2]=="native")routes[id]=count==5?"V":"V"+count.ToString("D2");
            else{
                for(int i=0;i<count;i++)Slot(q.Take("slot"));
                routes[id]=String.Concat(Enumerable.Range(offsets.Count-count,count).Reverse().Select(n=>n.ToString("D3")));
            }
            string signature=pack+" "+Hash(Ascii(definitions[id]+"\n"+q.Slice(start)));
            Check(!history.ContainsKey(id)||history[id]==signature,"Progress belongs to a different event with ID "+id+". Assign a new stable event ID in Studio.");
            history[id]=signature;
        }
        Check(q.pos==q.rows.Length,"Unknown pack record");
        foreach(string k in required)Check(supplied.Contains(k),"Missing dependency "+k);
    }
}

