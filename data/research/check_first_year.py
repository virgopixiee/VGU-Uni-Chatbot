"""From project root run python data/research/check_first_year.py > results.csv after building pages."""
from pathlib import Path
import csv,os,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
os.environ.update(PYTHON_DOTENV_DISABLED='1',LLM_PROVIDER='ollama',PAGES_DATA_FILE=str(root/'data/pages.json'))
import main
from scripts.build_pages import read_rows
def run():
    main.load_index()
    rows=read_rows(root/'data/curated/knowledge_base_v4.xlsx')
    ids={(r['language'],r['question']):r['group_id'] for r in rows if r['language'] in ('en','vi')}
    if not main.pages or len(main.pages)!=len(ids) or {(p.lang,p.title) for p in main.pages}!=set(ids):
        raise RuntimeError('Rebuild pages and check unique titles before testing')
    w=csv.writer(sys.stdout)
    w.writerow(['id','route','language_matches','ranked_groups','first_title'])
    with Path(__file__).with_name('first-year.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            lang,hits=main.find_sources(row['question'])
            w.writerow([row['id'],lang,lang==row['lang'],' '.join(ids[h.page.lang,h.page.title] for h in hits),hits[0].page.title if hits else ''])
if __name__=='__main__':
    run()
