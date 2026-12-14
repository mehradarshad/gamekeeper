const nodes = {};
const noop = () => {};
class Path2D { ellipse() {} }
const context = new Proxy({}, {get:()=>noop});
class Element {
  constructor(tag){
    this.tag=tag;this.children=[];this.style={setProperty:noop};this.value="";this.textContent="";
  }
  set id(v){nodes[v]=this;}
  setAttribute(k,v){this[k]=v;}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  getContext(){return context;}
  showModal(){this.open=true;}
  close(){this.open=false;this.onclose();}
  addEventListener(){}
  querySelectorAll(){return [];}
  querySelector(){return this.children[0];}
}
const document={
  documentElement:{}, addEventListener:noop,
  createElement:tag=>new Element(tag),
  getElementById:id=>nodes[id]??=new Element(id)
};
const location={search:"?play=1&lang=fa"};
const URLSearchParams=class{ get(k){return k==="play"?"1":null;} };
const window={Telegram:{WebApp:{platform:"test",initData:"signed",ready:noop}},scrollTo:noop};
const setTimeout=noop,clearTimeout=noop,setInterval=noop;
const crypto={getRandomValues:b=>b};
class AbortController {abort(){}}
let requests=[];
let responses=[];
async function fetch(url,options){
  requests.push(JSON.parse(options.body));
  if(!responses.length)throw Error('Missing fixture');
  return {ok:true,json:()=>responses.shift()};
}
const accountFixture = {name:"Ava",lang:"fa",avatar:"spy",points:0,wins:0,losses:0,draws:0,streak:0,best:0,recent:[]};
responses.push({profile: {...accountFixture, name:""}});
