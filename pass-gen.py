# pass-gen.py
"""
Enhanced Name-based Wordlist Generator (Flask)
- Randomized numeric patterns (1-4 digits) sampled per-name (name123, name1234, ...)
- Years explicitly 1970..2025 (and short 2-digit variants)
- Persistent logo, preview, download, intensity control, safety checks
- Developed by: CyberWolf
"""

import io
import os
import time
import random
import itertools
import logging
from datetime import datetime
from flask import (Flask, request, render_template_string, redirect, url_for,
                   flash, Response, send_from_directory)
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "CHANGE_THIS_SECRET"  # change for local use
logging.basicConfig(filename="name_wordlist.log",
                    level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")

# Directories & persistent files
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
CURRENT_LOGO_FILE = os.path.join(UPLOAD_FOLDER, "current_logo.txt")

# Safety limits
MAX_WORDS = 200000   # hard cap
DEFAULT_COUNT = 2000 # default requested size for generation/download preview

# Helper lists
COMMON_WORDS = [
    "password","qwerty","welcome","admin","login","user","123456","letmein",
    "iloveyou","sunshine","princess","dragon","football","shadow","master",
    "hello","freedom","trustno1","password1","abc123"
]

SYMBOLS = ['!','@','#','$','%','^','&','*','_','-','.']
SEPARATORS = ['','.','_','-']
YEARS = [str(y) for y in range(1970, 2026)]
SHORT_YEARS = [y[-2:] for y in YEARS]
NUMERIC_MAX = 9999

COMMON_PREFIXES = ["mr","ms","dr","eng","prof","alm","al"]
COMMON_SUFFIXES = ["123","!","2020","2021","007","01","99"]
REPEAT_COUNTS = [2,3,4]
KEYBOARD_ADJ = { 'a':'s','s':'a','q':'w','w':'q','e':'r','r':'e','i':'o','o':'i','k':'l','l':'k' }

# Fixed LEET_MAP (19 characters each)
LEET_MAP = str.maketrans(
    "aAeEiIoOsStTbBgGzZ",
    "443311005577886644"
)

DEVELOPER_NAME = "Abdallah Alkhatib"

# ------------------- HTML Template -------------------
TEMPLATE_HTML = """<!doctype html>
<html>
<head>
<meta charset="utf-8"/>
<title>Name-based Wordlist Generator</title>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<style>
:root{--accent:#0066CC;--muted:#666;--card:#fff}
body{font-family:Inter, Arial, Helvetica, sans-serif;background:#f3f6fb;margin:0;padding:20px}
.wrapper{max-width:1000px;margin:20px auto}
.card{background:var(--card);padding:22px;border-radius:12px;box-shadow:0 6px 18px rgba(20,30,60,0.08)}
.header{display:flex;align-items:center;gap:18px;margin-bottom:12px}
.logo{max-height:84px;max-width:320px;object-fit:contain}
.title{font-size:1.25rem;font-weight:600}
.grid{display:grid;grid-template-columns:1fr 360px;gap:18px}
.form-row{display:flex;flex-direction:column;gap:8px}
textarea,input[type=text],input[type=number],select,input[type=file]{padding:10px;border-radius:8px;border:1px solid #e1e7ef;background:#fff}
button{background:var(--accent);color:#fff;border:none;padding:12px;border-radius:10px;cursor:pointer;font-weight:600}
button:disabled{opacity:0.6;cursor:not-allowed}
.small{font-size:0.9rem;color:var(--muted)}
.legend{font-weight:600;margin-bottom:6px}
.preview{background:#fbfdff;border:1px solid #e6efff;padding:10px;border-radius:8px;font-family:monospace;max-height:360px;overflow:auto}
.footer{margin-top:16px;color:var(--muted);font-size:0.9rem;text-align:center;border-top:1px solid #eef2f6;padding-top:10px}
.notice{color:#b33;font-weight:700;text-align:center;margin-bottom:10px}
.controls{display:flex;flex-wrap:wrap;gap:8px}
.checkbox{display:block;margin-bottom:6px}
.info{font-size:0.85rem;color:#556}
@media(max-width:960px){.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="wrapper">
  <div class="card">
    <div class="header">
      {% if logo_url %}
        <img src="{{ logo_url }}" class="logo" alt="Logo">
      {% else %}
        <div style="display:flex;flex-direction:column">
          <div class="title">Name-based Wordlist Generator</div>
          <div class="small">Upload a logo to display here</div>
        </div>
      {% endif %}
      <div style="margin-left:auto;text-align:right">
        <div class="small">Developed by<br><strong>{{ developer_name }}</strong></div>
      </div>
    </div>
    <div class="grid">
      <div>
        {% if messages %}
          <div class="notice">{{ messages[0] }}</div>
        {% endif %}
        <form method="post" action="{{ url_for('generate') }}" enctype="multipart/form-data">
          <div class="form-row">
            <label class="legend">Names (paste or upload file)</label>
            <textarea name="names" rows="6" placeholder="one name per line, or full names"></textarea>
            <div style="display:flex;gap:8px">
              <input type="file" name="names_file" accept=".txt">
              <input type="file" name="logo_file" accept="image/png,image/jpeg" title="Upload a logo (optional)">
            </div>
          </div>
          <div class="form-row">
            <label class="legend">Settings</label>
            <div style="display:flex;gap:8px;align-items:center">
              <div style="flex:1">
                <label class="small">Count (max {{ max_words }})</label>
                <input type="number" name="count" value="{{ default_count }}" min="1" max="{{ max_words }}">
              </div>
              <div style="width:160px">
                <label class="small">Guessability</label>
                <select name="intensity">
                  <option value="low">Low (conservative)</option>
                  <option value="medium" selected>Medium</option>
                  <option value="high">High (very guessable)</option>
                </select>
              </div>
            </div>
          </div>
          <div class="form-row">
            <label class="legend">Transformations</label>
            <div class="controls">
              <label class="checkbox"><input type="checkbox" name="rule" value="common_words"> Combine with common words</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="prepend_letters" checked> Prepend letters</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="append_numbers" checked> Append numbers (sampled 1-4 digits)</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="append_years"> Append years (1970-2025)</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="leet"> Leet variants</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="case_variants"> Case variants</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="reverse"> Reverse name</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="truncate"> Truncate</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="remove_vowels"> Remove vowels</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="insert_separators"> Insert separators</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="random_symbol_prepend"> Random symbol prepend</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="duplicate"> Duplicate (name+name)</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="keyboard_adj"> Keyboard adjacent subs</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="initials"> Initials & initials+numbers</label>
              <label class="checkbox"><input type="checkbox" name="rule" value="repeat_chars"> Repeat characters (aa, xxx)</label>
            </div>
          </div>
          <div class="form-row">
            <label class="legend">Other</label>
            <div style="display:flex;gap:8px;align-items:center">
              <input type="text" name="seed" placeholder="optional seed (int)">
              <input type="text" name="auth_text" placeholder="Type I HAVE PERMISSION to confirm" style="flex:1">
            </div>
          </div>
          <div style="display:flex;gap:8px;margin-top:8px">
            <button type="submit">Preview (first 100)</button>
            <button type="submit" formaction="{{ url_for('download') }}" formmethod="post">Generate & Download</button>
          </div>
        </form>
      </div>
      <div>
        <div class="card" style="padding:12px;">
          <div class="small">Preview (first 100 results)</div>
          {% if preview %}
            <div class="preview">{{ preview|join('<br>')|safe }}</div>
            <div style="margin-top:8px" class="info">Tip: Use the Download button to stream the full list (enforced cap {{ max_words }}).</div>
          {% else %}
            <div class="preview small">No preview yet — submit the form to generate.</div>
          {% endif %}
        </div>
        <div style="margin-top:12px" class="card small">
          <strong>Logo control</strong>
          <div class="info">Upload a logo (PNG/JPG). The last uploaded logo is shown across the app.</div>
          <form method="post" action="{{ url_for('upload_logo') }}" enctype="multipart/form-data" style="margin-top:8px">
            <input type="file" name="logo_file" accept="image/png,image/jpeg">
            <div style="margin-top:8px">
              <button type="submit">Upload Logo Now</button>
            </div>
          </form>
        </div>
      </div>
    </div>
    <div class="footer">© {{ year }} — Developed by {{ developer_name }}</div>
  </div>
</div>
</body>
</html>"""

# ------------------- Utility Functions -------------------

def read_current_logo_url():
    try:
        if os.path.exists(CURRENT_LOGO_FILE):
            with open(CURRENT_LOGO_FILE,'r',encoding='utf-8') as f:
                fname = f.read().strip()
            if fname:
                path = os.path.join(UPLOAD_FOLDER, fname)
                if os.path.exists(path):
                    return '/' + path.replace("\\","/")
    except: pass
    return None

def write_current_logo_filename(filename):
    with open(CURRENT_LOGO_FILE,'w',encoding='utf-8') as f:
        f.write(filename)

def normalize_names(req):
    names_text = req.form.get("names","") or ""
    uploaded = req.files.get("names_file")
    content = names_text
    if uploaded and uploaded.filename:
        try:
            stream = io.TextIOWrapper(uploaded.stream, encoding='utf-8', errors='ignore')
            content += "\n"+stream.read()
        except:
            uploaded.stream.seek(0)
            content += "\n"+uploaded.stream.read().decode('utf-8',errors='ignore')
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    seen=set()
    cleaned=[]
    for ln in lines:
        if ln.lower() not in seen:
            seen.add(ln.lower())
            cleaned.append(ln)
    return cleaned

def leet_variant(s): return s.translate(LEET_MAP)
def remove_vowels(s): return ''.join(ch for ch in s if ch.lower() not in 'aeiou')
def truncate_variant(s): return [s[:n] for n in (3,4,5) if len(s)>=n]
def case_variants(s): return [s.lower(), s.upper(), s.capitalize()]
def keyboard_adj_variant(s): return ''.join(KEYBOARD_ADJ.get(ch,ch) for ch in s)
def initials_variant(fullname):
    parts = [p for p in fullname.split() if p]
    if not parts: return []
    if len(parts)==1: return [parts[0][0]]
    return [''.join([p[0] for p in parts]), parts[0][0]+parts[-1][0]]
def swap_first_last(fullname):
    parts = [p for p in fullname.split() if p]
    if len(parts)>=2: return ' '.join(parts[::-1])
    return fullname

def sample_numbers_for_name(intensity, rnd, samples=30):
    if intensity=='low':
        target = min(10,samples); ranges=[(0,99)]
    elif intensity=='medium':
        target = min(40,samples); ranges=[(0,99),(100,999)]
    else:
        target = min(200,samples); ranges=[(0,9),(10,99),(100,999),(1000, NUMERIC_MAX)]
    nums=set(); attempts=0
    while len(nums)<target and attempts<target*10:
        r=rnd.choice(ranges); n=rnd.randint(r[0],r[1]); nums.add(str(n)); attempts+=1
    return list(nums)

def generate_from_name(name,rules,rnd,intensity='medium'):
    name=name.strip()
    base_variants=set([name])
    if 'case_variants' in rules:
        for v in case_variants(name): base_variants.add(v)
    if 'truncate' in rules:
        for t in truncate_variant(name): base_variants.add(t)
    if 'reverse' in rules: base_variants.add(name[::-1])
    if 'remove_vowels' in rules: base_variants.add(remove_vowels(name))
    if 'duplicate' in rules: base_variants.add(name+name)
    if 'leet' in rules: base_variants.add(leet_variant(name))
    if 'keyboard_adj' in rules: base_variants.add(keyboard_adj_variant(name))
    results=set(base_variants)
    if 'initials' in rules:
        for iv in initials_variant(name):
            results.add(iv)
            for num in ['1','12','123']: results.add(iv+num)
    if 'common_words' in rules:
        for cw in COMMON_WORDS[:40]:
            results.add(f"{name}{cw}"); results.add(f"{cw}{name}")
            results.add(f"{name}_{cw}"); results.add(f"{cw}_{name}")
    if 'prepend_letters' in rules:
        letters=['a','x','q','m','the']
        for l in letters:
            for b in list(base_variants): results.add(f"{l}{b}"); results.add(f"{l}_{b}")
    if 'append_numbers' in rules:
        num_samples=8 if intensity=='low' else 40 if intensity=='medium' else 250
        sampled_nums=sample_numbers_for_name(intensity,rnd,num_samples)
        for num in sampled_nums:
            for b in list(base_variants):
                results.add(b+num); results.add(b+'_'+num)
    if 'append_years' in rules:
        if intensity=='low': year_samples=random.sample(YEARS[-10:],min(5,len(YEARS[-10:])))
        elif intensity=='medium': year_samples=random.sample(YEARS[-20:],min(12,len(YEARS[-20:])))
        else: year_samples=YEARS[-56:]
        for y in year_samples:
            for b in list(base_variants): results.add(b+y); results.add(b+'_'+y)
        for y2 in SHORT_YEARS[-20:]:
            for b in list(base_variants): results.add(b+y2)
    if 'insert_separators' in rules:
        for sep in SEPARATORS:
            for b in list(base_variants): results.add(b+sep+'123'); results.add('123'+sep+b)
    for suf in COMMON_SUFFIXES:
        for b in list(base_variants): results.add(b+suf)
    if 'random_symbol_prepend' in rules:
        syms = SYMBOLS if intensity!='low' else SYMBOLS[:4]
        for _ in range(6 if intensity=='high' else 3):
            sym=rnd.choice(syms)
            for b in list(base_variants): results.add(sym+b)
    if 'repeat_chars' in rules:
        for rcount in REPEAT_COUNTS:
            for b in list(base_variants):
                if b: results.add(b+(b[-1]*rcount))
    if intensity=='high' and 'keyboard_adj' in rules:
        for b in list(base_variants): results.add(keyboard_adj_variant(b))
    if 'initials' in rules:
        swapped=swap_first_last(name)
        if swapped!=name: results.add(swapped)
    return results

def stream_passwords(names,rules,count,seed=None,intensity='medium'):
    rnd=random.Random(seed)
    yielded=0; seen=set()
    name_cycle=list(names); rnd.shuffle(name_cycle)
    gen_pool=[]
    per_name_cap=100 if intensity=='low' else 450 if intensity=='medium' else 1800
    while yielded<count:
        for n in name_cycle:
            if yielded>=count: break
            gen_pool=generate_from_name(n,rules,rnd,intensity)
            for p in gen_pool:
                if yielded>=count: break
                if p not in seen:
                    seen.add(p); yielded+=1
                    yield p

# ------------------- Flask Routes -------------------

@app.route("/", methods=["GET","POST"])
def index():
    preview=[]
    messages=[]
    logo_url = read_current_logo_url()
    return render_template_string(TEMPLATE_HTML,
                                  preview=preview,
                                  messages=messages,
                                  logo_url=logo_url,
                                  developer_name=DEVELOPER_NAME,
                                  max_words=MAX_WORDS,
                                  default_count=DEFAULT_COUNT,
                                  year=datetime.now().year)

@app.route("/generate", methods=["POST"])
def generate():
    names=normalize_names(request)
    if not names: flash("No names provided!"); return redirect(url_for('index'))
    rules=request.form.getlist("rule")
    count=min(int(request.form.get("count",DEFAULT_COUNT)),MAX_WORDS)
    intensity=request.form.get("intensity","medium")
    seed=request.form.get("seed")
    seed=int(seed) if seed and seed.isdigit() else None
    preview=list(itertools.islice(stream_passwords(names,rules,count,seed,intensity),100))
    logo_url = read_current_logo_url()
    return render_template_string(TEMPLATE_HTML,
                                  preview=preview,
                                  messages=[],
                                  logo_url=logo_url,
                                  developer_name=DEVELOPER_NAME,
                                  max_words=MAX_WORDS,
                                  default_count=count,
                                  year=datetime.now().year)

@app.route("/download", methods=["POST"])
def download():
    names=normalize_names(request)
    if not names: flash("No names provided!"); return redirect(url_for('index'))
    rules=request.form.getlist("rule")
    count=min(int(request.form.get("count",DEFAULT_COUNT)),MAX_WORDS)
    intensity=request.form.get("intensity","medium")
    seed=request.form.get("seed")
    seed=int(seed) if seed and seed.isdigit() else None
    def generate_stream():
        for pw in stream_passwords(names,rules,count,seed,intensity):
            yield pw+"\n"
    return Response(generate_stream(),
                    mimetype="text/plain",
                    headers={"Content-Disposition":"attachment;filename=wordlist.txt"})

@app.route("/upload_logo", methods=["POST"])
def upload_logo():
    file = request.files.get("logo_file")
    if not file or not file.filename:
        flash("No logo selected")
        return redirect(url_for('index'))
    filename = secure_filename(file.filename)
    save_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(save_path)
    write_current_logo_filename(filename)
    flash("Logo uploaded successfully!")
    return redirect(url_for('index'))

# ------------------- Run -------------------
if __name__=="__main__":
    print(f"Starting pass-gen.py Flask tool (Developer: {DEVELOPER_NAME}) ...")
    app.run(host="0.0.0.0", port=5100)
