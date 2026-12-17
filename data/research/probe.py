"""From repo root: PYTHONPATH=. python data/research/probe.py [--live]. Writes JSONL to stdout."""
import csv,os,sys,json,time,logging,hashlib,subprocess
from pathlib import Path
os.environ.update(PYTHON_DOTENV_DISABLED='1',LLM_PROVIDER='ollama',OLLAMA_URL='http://127.0.0.1:21547',OLLAMA_MODEL='gemma3:1b',PAGES_DATA_FILE='data/pages.json')
import main,httpx
from scripts.build_pages import read_rows
root=Path(__file__).parent
book=Path('data/curated/knowledge_base_v4.xlsx')
lookup={(r['language'],r['question']):r['group_id'] for r in read_rows(book)}
main.load_index()
assert len(main.pages)==362
logging.disable(logging.INFO)
live='--live' in sys.argv
if live:
 for _ in range(40):
  try:
   tags=httpx.get(os.environ['OLLAMA_URL']+'/api/tags').json()['models']
   break
  except httpx.ConnectError:time.sleep(.5)
 model=next(x for x in tags if x['name']==main.settings.ollama_model)
 print(json.dumps(dict(model=model,workbook=hashlib.sha256(book.read_bytes()).hexdigest(),index=hashlib.sha256(main.data_path.read_bytes()).hexdigest())),file=sys.stderr)
cases=list(csv.DictReader((root/'questions.psv').open(),delimiter='|'))
for n in list(range(1,len(cases)+1)) + ([5,13,25,31,33,37,41,55]*2 if live else []):
 r=cases[n-1]
 if live and n>56: continue
 q=r['question']
 lang,hits=main.find_sources(q)
 ranked=[int(lookup[(h.page.lang,h.page.title)][4:7]) for h in hits]
 needed=[] if r['groups']=='–' else list(map(int,r['groups'].split(',')))
 out=dict(id=n,**r,route=lang,ranked=ranked,all_targets=(lang==r['lang'] and set(needed)<=set(ranked)) if needed else None)
 if live:
  start=time.monotonic()
  try:out.update(answer=main.chat(main.ChatRequest(message=q))['answer'])
  except Exception as e:out.update(error=type(e).__name__)
  out.update(seconds=round(time.monotonic()-start,2))
 print(json.dumps(out,ensure_ascii=False),flush=True)
