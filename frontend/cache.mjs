import {readdirSync,writeFileSync} from "node:fs"
import {createHash} from "node:crypto"
const files=["/","/site.webmanifest","/icon.svg",...readdirSync("dist/assets").map(name=>"/assets/"+name)]
const version="warningloop-"+createHash("sha256").update(JSON.stringify(files)).digest("hex").slice(0,16)
writeFileSync("dist/sw.js",`
const version=${JSON.stringify(version)}, files=${JSON.stringify(files)}
self.addEventListener("install",e=>e.waitUntil(caches.open(version).then(c=>c.addAll(files))))
self.addEventListener("activate",e=>e.waitUntil((async()=>{
 for(const key of await caches.keys())if(key.startsWith("warningloop-")&&key!==version)await caches.delete(key)
 await self.clients.claim()
})()))
self.addEventListener("fetch",e=>{
 const u=new URL(e.request.url)
 if(e.request.method==="GET"&&u.origin===location.origin&&files.includes(u.pathname))
 e.respondWith(caches.open(version).then(async c=>(await c.match(u.pathname))||fetch(e.request)))
})`)
