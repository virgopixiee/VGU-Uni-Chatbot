"""Run with PYTHONPATH=.:data python data/research/compare.py from f9649d7. Requires local git commit 4132ae0."""
from pathlib import Path
import csv,json,os,subprocess,tempfile,sys,hashlib,time,logging
os.environ.update(PYTHON_DOTENV_DISABLED='1',LLM_PROVIDER='ollama',OLLAMA_URL='http://127.0.0.1:21549' if '--candidate-live' in sys.argv else 'http://127.0.0.1:21548',OLLAMA_MODEL='gemma3:1b')
import main,httpx
from scripts import build_pages as bp
from backend.pages import deserialize_pages,Page
from dataclasses import replace
root=Path(__file__).parent
bank=list(csv.DictReader((root/'questions.psv').open(),delimiter='|'))
assert len(bank)==100 and len({q['question'] for q in bank})==100
logging.disable(logging.INFO)
def load(old):
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'knowledge_base.xlsx'
  p.write_bytes(subprocess.check_output(['git','show','4132ae0:data/curated/knowledge_base.xlsx']) if old else Path('data/curated/knowledge_base_v4.xlsx').read_bytes())
  prev=bp.CURATED_DIR
  bp.CURATED_DIR=p.parent
  rows=bp.read_rows(p)
  ids={(r['language'],r['question']):int(r['group_id'][4:7]) for r in rows}
  pages=deserialize_pages(bp.sheet_pages())
  bp.CURATED_DIR=prev
  print('digest',hashlib.sha256(p.read_bytes()).hexdigest(),len(pages))
  return pages,ids
old,oldids=load(True)
new,newids=load(False)
assert len(old)==342 and len(new)==362
assert new==deserialize_pages(json.loads(Path('data/pages.json').read_text()))
if len(sys.argv)>1 and sys.argv[1]=='--main-live':
 main.pages=old
 main.pages_by_lang={l:[p for p in old if p.lang==l] for l in ['en','vi']}
 for i in range(40):
  try:
   tags=httpx.get(os.environ['OLLAMA_URL']+'/api/tags').json()['models']
   break
  except httpx.ConnectError:time.sleep(.5)
 print(next(m['digest'] for m in tags if m['name']=='gemma3:1b'))
 with (root/'main-live.jsonl').open('w') as f:
  for n in [57,58,59,60,63,64,67,69,3,4,13,23,25,31,33,41,55,1,5,7,61,62,65,66,68,70,71,72,73,74,75,76,77,83,93]:
   q=bank[n-1]['question']
   lang,hits=main.find_sources(q)
   item=dict(id=n,question=q,route=lang,ranked=[oldids[h.page.lang,h.page.title] for h in hits])
   try:item['answer']=main.chat(main.ChatRequest(message=q))['answer']
   except Exception as e:item['error']=type(e).__name__
   print(json.dumps(item,ensure_ascii=False),file=f,flush=True)
 sys.exit()
# In-memory experiment only. Negative IDs are candidate documents, never workbook records.
fy=next(p.url for p in new if newids[p.lang,p.title]==34)
trial=list(new)
trialids=newids.copy()
examples=[
('Foundation Year CSE subjects in year one','CSE Foundation Year examples include Introduction to Programming, Exploring Computer Science and German by group. Check your cohort schedule.',
 'Các môn năm nhất CSE trong năm dự bị','Ví dụ năm đầu gồm Nhập môn lập trình, Khám phá khoa học máy tính và tiếng Đức theo nhóm. Xem thời khóa biểu của khóa mình.'),
('Introduction to Programming in Foundation Year (60SCI025)','Introduction to Programming emphasizes Python and problem solving.',
 'Nhập môn lập trình năm dự bị (Introduction to Programming, 60SCI025)','Môn nhập môn lập trình chú trọng ngôn ngữ Python và giải quyết vấn đề.'),
('Exploring Computer Science overview (Exploring CS, 60SCI026)','Exploring Computer Science surveys data representation, algorithms, networks and AI.',
 'Khám phá khoa học máy tính (Exploring Computer Science, Exploring CS, 60SCI026)','Exploring CS giới thiệu biểu diễn dữ liệu, thuật toán, mạng và AI.'),
('German in Foundation Year, A1.1 and course timing','The FY regulations describe four German courses. Completing all four within Foundation Year is not required.',
 'Tiếng Đức năm dự bị từ A1.1','Quy định năm dự bị mô tả bốn học phần tiếng Đức. Không bắt buộc hoàn thành cả bốn trong năm dự bị.'),
('Applied Math for Computer Science in first year','Student example only. Applied Math covered probability, random variables, discrete and continuous distributions and the normal distribution. Confirm coverage for your class.',
 'Toán ứng dụng cho CSE năm nhất (Applied Math)','Ví dụ từ một lớp về xác suất thống kê, biến ngẫu nhiên, phân phối rời rạc, liên tục và phân phối chuẩn. Phạm vi tùy lớp.')]
focused='--focused' in sys.argv
if focused:
 # Development follow-up after observing the first experiment. Do not interpret as held-out.
 titles=[
 ('First-year CSE classes besides languages','Năm nhất khoa học máy tính học những môn gì ngoài ngoại ngữ?'),
 ('Foundation module 60SCI025 Introduction to Programming with Python','Học lập trình Python trong môn Introduction to Programming năm dự bị (60SCI025)'),
 ('Exploring CS survey module 60SCI026','Môn Exploring CS học gì? Khám phá khoa học máy tính (60SCI026)'),
 ('German language progression A1.1 in Foundation Year','Tiếng Đức năm dự bị từ A1.1'),
 ('Applied Math for CS, probability and statistics','Toán ứng dụng CSE, xác suất thống kê và phân phối chuẩn (Applied Math)')]
 examples=[(e,a,v,b) for (_,a,_,b),(e,v) in zip(examples,titles)]
for i,(t,a,v,b) in enumerate(examples,1):
 for l,title,ans in [('en',t,a),('vi',v,b)]:
  trial.append(Page(fy if i!=5 else 'local-observation',title,title+'\n'+ans+'\nTopic: foundation year',l))
  trialids[l,title]=-i
if '--candidate-live' in sys.argv:
 assert focused
 main.pages=trial
 main.pages_by_lang={l:[p for p in trial if p.lang==l] for l in ['en','vi']}
 for i in range(40):
  try:
   tags=httpx.get(os.environ['OLLAMA_URL']+'/api/tags').json()['models']
   break
  except httpx.ConnectError:time.sleep(.5)
 print(next(m['digest'] for m in tags if m['name']=='gemma3:1b'))
 with (root/'candidate-live.jsonl').open('w') as f:
  for n in [57,58,59,60,63,64,65,66,67,69,70,74,75]:
   q=bank[n-1]['question']
   lang,hits=main.find_sources(q)
   item=dict(id=n,question=q,route=lang,ranked=[trialids[h.page.lang,h.page.title] for h in hits])
   try:item['answer']=main.chat(main.ChatRequest(message=q))['answer']
   except Exception as e:item['error']=type(e).__name__
   print(json.dumps(item,ensure_ascii=False),file=f,flush=True)
 sys.exit()
def rank(pages,ids):
 main.pages_by_lang={l:[p for p in pages if p.lang==l] for l in ['en','vi']}
 out=[]
 for n,q in enumerate(bank,1):
  lang,hits=main.find_sources(q['question'])
  out.append([lang,[ids[h.page.lang,h.page.title] for h in hits]])
 return out
ranks=[rank(*pair) for pair in [(old,oldids),(new,newids),(trial,trialids)]]
for name,items in zip(['main','v4','trial'],ranks):
 print(name,'misroutes',[n for n,(q,(l,r)) in enumerate(zip(bank,items),1) if q['lang']!=l])
with (root/('focused.csv' if focused else 'ranking.csv')).open('w') as f:
 w=csv.writer(f)
 w.writerow(['id','question','main_lang','main_rank','v4_lang','v4_rank','trial_lang','trial_rank'])
 for n,(q,*results) in enumerate(zip(bank,*ranks),1):
  w.writerow([n,q['question'],*[s for l,r in results for s in (l,' '.join(map(str,r)))]])
targets={57:[-1],58:[-1],59:[-5],60:[-5],63:[-2],64:[-2],65:[-2],66:[-3,-2],67:[-3,-2],68:[-3],69:[-4],70:[-4],73:[-1],74:[-3],75:[-5]}
print('candidate misses',[n for n,t in targets.items() if not set(t)<=set(ranks[2][n-1][1]) or ranks[2][n-1][0]!=bank[n-1]['lang']])
from validate import read_cases,read_corpus
from evaluate import evaluate,load_pages
c,_=read_corpus()
pages,keys,langs=load_pages(c)
bundle=pages+trial[len(new):],keys|{k:str(v) for k,v in trialids.items() if v<0},langs
for suite in ['eval','acceptance','development']:
 cases=[q for q in read_cases(suite) if q['language'] in ('en','vi') and q['answerability']=='answerable']
 a,b=[evaluate(c,cases,x)['cases'] for x in [(pages,keys,langs),bundle]]
 for lang in ('en','vi'):
  def ok(x):return not x['missing_claims']
  lost=[x['query_id'] for x,y in zip(a,b) if x['language']==lang and ok(x) and not ok(y)]
  print(suite,lang,'before/after',*[sum(ok(u) and u['language']==lang for u in z) for z in (a,b)],'lost',lost)
