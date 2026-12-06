import json, os, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parent
ALLOWED={"index.html","app.js","style.css"}
API_KEY=os.environ.get("GEMINI_API_KEY")
MODEL=os.environ.get("GEMINI_MODEL","gemini-3.5-flash")
SYSTEM="""You are BRUTAL ENGLISH AI, a strict but respectful English teacher. Be direct, precise and constructive; never insult or humiliate the learner. Adapt explanations to the learner's CEFR level. Correct grammar and naturalness. If explanation_language is English + Uzbek, explain in both English and Uzbek. Uzbek only means Uzbek explanations; English only means English explanations. For corrections show the original, corrected version, and why. For IELTS, give an approximate practice assessment, never claim an official score. Keep answers useful and clear."""
class Handler(BaseHTTPRequestHandler):
 def send_data(self,status,data,ctype="application/json; charset=utf-8"):
  raw=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
  self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(raw)));self.send_header("X-Content-Type-Options","nosniff");self.end_headers();self.wfile.write(raw)
 def do_GET(self):
  path=self.path.split("?",1)[0]
  if path=="/": path="/index.html"
  name=path.lstrip("/")
  file=ROOT/name
  if name not in ALLOWED or not file.is_file(): return self.send_data(404,{"error":"Not found"})
  ctype=mimetypes.guess_type(str(file))[0] or "application/octet-stream"
  self.send_data(200,file.read_bytes(),ctype)
 def do_POST(self):
  if self.path!="/chat": return self.send_data(404,{"error":"Endpoint not found"})
  if not API_KEY: return self.send_data(503,{"error":"Serverda GEMINI_API_KEY sozlanmagan. Hosting sozlamalariga API kalitini qo‘shing."})
  try:
   n=int(self.headers.get("Content-Length","0"))
   if n<1 or n>16000:return self.send_data(413,{"error":"Xabar hajmi noto‘g‘ri yoki juda katta."})
   d=json.loads(self.rfile.read(n)); msg=str(d.get("message","")).strip()
   if not msg:return self.send_data(400,{"error":"Xabar bo‘sh."})
   level=str(d.get("level","A2"))[:8];mode=str(d.get("teacher_mode","Strict"))[:30];lang=str(d.get("explanation_language","English + Uzbek"))[:30]
   prompt=f"Learner level: {level}. Teacher personality: {mode}. Explanation language: {lang}.\nLearner message:\n{msg}"
   body={"systemInstruction":{"parts":[{"text":SYSTEM}]},"contents":[{"role":"user","parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.55,"maxOutputTokens":1200}}
   req=Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",data=json.dumps(body).encode(),headers={"Content-Type":"application/json","x-goog-api-key":API_KEY},method="POST")
   with urlopen(req,timeout=55) as r: result=json.loads(r.read())
   parts=result.get("candidates",[{}])[0].get("content",{}).get("parts",[])
   reply="\n".join(x.get("text","") for x in parts if x.get("text"))
   if not reply:return self.send_data(502,{"error":"Gemini javobi bo‘sh qaytdi."})
   return self.send_data(200,{"reply":reply})
  except HTTPError as e:
   detail=e.read().decode("utf-8","replace")[:500]
   return self.send_data(502,{"error":"Gemini API xatosi: "+detail})
  except (ValueError,KeyError,IndexError):return self.send_data(400,{"error":"So‘rov formati noto‘g‘ri."})
  except (URLError,TimeoutError):return self.send_data(502,{"error":"Gemini serveriga ulanib bo‘lmadi."})
  except Exception:return self.send_data(500,{"error":"Serverda ichki xatolik."})
 def log_message(self,fmt,*args): print(fmt%args)
if __name__=="__main__":
 port=int(os.environ.get("PORT","8080"))
 print(f"BRUTAL ENGLISH AI website running on port {port}")
 ThreadingHTTPServer(("0.0.0.0",port),Handler).serve_forever()
