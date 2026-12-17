import os, re, html, hashlib, base64, mimetypes, shutil
from pathlib import Path
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
try:
 from dotenv import load_dotenv
 load_dotenv(ROOT/'.env')
except ImportError:
 pass
contact=os.getenv('SPECIALIST_URL','').strip().rstrip('/')
if not re.fullmatch(r'https://t\.me/[A-Za-z0-9_]{5,32}',contact): contact=''
support=os.getenv('SUPPORT_URL','https://yoomoney.ru/fundraise/1M7OBI11UF5.261217').strip()
if not re.fullmatch(r'https://yoomoney\.ru/fundraise/[A-Za-z0-9.]+',support): support=''
SCRIPTS=('voice.js','voice-worker.js','voice-worklet.js')
MODEL_FILES={'config.json','generation_config.json','preprocessor_config.json','tokenizer.json','tokenizer_config.json','onnx/encoder_model_quantized.onnx','onnx/decoder_model_merged_quantized.onnx'}
ASSET_FILES={'transformers.min.js','ort-wasm-simd-threaded.wasm','ort-wasm-simd-threaded.mjs','ort-wasm-simd-threaded.jsep.wasm','ort-wasm-simd-threaded.jsep.mjs'} | {'models/Xenova/whisper-tiny/'+x for x in MODEL_FILES}

def versioned_scripts():
 raw={name:(ROOT/name).read_bytes() for name in SCRIPTS}
 # One fingerprint for the complete voice code, including its dependencies.
 version=hashlib.sha256(b''.join(hashlib.sha256(raw[n]).digest() for n in SCRIPTS)).hexdigest()[:20]
 return version,raw

def render_page(version):
 return (ROOT/'index.html').read_text(encoding='utf-8').replace('__SPECIALIST_URL__',html.escape(contact,quote=True)).replace('__SUPPORT_URL__',html.escape(support,quote=True)).replace('src="/voice.js"',f'src="/voice.js?v={version}"').encode()

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def reply(self,status,body=b'',kind='text/plain; charset=utf-8'):
  self.send_response(status)
  self.send_header('Content-Type',kind)
  self.send_header('Content-Length',str(len(body)))
  self.send_header('Cache-Control','no-store')
  self.send_header('Referrer-Policy','no-referrer')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('Permissions-Policy','camera=(), microphone=(self), geolocation=()')
  self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'; worker-src 'self' blob:")
  self.end_headers()
  if self.command!='HEAD': self.wfile.write(body)
 def do_GET(self):
  url=urlsplit(self.path)
  route=url.path
  if route=='/':
   version,_=versioned_scripts()
   self.reply(200,render_page(version),'text/html; charset=utf-8')
  elif route=='/health': self.reply(200,b'OK')
  elif route.lstrip('/') in SCRIPTS:
   version,raw=versioned_scripts()
   name=route.lstrip('/')
   body=raw[name]
   if name == 'voice.js':
    for dependency in ('voice-worker.js','voice-worklet.js'):
     body=body.replace(('/'+dependency).encode(),('/'+dependency+'?v='+version).encode())
   self.reply(200,body,'text/javascript; charset=utf-8')
  elif route.startswith('/voice-assets/'):
   if route.removeprefix('/voice-assets/') not in ASSET_FILES: return self.reply(404)
   path=(ROOT/route.lstrip('/')).resolve()
   if path != ROOT/route.lstrip('/') or not path.is_file() or (ROOT/'voice-assets').resolve() not in path.parents: return self.reply(404)
   relative=path.relative_to((ROOT/'voice-assets').resolve())
   if relative.parts[0]=='models' and relative.parts[:3]!=('models','Xenova','whisper-tiny'): return self.reply(404)
   kind={'.js':'text/javascript','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'}.get(path.suffix,'application/octet-stream')
   self.send_response(200); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(path.stat().st_size)); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; worker-src 'self' blob:"); self.end_headers()
   if self.command!='HEAD':
    with path.open('rb') as f: shutil.copyfileobj(f,self.wfile)
  else: self.reply(404)
 do_HEAD=do_GET
 def do_POST(self): self.reply(405)
 do_PUT=do_PATCH=do_DELETE=do_OPTIONS=do_POST
if __name__=='__main__':
 print('Somnium: http://127.0.0.1:8000')
 ThreadingHTTPServer(('127.0.0.1',int(os.getenv('PORT','8000'))),Handler).serve_forever()
