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

class TestPipelineRegressions(unittest.TestCase):
    def test_sec_contact_is_not_forwarded_to_other_hosts_or_redirects(self):
        from urllib.request import HTTPRedirectHandler

        with patch.dict('os.environ', {'SEC_CONTACT': 'Alpha research sec-test@example.invalid'}):
            with patch('alpha.urlopen') as opener, patch('alpha.time.sleep'):
                opener.return_value.__enter__.return_value.read.return_value = b'ok'
                alpha.fetch('https://www.sec.gov/data')
                initial = opener.call_args.args[0]
                self.assertIn('@', initial.get_header('User-agent'))
                redirected = HTTPRedirectHandler().redirect_request(
                    initial, None, 302, '', {}, 'https://example.invalid/')
                self.assertNotIn('@', str(redirected.header_items()))
                alpha.fetch('https://example.invalid/?address=sec.gov/')
                self.assertNotIn('@', str(opener.call_args.args[0].header_items()))

    def test_full_index_normalizes_dates_and_reports_trailing_gap(self):
        import datetime as dt

        raw = ('123|Example|10-Q|20261207|edgar/data/123/first.txt\n'
               '123|Example|8-K|2026-12-09|edgar/data/123/last.txt\n')
        with patch('alpha.fetch', return_value=raw) as request:
            events, dates, errors = alpha.index_window(dt.date(2026, 12, 7), dt.date(2026, 12, 10))
        request.assert_called_once_with('https://www.sec.gov/Archives/edgar/full-index/2026/QTR4/master.idx')
        self.assertEqual([event['date'] for event in events], ['2026-12-07', '2026-12-09'])
        self.assertEqual(dates, ['2026-12-07', '2026-12-08', '2026-12-09'])
        self.assertEqual(errors, {})

    def test_award_outside_requested_window_is_not_a_current_lead(self):
        result = {'results': [{'internal_id': 1, 'Start Date': '2025-10-01'},
                              {'internal_id': 2, 'Start Date': '2026-12-08'}]}
        with patch('alpha.jget', return_value=result):
            events, _ = alpha.award_events('2026-12-01', '2026-12-11')
        self.assertEqual([event['id'] for event in events], ['AWARD-2'])

    def test_public_broker_listing_requires_matching_invest_issuer(self):
        details = {
            'tradingType': 'invest',
            'instrumentLinkId': 'TEST.US',
            'instrument': {'linkId': 'TEST.US', 'shortName': 'TEST', 'type': 'STOCK',
                           'currency': 'USD', 'exchange': {'countryCode': 'US'},
                           'isin': 'US1234567890', 'description': 'Example Corporation'},
        }

        def page():
            data = {'props': {'pageProps': details}}
            return '<script id="__NEXT_DATA__">' + json.dumps(data) + '</script>'

        with patch('alpha.fetch', return_value=page()):
            evidence = alpha.invest_listing('TEST', 'Example Inc')
            self.assertEqual(evidence['isin'], 'US1234567890')
            self.assertIsNone(alpha.invest_listing('TEST', 'Other Company'))
        details['tradingType'] = 'cfd'
        with patch('alpha.fetch', return_value=page()):
            self.assertIsNone(alpha.invest_listing('TEST', 'Example Inc'))

    def test_replay_rejects_future_input_evidence_before_writing_decisions(self):
        from types import SimpleNamespace

        row = {'ticker': 'TEST', 'date': '2026-11-20',
               'metrics': {**GOOD, 'evidence': [{'filed': '2026-11-21', 'end': '2026-09-30'}]}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            alpha.save(path / 'inputs.json', [row])
            with self.assertRaisesRegex(ValueError, 'Future financial evidence'):
                alpha.replay(SimpleNamespace(inputs=path / 'inputs.json', outcomes=None,
                                             output=path / 'decisions.json'))
            self.assertFalse((path / 'decisions.json').exists())

    def test_replay_does_not_apply_ticker_only_return_to_multiple_events(self):
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            alpha.save(path / 'inputs.json', [
                {'ticker': 'TEST', 'date': '2026-11-20', 'metrics': GOOD, 'accession': 'A'},
                {'ticker': 'TEST', 'date': '2026-11-24', 'metrics': GOOD, 'accession': 'B'},
            ])
            outcome = {'entry_date': '2026-11-25', 'exit_date': '2026-12-11', 'entry': 10, 'exit': 0}
            alpha.save(path / 'outcomes.json', {'TEST': outcome, 'B': outcome})
            with contextlib.redirect_stdout(io.StringIO()):
                alpha.replay(SimpleNamespace(inputs=path / 'inputs.json', outcomes=path / 'outcomes.json',
                                             output=path / 'decisions.json'))
            result = alpha.load(path / 'decisions-results.json', {})
        self.assertEqual([row['return'] for row in result['rows']], [None, -1.0])
        self.assertEqual(result['qualified_priced'], 1)


class TestDiscoveryHomepage(unittest.TestCase):
    def test_bill_is_classified_as_a_lead_from_public_feed(self):
        xml = """<rss><channel><item><guid>BILLS-119s13is</guid>
        <title>S.&amp;nbsp;13 - Example Bill</title><pubDate>Fri, 11 Dec 2026 03:14:00 +0000</pubDate>
        </item></channel></rss>"""
        with patch('alpha.fetch', return_value=xml):
            bill, = alpha.congressional_events()
        self.assertEqual(bill['status'], 'BILL_LEAD_ONLY')
        self.assertEqual(bill['name'], 'S. 13 - Example Bill')
        self.assertEqual(bill['date'], '2026-12-11')

    def test_financial_backlog_keeps_ipo_and_insider_slots(self):
        filings = [dict(id=str(i), form='10-Q', date='2026-12-01') for i in range(100)]
        filings.extend([dict(id='ipo', form='S-1', date='2026-12-14'),
                        dict(id='disclosure', form='8-K', date='2026-12-03'),
                        dict(id='insider', form='4', date='2026-12-11')])
        batch = alpha.filing_queue(filings)[:10]
        seen = {row['id'] for row in batch}
        self.assertTrue({'ipo', 'disclosure', 'insider'}.issubset(seen))
        self.assertLess(batch.index(filings[-3]), batch.index(filings[-2]))

    def test_commercial_discovery_does_not_require_policy_signal(self):
        signals = alpha.classify('The company announced its first commercial shipment.')
        self.assertIn('commercial', signals)
        self.assertNotIn('policy', signals)
        self.assertEqual(alpha.screen(GOOD)['verdict'], 'QUALIFIED_RESEARCH')

    def test_dashboard_keeps_growth_failure_and_independent_discovery_visible(self):
        records = [
            dict(id='A', date='2026-12-14', ticker='LOSS', status='REJECT_GROWTH',
                 decision=alpha.screen({**GOOD, 'op_income': -1e6})),
            dict(id='B', date='2026-12-14', ticker='START', status='IPO_LEAD'),
        ]
        with tempfile.TemporaryDirectory() as tmp, patch.object(alpha, 'ROOT', Path(tmp)):
            alpha.render(records, [], {'processed': 2, 'pending': 8, 'scanned_at': '2026-12-14T10:00:00Z'})
            page = (Path(tmp) / 'DASHBOARD.md').read_text()
        self.assertIn('Failed profitable-growth screen | 1', page)
        self.assertIn('operating income', page)
        self.assertIn('**START**', page)
        self.assertIn('No fully qualified or high-priority candidates', page)


class TestQueueRecovery(unittest.TestCase):
    def test_old_and_recent_filings_get_slots_and_retries_wait(self):
        import datetime as dt

        now = dt.datetime(2026, 12, 15, tzinfo=dt.timezone.utc)
        filings = [dict(id=str(day), form='10-Q', date=f'2026-12-{day:02d}') for day in range(1, 15)]
        filings[0]['retry_after'] = '2026-12-16T00:00:00+00:00'
        batch = alpha.filing_queue(filings, now)
        self.assertEqual([e['id'] for e in batch[:4]], ['2', '3', '4', '14'])
        self.assertEqual(len(batch), 13)
        self.assertEqual(len({e['id'] for e in batch}), len(batch))

    def test_disclosure_can_read_a_prefix_of_a_large_submission(self):
        with patch('alpha.urlopen') as opener:
            response = opener.return_value.__enter__.return_value
            response.read.return_value = b'first commercial shipment'
            self.assertEqual(alpha.fetch('https://example.invalid/filing', prefix_bytes=1024),
                             'first commercial shipment')
            response.read.assert_called_once_with(1024)


class TestShareCountDates(unittest.TestCase):
    def test_pre_ipo_share_count_cannot_price_a_later_reporting_period(self):
        revenue = {'start': '2026-07-01', 'end': '2026-09-30',
                   'filed': '2026-11-12', 'form': '10-Q', 'val': 10000000}
        old_share = {'end': '2026-03-31', 'filed': '2026-06-02', 'form': '10-Q', 'val': 100}
        facts = {'facts': {'us-gaap': {
            'Revenues': {'units': {'USD': [revenue]}},
            'CommonStockSharesOutstanding': {'units': {'shares': [old_share]}},
        }}}
        result = alpha.financials(facts, '2026-11-12')
        self.assertEqual(result['period_end'], '2026-09-30')
        self.assertIsNone(result['shares'])

    def test_replay_treats_legacy_stale_valuation_as_missing(self):
        from types import SimpleNamespace

        row = {'date': '2026-11-12', 'ticker': 'TEST',
               'metrics': {**GOOD, 'market_cap': 2500, 'period_end': '2026-09-30',
                           'evidence': [{'tag': 'CommonStockSharesOutstanding',
                                         'filed': '2026-06-02', 'end': '2026-03-31', 'val': 100}]}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            alpha.save(path / 'input.json', [row])
            with contextlib.redirect_stdout(io.StringIO()):
                alpha.replay(SimpleNamespace(inputs=path / 'input.json', outcomes=None,
                                             output=path / 'decisions.json'))
            decision, = alpha.load(path / 'decisions.json', [])
        self.assertIn('market cap USD', decision['missing'])
        self.assertNotIn('market cap USD', decision['failed'])


class TestScanHealth(unittest.TestCase):
    def test_award_limit_is_a_warning_but_source_failure_still_fails(self):
        for source_failed in (False, True):
            with self.subTest(source_failed=source_failed), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                with (
                    patch.multiple(alpha, ROOT=root, STATE=root),
                    patch('alpha.jget', return_value={}),
                    patch('alpha.current_events', return_value=([], [])),
                    patch('alpha.index_window', return_value=([], [], {})),
                    patch('alpha.policy_events', return_value=[]),
                    patch('alpha.congressional_events', return_value=[]),
                    patch('alpha.award_events', return_value=([], True),
                          side_effect=TimeoutError if source_failed else None),
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    if source_failed:
                        with self.assertRaises(SystemExit) as failure:
                            alpha.run(None)
                        self.assertEqual(failure.exception.code, 2)
                    else:
                        alpha.run(None)
                scan = alpha.load(root / 'live.json', {})['last_scan']
                page = (root / 'DASHBOARD.md').read_text()
                self.assertEqual(scan['processed'], 0)
                self.assertEqual(scan['pending'], 0)
                if source_failed:
                    self.assertIn('USAspending: TimeoutError', scan['errors'])
                else:
                    self.assertEqual(scan['errors'], [])
                    self.assertIn('top 100 awards', scan['warnings'][0])
                    self.assertIn('Coverage warning', page)


class TestResearchAlertFeed(unittest.TestCase):
    def test_early_bands_do_not_change_qualification(self):
        base = dict(period_end='2026-10-31', period_age=59, price_date='2026-12-28',
                    market_cap=260_000_000, liquidity=600_000, runup20=.15,
                    revenue=34_000_000, growth=.32, prior_growth=.20, runway=24,
                    op_income=2_000_000, fcf=1_000_000, dilution=.04)
        for changes, expected in [({'liquidity': 381960}, True), ({'liquidity': 249999}, False),
                                  ({'growth': .22}, True), ({'growth': .19}, False),
                                  ({'liquidity': 381960, 'growth': .22}, False)]:
            metrics = {**base, **changes}
            decision = alpha.screen(metrics)
            self.assertEqual(decision['verdict'], 'REJECT_GROWTH')
            record = dict(date='2026-12-11', metrics=metrics, decision=decision)
            self.assertEqual(bool(alpha.is_early_research(record, '2026-12-29')), expected)

    def test_superseded_alert_retains_marker_and_is_inactive(self):
        record = dict(id='original', cik=1, form='10-Q', ticker='TEST', date='2026-12-19',
                      status='FINANCIAL_LEAD', decision=dict(passed=list(alpha.CORE_FINANCIAL_CHECKS),
                                                             failed=[], missing=[]))
        newer = dict(id='newer', cik=1, form='10-Q', ticker='TEST', date='2026-12-28',
                     status='REJECT_GROWTH', decision=dict(passed=[], failed=['cash runway'], missing=[]))
        with tempfile.TemporaryDirectory() as tmp, patch.object(alpha, 'STATE', Path(tmp)):
            alpha.publish_research_alerts([record], '2026-12-27T14:00:00Z')
            alpha.publish_research_alerts([record, newer], '2026-12-29T14:00:00Z')
            alerts = alpha.load(Path(tmp) / 'research-alerts.json', [])
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]['id'], 'original-FINANCIAL_LEAD')
        self.assertEqual(alerts[0]['detected_at'], '2026-12-27T14:00:00Z')
        self.assertFalse(alerts[0]['current'])

    def test_early_research_requires_only_a_near_dilution_miss_and_verified_liquidity(self):
        passed = (alpha.CORE_FINANCIAL_CHECKS - {'share dilution'} |
                  (alpha.PRICE_CHECKS - alpha.VALUATION_CHECKS))
        record = dict(id='early', ticker='TEST', date='2026-12-10', status='REJECT_GROWTH',
                      decision=dict(passed=sorted(passed), failed=['share dilution'], missing=[]),
                      metrics=dict(period_end='2026-10-31', price_date='2026-12-28', dilution=.153))
        self.assertTrue(alpha.is_early_research(record, '2026-12-29'))
        with tempfile.TemporaryDirectory() as tmp, patch.object(alpha, 'STATE', Path(tmp)):
            alpha.publish_research_alerts([record], '2026-12-29T15:00:00Z')
            alerts = alpha.load(Path(tmp) / 'research-alerts.json', [])
        self.assertEqual([a['tier'] for a in alerts], ['EARLY_RESEARCH'])
        record['metrics']['price_date'] = '2026-12-11'
        self.assertFalse(alpha.is_early_research(record, '2026-12-29'))
        record['metrics']['price_date'] = '2026-12-28'
        record['decision']['passed'].remove('median daily dollar volume')
        self.assertFalse(alpha.is_early_research(record, '2026-12-29'))

    def test_reviewed_liquidity_records_failure_and_expires(self):
        metrics = dict(period_end='2026-10-31', period_age=40, revenue=30_000_000,
                       growth=.27, prior_growth=.25, runway=24, op_income=2_000_000,
                       fcf=1_000_000, dilution=.01)
        record = dict(id='filing', date='2026-12-10', ticker='TEST', metrics=metrics,
                      decision=alpha.screen(metrics))
        records = [record]
        reviews = {'filing': {'market_liquidity': {'date': '2026-12-28',
                    'median_daily_dollar_volume': 381960, 'source': 'https://example.com/history'}}}
        alpha.apply_reviewed_liquidity(records, reviews, '2026-12-29')
        self.assertEqual(records[-1]['decision']['failed'], ['median daily dollar volume'])
        self.assertNotIn('market_cap', records[-1]['metrics'])
        alpha.apply_reviewed_liquidity(records, reviews, '2027-01-05')
        self.assertIn('median daily dollar volume', records[-1]['decision']['missing'])

    def test_reviewed_market_snapshot_does_not_override_newer_automated_data(self):
        metrics = dict(period_end='2026-10-31', period_age=55, cash=10_000_000, debt=20_000_000,
                       annual_revenue=100_000_000, annual_op_income=10_000_000)
        record = dict(id='filing', date='2026-12-10', ticker='TEST', metrics=metrics,
                      decision=alpha.screen(metrics))
        records = [record]
        reviews = {'filing': {'market_liquidity': {'date': '2026-12-28',
                    'median_daily_dollar_volume': 381960, 'source': 'https://example.com/history',
                    'market_cap': 200_000_000, 'runup20': -.07}}}
        alpha.apply_reviewed_liquidity(records, reviews, '2026-12-29')
        self.assertEqual(records[-1]['metrics']['price_date'], '2026-12-28')
        self.assertEqual(records[-1]['metrics']['ev_op'], 21)
        latest = records[-1]['metrics']
        latest['shares'] = 10_000_000
        alpha.apply_price(latest, dict(price=21, price_date='2026-12-29', liquidity=550_000, runup20=-.03))
        alpha.apply_reviewed_liquidity(records, reviews, '2026-12-30')
        self.assertEqual(records[-1]['metrics']['liquidity'], 550_000)
        self.assertNotIn('reviewed_market_snapshot', latest)

    def test_feed_keeps_new_watchlist_and_valuation_cases_once(self):
        def record(identifier, status, failures=(), date='2026-12-29'):
            return dict(id=identifier, ticker=identifier, status=status, date=date,
                        decision=dict(passed=list(alpha.CORE_FINANCIAL_CHECKS),
                                      failed=list(failures), missing=['material risk review']))

        records = [
            record('A', 'FINANCIAL_LEAD'),
            record('B', 'REJECT_GROWTH', ['EV / annual operating income']),
            record('C', 'REJECT_GROWTH', ['median daily dollar volume']),
            record('D', 'FINANCIAL_LEAD', date='2026-12-04'),
        ]
        with tempfile.TemporaryDirectory() as tmp, patch.object(alpha, 'STATE', Path(tmp)):
            alpha.publish_research_alerts(records, '2026-12-29T14:00:00Z')
            alpha.publish_research_alerts(records, '2026-12-29T15:00:00Z')
            alerts = alpha.load(Path(tmp) / 'research-alerts.json', [])
        self.assertEqual([(a['ticker'], a['tier']) for a in alerts],
                         [('A', 'FINANCIAL_LEAD'), ('B', 'VALUATION_WATCH')])
        self.assertEqual(alerts[1]['failed'], ['EV / annual operating income'])

    def test_existing_filing_can_clear_valuation_and_alert_once(self):
        metrics = dict(period_end='2026-10-31', period_age=34, revenue=30_000_000,
                       growth=.27, prior_growth=.25, runway=24, op_income=2_000_000,
                       fcf=1_000_000, dilution=.01, shares=10_000_000,
                       cash=10_000_000, debt=20_000_000, annual_revenue=100_000_000,
                       annual_op_income=10_000_000, risk_clear=None, t212=True)
        alpha.apply_price(metrics, dict(price=50, price_date='2026-12-03',
                                        liquidity=1_000_000, runup20=.10))
        metrics.pop('price')
        prior = dict(id='filing', cik=1, form='10-Q', date='2026-12-04', ticker='TEST',
                     status='REJECT_GROWTH', metrics=metrics, decision=alpha.screen(metrics))
        state = dict(records=[prior], pending={})
        close = dict(price=20, price_date='2026-12-28', liquidity=1_000_000, runup20=-.05)
        with patch.object(alpha, 'price_data', return_value=close) as fetch_price, \
             patch.object(alpha.time, 'sleep'):
            result = alpha.refresh_valuations(state, '2026-12-29', 2, float('inf'), {}, {}, [])
            self.assertEqual(alpha.refresh_valuations(state, '2026-12-29', 2, float('inf'),
                                                      {}, {}, []), [])
        fetch_price.assert_called_once_with('TEST', '2026-12-29', dated=True)
        self.assertEqual(result[0]['status'], 'HIGH_PRIORITY_REVIEW')
        self.assertEqual(result[0]['date'], prior['date'])
        self.assertEqual(result[0]['metrics']['ev_op'], 21)
        self.assertNotIn('price', result[0]['metrics'])
        self.assertEqual(prior['metrics']['ev_op'], 51)
        with tempfile.TemporaryDirectory() as tmp, patch.object(alpha, 'STATE', Path(tmp)):
            for hour in (14, 15):
                alpha.publish_research_alerts([prior, *result], f'2026-12-29T{hour}:00:00Z')
            alerts = alpha.load(Path(tmp) / 'research-alerts.json', [])
        self.assertEqual([a['id'] for a in alerts], ['filing-HIGH_PRIORITY_REVIEW'])

        pending = dict(id='newer', cik=1, form='10-Q', date='2026-12-29')
        self.assertEqual(alpha.valuation_candidates([prior], [pending], {}, '2026-12-29'), [])
        self.assertEqual(alpha.valuation_candidates([prior], [], {}, '2027-04-01'), [])


if __name__ == '__main__':
    unittest.main()
