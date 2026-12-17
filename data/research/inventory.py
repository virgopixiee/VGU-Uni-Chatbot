"""Read-only corpus diagnostics. Regenerate group inventory and question bank."""
import csv,json,collections,re
from pathlib import Path
from validate import read_corpus
root=Path(__file__).parent
corpus,groups=read_corpus()
reviews=json.load(open(root.parent/'eval/reports/manual_source_checks.json'))['reviews']
expiry=collections.defaultdict(list)
for r in reviews:
 for c in r['checks']:expiry[c['group_id']].append(r['expires_on'])
rank={int(x['id']):x for x in csv.DictReader((root/'ranking.csv').open())}
qs=list(csv.DictReader((root/'questions.psv').open(),delimiter='|'))
freq=collections.Counter(int(i) for q in rank.values() for i in q['v4_rank'].split())
print('manual links',len(reviews),'linked groups',len(expiry))
with (root/'group-inventory.csv').open('w',encoding='utf-8-sig') as f:
 w=csv.writer(f)
 w.writerow(['group','status','risk','review_due','earliest_linked_manual_expiry','top6_count_in_100','topic','source','signals'])
 for group in sorted(groups):
  rows=[r for r in corpus.values() if r['group_id']==group]
  en=next(r for r in rows if r['language']=='en')
  flags=[]
  for r in rows:
   if re.search(r'\n\s*#|^#',r['answer']):flags.append('markdown-heading')
   if len(r['answer'])>900:flags.append('long-answer')
   if len(r['question'])>150:flags.append('long-title')
   if r['answer'].strip()!=r['answer']:flags.append('outer-whitespace')
  if len(set(r['verification_status'] for r in rows))!=1:flags.append('status-difference')
  w.writerow([group,en['verification_status'],en['risk_level'],en['review_due'],min(expiry.get(group,[''])),freq[int(group[4:7])],en['question'],en['source'],', '.join(sorted(set(flags)))])
with (root/'question-bank.csv').open('w',encoding='utf-8-sig') as f:
 w=csv.writer(f)
 w.writerow(['id','level','persona','language','question','expected_behavior_or_evidence','candidate_groups_v4','main_first','v4_first'])
 for n,q in enumerate(qs,1):
  assert q['question']==rank[n]['question']
  refs={17:'28',18:'30'}.get(n,q['groups'])
  w.writerow([n,q['level'],q['persona'],q['lang'],q['question'],q['expected'],refs,rank[n]['main_rank'].split()[0],rank[n]['v4_rank'].split()[0]])
print('signals',collections.Counter(s for r in csv.DictReader((root/'group-inventory.csv').open(encoding='utf-8-sig')) for s in r['signals'].split(', ') if s))
