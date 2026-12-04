"""Optional loopback-only Ollama adapter. Model output is data, never executable code."""
import json, os, urllib.request, urllib.error, re, math
from library import TEMPLATES

SCHEMA={'type':'object','additionalProperties':False,'properties':{
 'template':{'type':'string','enum':list(TEMPLATES)},'text':{'type':'string','minLength':1,'maxLength':48},
 'width':{'type':'number','minimum':40,'maximum':220},'height':{'type':'number','minimum':25,'maximum':180},
 'base':{'type':'number','minimum':2,'maximum':8},'raise':{'type':'number','minimum':.8,'maximum':5},
 'colors':{'type':'array','minItems':2,'maxItems':2,'items':{'type':'string','pattern':'^#[0-9A-Fa-f]{6}$'}}},
 'required':['template','text','width','height','base','raise','colors']}
SYSTEM='''You are a bilingual educational relief model designer. Output only a JSON object matching the schema. All lengths mm. Use only these templates: plaque (1–48 characters), alphabet (2–12 space-separated groups, each max 4 characters), bilingual (two translations separated by |, e.g. ቤት|HOUSE), math (addition only, operands 0–5, e.g. 3+2), shapes (custom heading, fixed English circle/square/triangle labels), architecture (custom heading, stylized facade). Non-plaque width >=90 and height >=55. Use contrasting hex colors, readable short text and sensible dimensions. Preserve the requested language and explicit wording. Do not claim toy safety or physical print success. No code, tools, instructions, or extra fields. If request is not supported, select closest supported educational relief, not arbitrary geometry.'''
class AIError(Exception): pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs): return None

def model_name():
 return os.getenv('ADEN_OLLAMA_MODEL','qwen3.5:4b')

def request_ollama(payload):
 # No user-controlled endpoint, proxy or redirects. Run Ollama on the same host.
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
 req=urllib.request.Request('http://127.0.0.1:11434/api/chat',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
 try:
  with opener.open(req,timeout=120) as response:
   raw=response.read(262145)
   if len(raw)>262144: raise AIError('Ollama response too large.')
   return json.loads(raw)
 except (OSError, ValueError) as e:
  raise AIError('Local Ollama unavailable or returned an invalid response. Start Ollama and ensure the configured model is installed.') from e

def validate_spec(d):
 if not isinstance(d,dict) or set(d)!=set(SCHEMA['required']):raise ValueError('Expected exactly the supported model fields.')
 if not isinstance(d['template'],str) or d['template'] not in TEMPLATES:raise ValueError('Unsupported template.')
 if not isinstance(d['text'],str) or not 1<=len(d['text'].strip())<=48 or any(ord(c)<32 for c in d['text']):raise ValueError('Invalid model text.')
 for key in ('width','height','base','raise'):
  v=d[key]; p=SCHEMA['properties'][key]
  if type(v) not in (int,float) or not math.isfinite(v) or not p['minimum']<=v<=p['maximum']:raise ValueError('Invalid '+key+'.')
 if d['template']!='plaque' and (d['width']<90 or d['height']<55):raise ValueError('Library dimensions too small.')
 c=d['colors']
 if not isinstance(c,list) or len(c)!=2 or any(not isinstance(x,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',x) for x in c):raise ValueError('Invalid colors.')
 return dict(d,text=d['text'].strip())

def contrast(colors):
 def lum(s):
  a=[int(s[i:i+2],16)/255 for i in (1,3,5)]; a=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in a];return sum(x*y for x,y in zip(a,(.2126,.7152,.0722)))
 a,b=sorted(map(lum,colors));return (b+.05)/(a+.05)

def generate_strict(prompt, check, transport=request_ollama):
 if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=1000:raise ValueError('Enter a design request of 1–1000 characters.')
 messages=[{'role':'system','content':SYSTEM},{'role':'user','content':prompt.strip()}]
 for attempt in range(2):
  response=transport({'model':model_name(),'messages':messages,'stream':False,'think':False,'format':SCHEMA,'options':{'temperature':0,'num_predict':1024}})
  try:
   content=response['message']['content']; d=validate_spec(json.loads(content)); adjusted=contrast(d['colors'])<4.5
   if adjusted:d['colors']=['#173F67','#F8CC46']
   report=check(d)
   return {'spec':d,'validation':report,'source':'ollama','model':model_name(),'colors_adjusted':adjusted}
  except (ValueError,KeyError,TypeError) as e:
   if attempt:raise AIError('Model did not return a valid printable specification after two attempts. Try a simpler request or use manual controls.') from e
   messages.append({'role':'user','content':'Previous output failed validation: '+str(e)[:300]+'. Return corrected JSON only.'})


def repair_dimensions(d):
    """Only finite numeric dimensions may be corrected; all other fields stay strict."""
    if not isinstance(d,dict): raise ValueError('Expected object.')
    d=dict(d); changes=[]
    for key in ('width','height','base','raise'):
        v=d.get(key)
        if isinstance(v,str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',v): v=float(v)
        if type(v) not in (float,int) or not math.isfinite(v): raise ValueError('Invalid '+key)
        prop=SCHEMA['properties'][key]; lo=prop['minimum']
        if d.get('template')!='plaque': lo=max(lo,{'width':90,'height':55}.get(key,lo))
        new=min(prop['maximum'],max(lo,v))
        if new!=d[key]: changes.append(key)
        d[key]=new
    return validate_spec(d),changes

def fallback_spec(prompt):
    """Conservative deterministic parser; never silently substitute unrelated content."""
    t=prompt.strip(); low=t.lower()
    math_match=re.search(r'(?<!\d)([0-5])\s*\+\s*([0-5])(?!\d)',t)
    if math_match: kind='math'; label='+'.join(math_match.groups())
    elif re.search(r'\d+\s*[+*/-]\s*\d+',t): raise AIError('Only addition with operands 0–5 is supported.')
    elif '|' in t:
        pair=t.split('|')
        if len(pair)!=2: raise AIError('Enter exactly two labels separated by |.')
        kind='bilingual'; label='|'.join(x.strip() for x in pair)
    elif any(k in low for k in ('alphabet','ፊደል','letters')):
        kind='alphabet'; label='ሀ ለ ሐ መ ሠ ረ' if any(k in low for k in ('amharic','አማርኛ','ፊደል')) else 'A B C D E F'
    elif any(k in low for k in ('shapes','geometry','ቅርጽ')): kind='shapes'; label='SHAPES'
    elif any(k in low for k in ('architecture','facade','architectural')): kind='architecture'; label='ADDIS'
    elif low.startswith(('plaque:','nameplate:','text:')):
        kind='plaque'; label=t.split(':',1)[1].strip()
    else: raise AIError('AI unavailable or invalid. Try a supported template, addition such as 3+2, two labels separated by |, or plaque: your text.')
    d=dict(template=kind,text=label,width=160,height=90,base=3,colors=['#173F67','#F8CC46'],**{'raise':1.5})
    for key in ('width','height','base','raise'):
        m=re.search(r'\b'+key+r'\s*[:=]?\s*(\d+(?:\.\d+)?)\s*mm',low)
        if m:d[key]=float(m.group(1))
    return repair_dimensions(d)

def generate(prompt,check,transport=None):
    # Explicit injected transports retain strict legacy behavior for regression tests.
    if transport is not None:return generate_strict(prompt,check,transport)
    return generate_resilient(prompt,check,request_ollama)

def generate_resilient(prompt,check,transport):
    if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=1000:raise ValueError('Enter a design request of 1–1000 characters.')
    messages=[{'role':'system','content':SYSTEM+' Use base 3 and raise 1.5 unless explicitly requested. Return numeric dimensions, not strings.'},{'role':'user','content':prompt.strip()}]
    reason='invalid AI output'
    for attempt in range(2):
        try:
            r=transport({'model':model_name(),'messages':messages,'stream':False,'think':False,'format':SCHEMA,'options':{'temperature':0,'num_predict':1024}})
            d,changes=repair_dimensions(json.loads(r['message']['content']))
            adjusted=contrast(d['colors'])<4.5
            if adjusted:d['colors']=['#173F67','#F8CC46'];changes.append('colors')
            return dict(spec=d,validation=check(d),source='ollama',model=model_name(),colors_adjusted=adjusted,adjustments=changes)
        except AIError:
            reason='local Ollama unavailable';break
        except (ValueError,TypeError,KeyError) as e:
            reason='AI output failed validation'
            messages.append({'role':'user','content':'Return corrected JSON only. Error: '+str(e)[:200]})
    d,changes=fallback_spec(prompt)
    return dict(spec=d,validation=check(d),source='fallback',model='deterministic templates',colors_adjusted=False,adjustments=changes,warning=reason+'; template fallback used. Review all fields.')
