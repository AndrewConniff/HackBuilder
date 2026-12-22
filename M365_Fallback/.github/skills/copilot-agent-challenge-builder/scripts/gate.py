# Real gating: content is AES-GCM encrypted with a random level key K_L (L = 1..5).
#   Level 1 = Challenge 2 · Level 2 = Challenge 3 · Level 3 = both bonus challenges + the Hack complete page
#   Level 4 = Bonus challenge 1 verified · Level 5 = Bonus challenge 2 verified.
# Each code unwraps a SET of level keys (PBKDF2-SHA256, AAD "lvl"):
#   code after Challenge 1 -> {1}; after Challenge 2 -> {1,2}; after Challenge 3 -> {1,2,3} (opens BOTH bonus pages);
#   after Bonus 1 -> {1,2,3,4}; after Bonus 2 -> {1,2,3,5} ({1,2,3,4,5} when bonus 2 builds on bonus 1); master -> all.
# Content that needs several levels at once (e.g. both bonuses verified) uses SHA-256(K_a || K_b) as its key.
# SALT, CODES, MASTER and the localStorage key come from gate.json (made by new_gate.py) beside the content spec;
# the level keys persist in .levelkeys.json in the same folder so rebuilds keep the issued codes working.
import os, json, base64, hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import spec
_GF = os.path.join(spec.DIR, "gate.json")
if not os.path.exists(_GF):
    raise SystemExit(f"{_GF} missing. Run: python3 $S/new_gate.py --spec {spec.PATH}")
_G = json.load(open(_GF, encoding="utf-8"))
SALT = _G["salt"]; ITER = int(_G.get("iterations", 200000))
CODES = _G["codes"]; MASTER = _G["master"]; STORE = _G["storage_key"]
DELIVERY = _G.get("delivery") or {}; CODESET = _G.get("code_set_id", "")
assert len(CODES) == 5 and len(set(CODES + [MASTER])) == 6, "gate.json needs 5 distinct codes + a distinct master"
_KF = os.path.join(spec.DIR, ".levelkeys.json")
if os.path.exists(_KF):
    K = [base64.b64decode(x) for x in json.load(open(_KF))]
else:
    K = [os.urandom(32) for _ in range(5)]; json.dump([base64.b64encode(x).decode() for x in K], open(_KF, "w"))
b64 = lambda b: base64.b64encode(b).decode()
def norm(c): return "".join(c.split()).upper()
def kdf(code): return hashlib.pbkdf2_hmac("sha256", norm(code).encode(), SALT.encode(), ITER, 32)
GRANTS = [(1,), (1, 2), (1, 2, 3), (1, 2, 3, 4), ((1, 2, 3, 4, 5) if spec.bonus2_depends() else (1, 2, 3, 5))]
def _payload(levels): return b"".join(bytes([l]) + K[l-1] for l in sorted(levels))   # 33 bytes per level: id + key
def _wraps():
    out = []
    for i, g in enumerate(GRANTS):
        iv = os.urandom(12); out.append({"iv": b64(iv), "ct": b64(AESGCM(kdf(CODES[i])).encrypt(iv, _payload(g), b"lvl"))})
    iv = os.urandom(12); out.append({"iv": b64(iv), "ct": b64(AESGCM(kdf(MASTER)).encrypt(iv, _payload(range(1, 6)), b"lvl"))})
    return out
WRAPS = _wraps()
def _levels(level): return (level,) if isinstance(level, int) else tuple(sorted(level))
def lattr(level): return "+".join(str(l) for l in _levels(level))
def key(level):
    ls = _levels(level)
    return K[ls[0]-1] if len(ls) == 1 else hashlib.sha256(b"".join(K[l-1] for l in ls)).digest()
def enc(level, html):
    """level: an int 1..5, or a tuple of levels that must ALL be unlocked."""
    iv = os.urandom(12)
    return b64(iv), b64(AESGCM(key(level)).encrypt(iv, html.encode("utf-8"), None))
LOCK = '<svg class="ic" width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10.5" width="14" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>'
OPENS = {1: spec.label(1), 2: spec.label(2), 3: "the bonus challenges", 4: f"{spec.label(3)} is verified", 5: f"{spec.label(4)} is verified"}
def ph(level, text=None, tag="span"):
    l = max(_levels(level))
    t = text or (f"You will see this when {OPENS[l]}" if l >= 4 else f"You will see this when {OPENS[l]} opens")
    return f'<{tag} class="sealph">{LOCK}{t}</{tag}>'
def seal(level, html, placeholder=None, tag="span", cls=""):
    """level 0 = plain. Otherwise encrypted; placeholder shows until the team's code unlocks it."""
    if level == 0 or level == (): return f'<{tag} class="{cls}">{html}</{tag}>' if cls else html
    iv, ct = enc(level, html)
    if placeholder is None:
        placeholder = ph(level, tag=("td" if tag=="tr" else ("div" if tag=="div" else "span")))
    return f'<{tag} class="seal {cls}" data-l="{lattr(level)}" data-iv="{iv}" data-ct="{ct}">{placeholder}</{tag}>'
def slot(variants):
    """variants: list of (level, html) in rising order (level 0 = always shown). The browser shows the LAST one it can open."""
    if isinstance(variants, dict): variants = sorted(variants.items())
    parts = []
    for i, (L, html) in enumerate(variants):
        if L == 0 or L == (): parts.append(f'<div class="var open" data-v="{i}">{html}</div>')
        else:
            iv, ct = enc(L, html); parts.append(f'<div class="var seal" data-v="{i}" data-l="{lattr(L)}" data-iv="{iv}" data-ct="{ct}"></div>')
    return f'<div class="slot">{"".join(parts)}</div>'
# The level sets a team can hold, in rising order, with the matching seal level for each variant.
STATES = [((), 0), ((1,), 1), ((1, 2), 2), ((1, 2, 3), 3), ((1, 2, 3, 4), 4), ((1, 2, 3, 5), 5), ((1, 2, 3, 4, 5), (4, 5))]
if spec.bonus2_depends(): STATES = [s for s in STATES if s[0] != (1, 2, 3, 5)]
def state_slot(render):
    """One variant per reachable progress state: render(levels_tuple) -> html."""
    return slot([(lv, render(st)) for st, lv in STATES])

def script():
    msgs = {1: f"Verified. {spec.label(1)} is now open.", 2: f"Verified. {spec.label(2)} is now open.",
            3: "Verified. You finished the hack! Both bonus challenges are now open if you have time.",
            4: f"Verified. {spec.label(3)} is complete.", 5: f"Verified. {spec.label(4)} is complete."}
    last = [[spec.fname(0), f"Go to {spec.label(0)}"], [spec.fname(1), f"Go to {spec.label(1)}"],
            [spec.fname(2), f"Go to {spec.label(2)}"], ["finish.html", "Go to Hack complete"]]
    return r"""<script>
(function(){
var KS=""" + json.dumps(STORE) + ",SALT=" + json.dumps(SALT) + ",IT=" + str(ITER) + ",W=" + json.dumps(WRAPS) + ",MSG=" + json.dumps(msgs) + ",LAST=" + json.dumps(last) + r""";
var te=new TextEncoder(),td=new TextDecoder();
function b2u(b){var s=atob(b),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return u;}
function u2b(u){var s="";for(var i=0;i<u.length;i++)s+=String.fromCharCode(u[i]);return btoa(s);}
function keys(){try{var v=localStorage.getItem(KS);if(!v)return {};var o=JSON.parse(v);return (o&&typeof o==="object"&&!Array.isArray(o))?o:{};}catch(e){return {};}}
function lv(a){return String(a).split("+").map(function(x){return parseInt(x,10);});}
function hasAll(ls){var k=keys();return ls.every(function(l){return !!k[l];});}
function core(){var k=keys();return [1,2,3].filter(function(l){return !!k[l];}).length;}
function bonus(){var k=keys();return [4,5].filter(function(l){return !!k[l];}).length;}
var ok=!!(window.crypto&&crypto.subtle);
async function tryCode(code){
 var n=code.replace(/\s+/g,"").toUpperCase();
 var base=await crypto.subtle.importKey("raw",te.encode(n),"PBKDF2",false,["deriveKey"]);
 var k=await crypto.subtle.deriveKey({name:"PBKDF2",salt:te.encode(SALT),iterations:IT,hash:"SHA-256"},base,{name:"AES-GCM",length:256},false,["decrypt"]);
 for(var i=0;i<W.length;i++){try{return new Uint8Array(await crypto.subtle.decrypt({name:"AES-GCM",iv:b2u(W[i].iv),additionalData:te.encode("lvl")},k,b2u(W[i].ct)));}catch(e){}}
 return null;}
function parse(pt){var o={};for(var i=0;i+33<=pt.length;i+=33){o[pt[i]]=u2b(pt.slice(i+1,i+33));}return o;}
var kc={};
async function lk(a){if(kc[a])return kc[a];var ls=lv(a).sort(function(x,y){return x-y;}),k=keys(),raw;
 if(ls.length===1)raw=b2u(k[ls[0]]);
 else{var cat=new Uint8Array(32*ls.length);ls.forEach(function(l,i){cat.set(b2u(k[l]),i*32);});raw=new Uint8Array(await crypto.subtle.digest("SHA-256",cat));}
 kc[a]=await crypto.subtle.importKey("raw",raw,"AES-GCM",false,["decrypt"]);return kc[a];}
async function openAll(){
 if(!ok)return;var more=true;
 while(more){more=false;var els=Array.prototype.slice.call(document.querySelectorAll(".seal[data-ct]"));
  for(var i=0;i<els.length;i++){var e=els[i],a=e.getAttribute("data-l");if(!hasAll(lv(a)))continue;
   try{var pt=await crypto.subtle.decrypt({name:"AES-GCM",iv:b2u(e.getAttribute("data-iv"))},await lk(a),b2u(e.getAttribute("data-ct")));
    e.innerHTML=td.decode(pt);e.removeAttribute("data-ct");e.removeAttribute("data-iv");e.classList.add("open");more=true;}catch(x){}}}
 document.querySelectorAll(".slot").forEach(function(s){var best=null,bv=-1;s.querySelectorAll(":scope>.var").forEach(function(v){var n=parseInt(v.getAttribute("data-v"),10);v.classList.remove("show");if(v.classList.contains("open")&&n>bv){bv=n;best=v;}});if(best)best.classList.add("show");});
}
function apply(){
 var c=core(),b=bonus();
 document.querySelectorAll("[data-gate]").forEach(function(a){var g=lv(a.getAttribute("data-gate"));
  if(!a.hasAttribute("data-href"))a.setAttribute("data-href",a.getAttribute("href")||"");
  if(!hasAll(g)){a.classList.add("locked");a.removeAttribute("href");a.setAttribute("aria-disabled","true");a.setAttribute("title","Locked until your coach checks your work");}
  else{a.classList.remove("locked");a.setAttribute("href",a.getAttribute("data-href"));a.removeAttribute("aria-disabled");a.removeAttribute("title");}});
 document.querySelectorAll("[data-progress]").forEach(function(p){p.textContent=c<3?(c+" of 3 challenges done"):("Hack complete"+(b?" · "+b+" of 2 bonus":""));});
 var need=document.body.getAttribute("data-need");
 if(need!==null){var ls=document.getElementById("lockscreen"),gt=document.getElementById("gated");
  if(ls&&gt){if(!hasAll(lv(need))){ls.hidden=false;gt.hidden=true;var bt=document.getElementById("lastopen");if(bt){var t=LAST[Math.min(c,3)];bt.setAttribute("href",t[0]);bt.querySelector("span").textContent=t[1];}}
  else{ls.hidden=true;gt.hidden=false;}}}
 document.querySelectorAll("[data-verify]").forEach(function(v){var k=parseInt(v.getAttribute("data-verify"),10),done=hasAll([k+1]);v.classList.toggle("verified",done);var st=v.querySelector(".vstate");if(st)st.hidden=!done;});
 document.querySelectorAll("[data-when]").forEach(function(x){x.hidden=!hasAll(lv(x.getAttribute("data-when")));});
 if(!ok)document.querySelectorAll(".vmsg").forEach(function(m){m.className="vmsg bad";m.textContent="This browser can’t unlock pages here. Open the pages from a web address that starts with https, or open the file in Microsoft Edge or Chrome.";});
}
function bind(root){(root||document).querySelectorAll("form.unlock:not([data-b])").forEach(function(form){form.setAttribute("data-b","1");
 form.addEventListener("submit",async function(ev){ev.preventDefault();
 var inp=form.querySelector("input"),btn=form.querySelector("button"),msg=form.parentNode.querySelector(".vmsg"),code=(inp.value||"").trim();if(!code||!ok)return;
 btn.disabled=true;msg.className="vmsg";msg.textContent="Checking…";
 var pt=null;try{pt=await tryCode(code);}catch(e){}
 btn.disabled=false;inp.value="";
 if(pt){var got=parse(pt),have=keys(),added=[];for(var l in got){if(!have[l]){have[l]=got[l];added.push(parseInt(l,10));}}
  if(added.length){try{localStorage.setItem(KS,JSON.stringify(have));}catch(e){}}
  msg.className="vmsg ok";msg.textContent=!added.length?"That code is already applied on this device.":(added.length>=4?"Verified. Every page is open.":MSG[Math.max.apply(null,added)]);
  kc={};await run();}
 else{msg.className="vmsg bad";msg.textContent="That code doesn’t match. Ask your coach to check your work and try again.";}});});}
async function run(){await openAll();apply();bind();}
window.ChallengeGate={levels:function(){return Object.keys(keys()).map(Number);},reset:function(){try{localStorage.removeItem(KS);}catch(e){}location.reload();}};
document.addEventListener("DOMContentLoaded",function(){
 document.querySelectorAll("[data-reset]").forEach(function(r){r.addEventListener("click",function(e){e.preventDefault();if(confirm("Reset challenge progress on this device?"))window.ChallengeGate.reset();});});
 apply();bind();run();});
})();
</script>"""
