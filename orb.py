#!/usr/bin/env python3
import json, os, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "qwen3:0.6b"
HIST_FILE = os.path.expanduser("~/.orb_history.json")

def load_history():
    try:
        with open(HIST_FILE) as f:
            return json.load(f)
    except:
        return []

def save_history():
    with open(HIST_FILE, "w") as f:
        json.dump(history[-12:], f)

history = load_history()

PAGE = r"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>L.U.C.I.F.E.R.</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{height:100dvh;background:#0a0a0a;color:#e8e8e8;font:15px system-ui;display:flex;flex-direction:column}
#top{display:flex;align-items:center;gap:14px;padding:12px 16px;border-bottom:1px solid #1a1a1a}
#orb{width:64px;height:64px;flex-shrink:0}
#name{font-size:14px;font-weight:600;color:#fb9a3c;letter-spacing:1px}
#chat{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:12px}
.msg{max-width:80%;padding:10px 14px;border-radius:12px;line-height:1.5;white-space:pre-wrap;word-wrap:break-word}
.user{align-self:flex-end;background:#1e3a5f;color:#fff;border-bottom-right-radius:4px}
.assistant{align-self:flex-start;background:#1a1a1a;color:#e8e8e8;border-bottom-left-radius:4px}
.assistant b{color:#fb9a3c}
#input-area{display:flex;gap:8px;padding:12px 16px;border-top:1px solid #1a1a1a}
#q{flex:1;background:#111;color:#e8e8e8;border:1px solid #333;border-radius:20px;padding:10px 16px;font-size:15px;outline:none}
#q:focus{border-color:#fb9a3c}
#send{background:#fb9a3c;color:#000;border:none;border-radius:20px;padding:10px 18px;font-weight:600;cursor:pointer}
#send:active{opacity:.7}
</style>
<div id="top">
<canvas id="orb" width="128" height="128"></canvas>
<span id="name">L.U.C.I.F.E.R.</span>
</div>
<div id="chat"></div>
<div id="input-area">
<input id="q" placeholder="Message L.U.C.I.F.E.R..." autocomplete="off">
<button id="send">Send</button>
</div>
<script>
const g=orb.getContext('2d');let t=0,busy=false;
function draw(){t+=busy?.04:.01;g.clearRect(0,0,128,128);const glow=g.createRadialGradient(64,64,3,64,64,60);glow.addColorStop(0,'rgba(255,170,60,.9)');glow.addColorStop(.4,'rgba(255,110,0,.3)');glow.addColorStop(1,'rgba(255,90,0,0)');g.fillStyle=glow;g.fillRect(0,0,128,128);for(let i=0;i<160;i++){const y=1-2*(i+.5)/160,r=Math.sqrt(1-y*y),a=i*2.39996+t;const x=Math.cos(a)*r,z=Math.sin(a)*r;g.fillStyle='rgba(255,'+(130+z*60)+',30,'+(.3+(z+1)*.35)+')';g.fillRect(64+x*50,64+(y*.95+z*.25)*50,1.5+z,1.5+z);}g.strokeStyle='rgba(255,140,20,.5)';g.lineWidth=1.5;for(let k=0;k<3;k++){g.beginPath();g.ellipse(64,64,55,12+18*Math.abs(Math.sin(t+k)),t*.4+k*1.05,0,7);g.stroke();}requestAnimationFrame(draw);}
draw();
function addMsg(text,who){const d=document.createElement('div');d.className='msg '+who;if(who==='assistant')d.innerHTML='<b>L.U.C.I.F.E.R.:</b> '+text;else d.textContent=text;chat.appendChild(d);chat.scrollTop=chat.scrollHeight;return d;}
async function ask(text){busy=true;addMsg(text,'user');const el=addMsg('...','assistant');try{const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text})});const d=await r.json();el.innerHTML='<b>L.U.C.I.F.E.R.:</b> '+d.reply;}catch(e){el.innerHTML='<b>L.U.C.I.F.E.R.:</b> Connection error';}chat.scrollTop=chat.scrollHeight;busy=false;}
function send(){const v=q.value.trim();if(v&&!busy){q.value='';ask(v);}}
send.onclick=send;
q.onkeydown=e=>{if(e.key==='Enter')send();};
</script>"""

def ask_ollama(text):
    turn = {"role": "user", "content": text}
    messages = history + [turn]
    payload = json.dumps({"model": MODEL, "messages": messages, "stream": False, "think": False, "options": {"num_predict": 80}}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", payload, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
    reply = data["message"]["content"].strip()
    history.extend([turn, {"role": "assistant", "content": reply}])
    del history[:-12]
    save_history()
    return reply

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PAGE.encode())
    def do_POST(self):
        if self.path != "/ask":
            return self.send_error(404)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        reply = ask_ollama(body.get("text", ""))
        data = json.dumps({"reply": reply}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 3000), H).serve_forever()   