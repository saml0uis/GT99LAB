using System;
using System.Collections.Generic;
using System.Text;
using System.Linq;
using System.Globalization;
using System.IO;
using Obj=System.Collections.Generic.Dictionary<string,object>;

partial class Player {
    // Strict, bounded JSON. No CLR type names, date coercion, duplicate keys,
    // locale-dependent numbers, raw byte arrays or general object construction.
    sealed class Json {
        readonly string text;
        int pos,nodes;
        public Json(byte[] input) {text=new UTF8Encoding(false,true).GetString(input).TrimStart('\ufeff');}
        void Space(){while(pos<text.Length && " \n\r\t".IndexOf(text[pos])>=0)pos++;}
        bool Eat(char c){Space();if(pos>=text.Length||text[pos]!=c)return false;pos++;return true;}
        string Str(){
            Check(Eat('"'),"Expected JSON string");
            var s=new StringBuilder();
            while(pos<text.Length){
                char c=text[pos++];
                if(c=='"')return s.ToString();
                Check(c>=32,"Unexpected control character");
                if(c=='\\'){
                    c=text[pos++];
                    if(c=='u'){
                        c=(char)UInt16.Parse(text.Substring(pos,4),NumberStyles.AllowHexSpecifier,CultureInfo.InvariantCulture);pos+=4;
                    }else{
                        int n="\"\\/bfnrt".IndexOf(c);Check(n>=0,"Invalid escape");c="\"\\/\b\f\n\r\t"[n];
                    }
                }
                s.Append(c);
            }
            throw new InvalidDataException("Missing closing quote");
        }
        public sealed class Number { public string raw; }
        object Value(int depth){
            Check(depth<=40 && ++nodes<=130000,"Excessive JSON nesting or item count");
            if(Eat('{')){
                var d=new Obj(StringComparer.Ordinal);
                if(!Eat('}')){
                    do{
                        string k=Str();
                        Check(k.Length<=128 && !d.ContainsKey(k) && Eat(':'),"Bad or duplicate object key");
                        d.Add(k,Value(depth+1));
                    }while(Eat(','));
                    Check(Eat('}'),"Missing }");
                }
                return d;
            }
            if(Eat('[')){
                var list=new List<object>();
                if(!Eat(']')){
                    do{list.Add(Value(depth+1));}while(Eat(','));
                    Check(Eat(']'),"Missing ]");
                }
                return list.ToArray();
            }
            if(pos<text.Length && text[pos]=='"')return Str();
            int first=pos;
            while(pos<text.Length && " \t\r\n,]}".IndexOf(text[pos])<0)pos++;
            var token=text.Substring(first,pos-first);
            switch(token){case "true":return true;case "false":return false;case "null":return null;}
            Check(token.Length<=40 && Match(token,@"-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?"),"Bad JSON value");
            return new Number{raw=token};
        }
        public Obj Read(){var v=Value(0);Space();Check(pos==text.Length && v is Obj,"Expected one JSON pack");return (Obj)v;}
        // Same normalized representation as Studio's ASCII compact json.dumps.
        static string StringValue(string s){
            var b=new StringBuilder("\"");
            foreach(var c in s){
                int i="\"\\\b\f\n\r\t".IndexOf(c);
                if(i>=0)b.Append('\\').Append("\"\\bfnrt"[i]);
                else if(c<32 || c>=127)b.Append("\\u").Append(((int)c).ToString("x4"));
                else b.Append(c);
            }
            return b.Append('"').ToString();
        }
        public static string Canon(object v){
            if(v==null)return "null";
            if(v is string)return StringValue((string)v);
            if(v is bool)return (bool)v?"true":"false";
            if(v is Number)return ((Number)v).raw;
            if(v is object[])return "["+String.Join(",",((object[])v).Select(Canon))+"]";
            var obj=(Obj)v;
            return "{"+String.Join(",",obj.Keys.OrderBy(k=>k,StringComparer.Ordinal).Select(k=>StringValue(k)+":"+Canon(obj[k])))+"}";
        }
    }
    static string Text(object v){
        Check(v is string && ((string)v).All(c=>c>=32&&c<=126),"Non-ASCII native field");
        return (string)v;
    }
    static string Number(object v){Check(v is Json.Number,"Expected numeric field");return ((Json.Number)v).raw;}
    static object[] ListOf(Obj d,string key){Check(d.ContainsKey(key)&&d[key] is object[],"Expected "+key+" array");return (object[])d[key];}
    static void Keys(Obj d,string keys){
        var set=keys.Split(' ');Check(d.Count==set.Length && set.All(d.ContainsKey),"Wrong playback fields. Re-export in Event Studio.");
    }
    static Rows Decode(byte[] input){
        Obj p=new Json(input).Read();
        Check(Text(p["format"])=="gt99-pack/1"&&p.ContainsKey("playback"),"Needs compiled playback. Import the editable JSON into Event Studio and export again.");
        var meta=(Obj)p["playback"];
        Keys(meta,"version target indexes cars courses events sha256");
        Check(Number(meta["version"])=="1"&&Text(meta["target"])=="gt99-windows-0.9.3","Unsupported playback version");
        var checksum=Text(meta["sha256"]);meta.Remove("sha256");
        Check(Hash(Ascii(Json.Canon(p)))==checksum,"Changed or stale JSON. Re-export in Event Studio.");
        string name=Text(p["name"]);
        var rows=new List<string[]>{new[]{"GT99LAB/1","093",Text(p["id"]),name}};
        Check(((Obj)meta["indexes"]).ContainsKey("gt2"),"GT2 career index required");
        foreach(string k in new[]{"indexes","cars","courses"}){
            foreach(var item in (Obj)meta[k])rows.Add(new[]{k=="indexes"?"index":k,Text(item.Key),Text(item.Value)});
        }
        rows.Add(new[]{"league"});
        var events=ListOf(p,"events");var compiled=ListOf(meta,"events");
        Check(events.Length==compiled.Length && events.Length>=1 && events.Length<=12,"Event count mismatch");
        for(int i=0;i<events.Length;i++){
            var ev=(Obj)events[i];var plan=(Obj)compiled[i];
            Keys(plan,"id rules mode slots");
            string id=Text(ev["id"]);
            Check(Match(id,"gtl-event-custom-[a-z0-9-]{1,47}")&&id==Text(plan["id"]),"Event ID mismatch");
            rows.Add(new[]{"event",id.Substring(10),Text(ev["name"]),"open",name});
            if(ev.ContainsKey("requires_win")){
                rows.Add(new[]{"rule","requires_win",Text(ev["requires_win"])});
                rows.Add(new[]{"rule","requires_place","1"});
            }
            foreach(Obj rule in ListOf(plan,"rules")){
                Keys(rule,"key values");
                string key=Text(rule["key"]);
                Check(!key.StartsWith("requires_",StringComparison.Ordinal),"Unexpected unlock override");
                rows.Add(new[]{"rule",key}.Concat(ListOf(rule,"values").Select(Text)).ToArray());
            }
            if(ev["prize"]!=null || ev.ContainsKey("part_tier"))
                rows.Add(new[]{"part-tier",ev.ContainsKey("part_tier")?Number(ev["part_tier"]):"0"});
            rows.Add(new[]{"grid",ev.ContainsKey("grid")?Number(ev["grid"]):"6"});
            rows.Add(new[]{"level",ev.ContainsKey("level")?Text(ev["level"]):"b"});
            rows.Add(new[]{"apart"});
            rows.Add(ev.ContainsKey("pace")?new[]{"pace"}.Concat(ListOf(ev,"pace").Select(Number)).ToArray():new[]{"pace","113","124"});
            foreach(Obj round in ListOf(ev,"rounds"))rows.Add(new[]{"race",Number(round["laps"]),Text(round["track"])});
            rows.Add(new[]{"pays"}.Concat(ListOf(ev,"pays").Select(Number)).ToArray());
            if(ev.ContainsKey("bonus"))rows.Add(new[]{"title",Number(ev["bonus"])});
            if(ev["prize"]!=null)rows.Add(new[]{"prize",Text(ev["prize"])});
            Check(((Obj)ev["ai"])["override"] is bool && (bool)((Obj)ev["ai"])["override"]==(Text(plan["mode"])=="fitted"),"Grid mode mismatch");
        }
        foreach(Obj plan in compiled){
            rows.Add(new[]{"field",Text(plan["id"]),Text(plan["mode"])});
            foreach(Obj k in ListOf(plan,"slots")){
                Keys(k,"car body ps kg aero conversion paints tyres parts");
                var aero=ListOf(k,"aero");var conv=(Obj)k["conversion"];Keys(conv,"selector front rear");
                var paints=ListOf(k,"paints");
                Check(aero.Length==2 && paints.Length<=32,"Invalid aero or paint count");
                string codes=paints.Length==0?"-":String.Concat(paints.Select(x=>Num(Number(x),0,255).ToString("x2")));
                rows.Add(new[]{"slot",Text(k["car"]),Text(k["body"]),Number(k["ps"]),Number(k["kg"]),
                    Number(aero[0]),Number(aero[1]),Number(conv["selector"]),Number(conv["front"]),Number(conv["rear"]),
                    codes,Text(k["tyres"])}.Concat(ListOf(k,"parts").Select(Text)).ToArray());
            }
        }
        Check(rows.Count<=12000,"Pack too large");
        return new Rows{rows=rows.ToArray()};
    }
}
