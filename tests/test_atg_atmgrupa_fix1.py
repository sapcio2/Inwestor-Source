import ast,re,unittest
from pathlib import Path
REPO=Path(__file__).resolve().parents[1]
def load():
    hits=[]
    for p in (REPO/'app').rglob('*.py'):
        s=p.read_text(encoding='utf-8')
        if 'def _company_matches(' in s and 'def _watchlist_company_matches(' in s: hits.append((p,s))
    assert len(hits)==1, hits
    p,s=hits[0]; tree=ast.parse(s); wanted={'_normalize','_company_matches','_watchlist_company_matches'}
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in wanted]; ns={'re':re}; exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns); return p,ns
TARGET,NS=load(); cm=NS['_company_matches']; wm=NS['_watchlist_company_matches']
class Tests(unittest.TestCase):
    def test_calendar_atg(self): self.assertTrue(cm('ATMGRUPA: Wyniki finansowe PSr /2026','ATG','ATM Grupa SA','https://www.bankier.pl/wiadomosc/ATMGRUPA-Wyniki-finansowe-PSr-2026-9204704.html'))
    def test_watchlist_atg(self): self.assertTrue(wm('ATMGRUPA: Wyniki finansowe PSr /2026','ATG','ATM Grupa SA'))
    def test_no_false_group(self):
        self.assertFalse(cm('XYZGRUPA: Wyniki finansowe PSr /2026','ATG','ATM Grupa SA',''))
        self.assertFalse(wm('XYZGRUPA: Wyniki finansowe PSr /2026','ATG','ATM Grupa SA'))
    def test_ticker_still(self): self.assertTrue(cm('ATG: Wyniki finansowe PSr /2026','ATG','ATM Grupa SA',''))
    def test_marker(self): self.assertIn('ATG FIX1: exact compact issuer/company match',TARGET.read_text(encoding='utf-8'))
if __name__=='__main__': unittest.main(verbosity=2)
