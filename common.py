"""Common CLI and offline reporting for Silence tools."""
from __future__ import annotations
import argparse, datetime as dt, getpass, hashlib, html, json, math, os, re, sys, time
from collections import Counter
from pathlib import Path

MAX_FILE = 64 * 1024 * 1024
MAX_TEXT = 2 * 1024 * 1024
MAX_ITEMS = 1000

def file_path(value):
    p = Path(value).expanduser()
    if not p.is_file() or p.is_symlink():
        raise ValueError('Choose a regular local file, not a symbolic link.')
    return p

def read_bytes(value, limit=MAX_FILE):
    p = file_path(value)
    if p.stat().st_size > limit:
        raise ValueError(f'File exceeds the {limit:,}-byte analysis limit.')
    with p.open('rb') as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError('File exceeds the analysis limit.')
    return data

def read_text(value):
    return read_bytes(value, MAX_TEXT).decode('utf-8-sig', errors='replace')

def read_json(value):
    obj = json.loads(read_text(value))
    if not isinstance(obj, (dict, list)):
        raise ValueError('Expected a JSON object or array.')
    return obj

def list_files(value, limit=MAX_ITEMS):
    p = Path(value).expanduser()
    if p.is_symlink(): raise ValueError('Symbolic links are not supported.')
    if p.is_file(): return [p]
    if not p.is_dir(): raise ValueError('Choose a local file or folder.')
    result = []
    visited = 0
    for root, dirs, files in os.walk(p, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in ('node_modules','__pycache__','venv') and not (Path(root)/d).is_symlink())
        visited += len(dirs) + len(files) + 1
        if visited > 20000: raise ValueError('Directory traversal limit exceeded; choose a smaller folder.')
        for name in sorted(files):
            item = Path(root)/name
            if not item.is_symlink() and item.is_file(): result.append(item)
            if len(result) > limit: raise ValueError(f'More than {limit} files; choose a smaller folder.')
    return result

def digest(data):
    return {k: hashlib.new(k, data).hexdigest() for k in ('md5','sha1','sha256','sha512')}

def entropy(data):
    if not data: return 0.0
    return round(-sum((n/len(data))*math.log2(n/len(data)) for n in Counter(data).values()), 4)

def result(summary, details=None, notes=None):
    return {'summary': summary, 'details': details or {}, 'notes': notes or []}

def render_report(title, report, elapsed):
    esc = lambda x: html.escape(str(x), quote=True)
    def val(x):
        if isinstance(x,(dict,list)):
            return '<pre>'+esc(json.dumps(x,indent=2,ensure_ascii=False,default=str))+'</pre>'
        return esc(x)
    summary = ''.join('<div class="metric"><small>'+esc(k)+'</small><strong>'+val(v)+'</strong></div>' for k,v in report['summary'].items())
    details = ''.join('<details open class="section"><summary>'+esc(k)+'</summary><div class="content">'+val(v)+'</div></details>' for k,v in report['details'].items())
    notes = ''.join('<li>'+esc(x)+'</li>' for x in report['notes'])
    payload = json.dumps(report, indent=2, ensure_ascii=False, default=str).replace('&','\\u0026').replace('<','\\u003c').replace('>','\\u003e')
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>'''+esc(title)+''' | Silence</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#080808;color:#f4f4f5;font:15px/1.65 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:32px 22px 72px}header{border-bottom:1px solid #363636;padding:15px 0 30px}small,.muted{color:#aaa;letter-spacing:.1em}h1{font-size:clamp(30px,5vw,58px);line-height:1.1;margin:14px 0}h2{font-size:18px}.orb{display:inline-grid;place-items:center;width:44px;height:44px;border-radius:13px;background:linear-gradient(145deg,#f1f1f1,#525252);box-shadow:0 8px 22px #ffffff18;color:#080808;font-size:23px;font-weight:900;transform:rotate(-7deg)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:22px 0}.metric,.section,.note{background:#111;border:1px solid #2c2c2c;border-radius:14px;padding:17px;box-shadow:0 5px 20px #0005;animation:rise .35s ease-out both}.metric strong{display:block;font-size:20px;overflow-wrap:anywhere;margin-top:6px}.section{margin:10px 0}.section summary{cursor:pointer;font-weight:650}.content{margin-top:14px;overflow-wrap:anywhere}pre{white-space:pre-wrap;word-break:break-word;font:13px/1.65 ui-monospace,Consolas,monospace;max-height:450px;overflow:auto;background:#090909;padding:14px;border-radius:8px}input,button{font:inherit;border:1px solid #555;border-radius:8px;padding:9px 12px;background:#171717;color:#fff}input{min-width:0;flex:1}button{cursor:pointer}button:hover{background:#333}.toolbar{display:flex;gap:8px;flex-wrap:wrap}footer{margin-top:35px;color:#999;font-size:12px}@keyframes rise{from{opacity:.3;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}@media(prefers-reduced-motion:reduce){*{animation:none!important}}@media print{body,pre,.metric,.section,.note{background:white;color:black;box-shadow:none}.toolbar{display:none}pre{max-height:none;overflow:visible}}
</style></head><body><main><header><span class="orb">S</span> <small>SILENCE / ANALYSIS SYSTEMS</small><h1>'''+esc(title)+'''</h1><div class="muted">OFFLINE REPORT · '''+esc(dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'))+''' · '''+esc(f'{elapsed:.3f}s')+'''</div></header><div class="grid">'''+summary+'''</div><div class="toolbar"><input id="q" placeholder="Filter result sections" aria-label="Filter results"><button id="expand">Expand / collapse</button><button id="export">Export JSON</button><button id="print">Print</button></div><h2>Analysis details</h2><div id="sections">'''+details+'''</div><div class="note"><h2>Scope & limitations</h2><ul>'''+notes+'''</ul></div><footer>Silence · MIT · Indicators are not proof of compromise.</footer></main><script type="application/json" id="data">'''+payload+'''</script><script>
const q=document.getElementById('q');const sections=[...document.querySelectorAll('.section')];q.addEventListener('input',()=>{const s=q.value.toLowerCase();sections.forEach(e=>e.hidden=!e.textContent.toLowerCase().includes(s))});document.getElementById('expand').onclick=()=>{const open=sections.some(e=>!e.open);sections.forEach(e=>e.open=open)};document.getElementById('print').onclick=()=>window.print();document.getElementById('export').onclick=()=>{const blob=new Blob([document.getElementById('data').textContent],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='silence-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500)};
</script></body></html>'''

def cli(name, prompt, analyze, *, secret=False, optional=False):
    parser = argparse.ArgumentParser(description=f'Silence-{name} | local analysis utility')
    if not secret: parser.add_argument('--target', help=prompt)
    parser.add_argument('--report', type=Path, default=None, help='Output HTML file (must not exist)')
    parser.add_argument('--json', action='store_true', help='Write an additional JSON report')
    parser.add_argument('--version', action='version', version='1.0.0')
    args=parser.parse_args()
    print(f'\n{"="*52}\n SILENCE SYSTEMS  /  {name.upper()}\n Version 1.0.0 | Local analysis | Ready\n{"="*52}')
    try:
        if secret: target=getpass.getpass(prompt+' : ')
        else:
            target=args.target if args.target is not None else ('' if optional and not sys.stdin.isatty() else input(prompt+' : '))
            target=target.strip().strip('"')
            if not target and not optional: raise ValueError('Input is required.')
        start=time.perf_counter(); report=analyze(target); elapsed=time.perf_counter()-start
        report.setdefault('notes',[]).append('Local report; no automatic uploads or background network requests.')
        output=args.report or (Path.cwd()/f'Silence-{name}-{dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")}.html')
        if output.suffix.lower()!='.html': raise ValueError('Report path must end in .html.')
        with output.open('x',encoding='utf-8') as f: f.write(render_report(name, report, elapsed))
        if args.json:
            with output.with_suffix('.json').open('x',encoding='utf-8') as f: json.dump(report,f,indent=2,ensure_ascii=False,default=str)
        print(f'Completed in {elapsed:.3f}s\nReport : {output.resolve()}')
        return 0
    except (ValueError,OSError,EOFError,ImportError,RuntimeError) as exc:
        print(f'Error: {exc}',file=sys.stderr); return 2
    except Exception as exc:
        print(f'Analysis could not complete ({type(exc).__name__}). Check input format, dependencies and permissions.', file=sys.stderr); return 2
    except KeyboardInterrupt:
        print('\nCancelled.',file=sys.stderr); return 130
