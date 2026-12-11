import unittest, tempfile, json, contextlib, io
from pathlib import Path
from unittest.mock import patch
import alpha

GOOD=dict(period_age=51,market_cap=200e6,liquidity=2e6,revenue=20e6,growth=.5,prior_growth=.22,runway=24,op_income=3e6,fcf=2e6,dilution=.03,ev_sales=3,ev_op=20,runup20=.05,risk_clear=True,t212=True)
class TestRules(unittest.TestCase):
    def test_complete(self):self.assertEqual(alpha.screen(GOOD)['verdict'],'QUALIFIED_RESEARCH')
    def test_missing(self):self.assertEqual(alpha.screen({**GOOD,'t212':None})['verdict'],'REVIEW_MISSING')
    def test_growth(self):self.assertIn('quarterly revenue growth',alpha.screen({**GOOD,'growth':.02})['failed'])
    def test_dilution(self):self.assertIn('share dilution',alpha.screen({**GOOD,'dilution':.70})['failed'])
    def test_cash(self):self.assertIn('cash runway',alpha.screen({**GOOD,'runway':6})['failed'])
    def test_risk(self):self.assertIn('material risk review',alpha.screen({**GOOD,'risk_clear':False})['failed'])
    def test_price(self):self.assertIn('20-session price runup',alpha.screen({**GOOD,'runup20':.8})['failed'])
    def test_expensive(self):self.assertIn('EV / annual sales',alpha.screen({**GOOD,'ev_sales':40})['failed'])
    def test_zero_is_not_missing(self):self.assertIn('operating income',alpha.screen({**GOOD,'op_income':0})['failed'])
    def test_disruptive_does_not_qualify(self):
        d=alpha.screen({**GOOD,'op_income':-1e6});self.assertEqual(d['verdict'],'REJECT_GROWTH');self.assertTrue(d['alternative_routes'])
    def test_contract_requires_verification(self):self.assertFalse(alpha.alternative_routes({'contract_ratio':.8,'runway':24}))
    def test_contract_review(self):self.assertTrue(alpha.alternative_routes({'contract_ratio':.8,'runway':24,'funded_contract_verified':True}))
    def test_negative_value(self):self.assertIn('EV / annual sales',alpha.screen({**GOOD,'ev_sales':-3})['failed'])
class TestData(unittest.TestCase):
    def test_index(self):
        e=alpha.index_events('CIK|Company Name|Form Type|Date Filed|Filename\n123|Example|10-Q|2026-11-20|edgar/data/123/0000000123-26-000001.txt\n123|Example|13F-HR|2026-11-20|edgar/data/123/a.txt');self.assertEqual(len(e),1);self.assertEqual(e[0]['cik'],123)
    def test_atom(self):
        s='<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>8-K - Example</title><updated>2026-11-20T12:00:00-05:00</updated><category term="8-K"/><link href="https://www.sec.gov/Archives/edgar/data/123/000000012326000001/0000000123-26-000001-index.htm"/></entry></feed>'
        self.assertEqual(alpha.atom_events(s)[0]['id'],'0000000123-26-000001')
    def test_future_excluded(self):
        def row(v, filed, start='2026-07-01',end='2026-09-30'):return dict(val=v,filed=filed,start=start,end=end,form='10-Q',accn='X')
        facts={'facts':{'us-gaap':{'Revenues':{'units':{'USD':[row(30,'2026-11-20'),row(999,'2026-12-01'),row(20,'2025-11-20','2025-07-01','2025-09-30')]}}}}}
        r=alpha.financials(facts,'2026-11-20');self.assertEqual(r['revenue'],30);self.assertAlmostEqual(r['growth'],.5);self.assertTrue(all(x['filed']<='2026-11-20' for x in r['evidence']))
    def test_same_day_price_excluded(self):
        import datetime as dt
        data='timestamp,open,close,volume\n'+'\n'.join(f'{dt.date(2026,10,1)+dt.timedelta(days=i)},{10+i},{10+i},100000' for i in range(30))
        with patch('alpha.fetch',return_value=data):
            x=alpha.price_data('TEST','2026-10-30');self.assertEqual(x['price_date'],'2026-10-29');self.assertEqual(x['price'],38)
    def test_no_future_outcome(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);alpha.save(p/'i.json',[{'ticker':'TEST','date':'2026-11-20','metrics':GOOD}]);alpha.save(p/'o.json',{'TEST':{'entry_date':'2026-11-20','entry':10,'exit':20}})
            with contextlib.redirect_stdout(io.StringIO()):alpha.replay(SimpleNamespace(inputs=str(p/'i.json'),outcomes=str(p/'o.json'),output=str(p/'d.json')))
            r=alpha.load(p/'d-results.json',{});self.assertIsNone(r['rows'][0]['return'])
    def test_classify(self):self.assertIn('contract',alpha.classify('<p>We signed a government contract.</p>'))
    def test_insider_options_excluded(self):
        text='<ownershipDocument><issuer><issuerTradingSymbol>TEST</issuerTradingSymbol></issuer><nonDerivativeTransaction><transactionCoding><transactionCode>A</transactionCode></transactionCoding><transactionAmounts><transactionShares><value>100000</value></transactionShares><transactionPricePerShare><value>5</value></transactionPricePerShare><transactionAcquiredDisposedCode><value>A</value></transactionAcquiredDisposedCode></transactionAmounts></nonDerivativeTransaction></ownershipDocument>'
        self.assertEqual(alpha.insider_purchase(text)['transactions'],0)
        self.assertEqual(alpha.insider_purchase(text.replace('<transactionCode>A','<transactionCode>P'))['purchase_value_usd_unverified_currency'],500000)
    def test_missing_cash_not_zero(self):self.assertIsNone(alpha.financials({},'2026-11-20')['runway'])
    def test_no_paid_endpoint(self):
        source=Path(alpha.__file__).read_text();self.assertNotIn('/query/v1/',source);self.assertNotIn('/equity/orders',source)
if __name__=='__main__':unittest.main()
