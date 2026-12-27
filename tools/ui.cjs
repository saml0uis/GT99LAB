// Maintainer build. esbuild resolves dependencies from this checkout.
const fs = require("node:fs");
const path = require("node:path");
const dir = process.argv[2];
const root = path.resolve(__dirname,"..");
const modules=path.join(root,"node_modules");
const esbuild=require(path.join(modules,"esbuild"));
const deps = require("../package.json").devDependencies;
for(const [name,version] of Object.entries(deps)){
 if(require(path.join(modules,name,"package.json")).version!==version) throw Error("Wrong "+name+" version");
}
function put(key,data){
 const file=path.join(dir,key);
 fs.mkdirSync(path.dirname(file),{recursive:true});
 fs.writeFileSync(file,data);
}
esbuild.buildSync({
 absWorkingDir:root,entryPoints:["events/src/main.tsx"],bundle:true,jsx:"automatic",
 alias:Object.fromEntries(Object.keys(deps).map(name=>[name,path.join(modules,name)])),
 define:{"process.env.NODE_ENV":'"production"'},legalComments:"inline",minify:true,
 outfile:path.join(dir,"dist/assets/event.js")
});
for(const file of ["events/index.html","events/adapt.html","events/adapt.js",
 ...["index.html","app.js","builder.js","injector.js","components.js","style.css","builder.css"].map(f=>"workshop/"+f)]){
 let data=fs.readFileSync(path.join(root,file),"utf8");
 const t=file.split(".").pop();
 if(t==="html")data=data.replace(/>\s+</g,"><");
 else data=esbuild.transformSync(data,{loader:t,minifySyntax:true,minifyWhitespace:true,minifyIdentifiers:t==="css",legalComments:"inline"}).code;
 put(file.replace("events/","dist/"),data);
}
