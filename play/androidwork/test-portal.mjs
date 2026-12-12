import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const code=readFileSync(process.argv[2],'utf8');
const status=readFileSync(new URL('portal-status.js',import.meta.url),'utf8');
const root='https://naruto-pt.oasgames.com/main.html';
const target='https://cdnnaruto-pt.oasgames.com/PT_NarutoAlpha9.44Build300/entry.swf';
let entry,ready=false,failed=false;
const sent=[];
const game={getAttribute:n=>n==='data'?entry:'',querySelectorAll:()=>[]};
const context={
    location:new URL(root),URL,document:{baseURI:root,querySelectorAll:()=>[game],addEventListener:()=>{}},
    navigator:{},addEventListener(){},setInterval(){},clearInterval(){},
    getUin:()=>ready?12:null,getCookie:()=>ready?'fixture':null,
    NarutoAirNative:{browserCallback(){},capture(v){if(failed)throw new Error('transient');sent.push(JSON.parse(v));}}
};
context.window=context;
vm.createContext(context);
entry=target;
vm.runInContext(code,context);
assert.equal(sent.length,0);
assert.equal(Object.keys(context.__naSafeCaptured).length,0);
ready=true;
for (entry of ['blank.swf','https://invalid.example/entry.swf',target.replace('.com/','.com.other/'),target.replace('entry.swf','module.swf')])context.__naSafeScan();
assert.equal(sent.length,0);
entry=target.replace('https:','http:');
failed=true;context.__naSafeScan();assert.equal(sent.length,0);
failed=false;context.__naSafeScan();context.__naSafeScan();
assert.equal(sent.length,1);assert.equal(sent[0].swf,target);assert.equal(sent[0].browser.ready,true);
console.log('PASS WebView: sessão tardia, domínio, SWF provisório, falha transitória, HTTPS e entrega única.');
const visible={getClientRects:()=>[{}]};
let nodes=[],frame=null,password=null;
const portal={location:new URL('https://naruto.narutowebgame.com/pt/serverlist/'),URL,
 document:{readyState:'complete',querySelectorAll:()=>nodes,querySelector:q=>q.startsWith('iframe')?frame:password},
 getComputedStyle:()=>({visibility:'visible'})};
portal.window=portal;portal.top=portal;vm.createContext(portal);
const state=()=>vm.runInContext(status,portal);
assert.equal(state(),'waiting');
password=visible;assert.equal(state(),'form');
nodes=[{...visible,textContent:'Sair',matches:()=>false}];assert.equal(state(),'signed');
nodes[0].getClientRects=()=>[];assert.equal(state(),'form');
frame={...visible,src:root};assert.equal(state(),'server');
frame.src='https://example.com/naruto-pt.oasgames.com/';assert.equal(state(),'form');
console.log('PASS Portal: sem confirmação, formulário, sessão visível, botão oculto e janela de jogo.');
