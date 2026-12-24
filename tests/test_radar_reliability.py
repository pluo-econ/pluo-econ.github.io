import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import daily_update as daily
from tinbergen_source import harvest,parse_detail
from reassess_history import apply_work

DETAIL = '''<h1>26-001/III - Dynamic covariance matrices</h1>
<div class="t-event-detail-header__list-item__header">Publication date</div><div>December 1, 2026</div>
<div class="t-event-detail-header__list-item__header">Authors</div><div>A. Author</div>
<a href="https://papers.tinbergen.nl/26001.pdf">Download</a>
<div class="s-cms-content  t-cms-content"><p>Score-driven model.</p></div>'''
class ReliabilityTests(unittest.TestCase):
    def test_tinbergen_pagination(self):
        pages={'https://tinbergen.nl/discussion-papers':'<a href="/discussion-paper/1/26-001-iii-test">Dynamic covariance matrices</a><a rel="next" href="/discussion-papers/page=1">Next</a>',
               'https://tinbergen.nl/discussion-papers/page=1':'<a href="/discussion-paper/2/25-001-iii-test">Older</a>',
               'https://tinbergen.nl/discussion-paper/1/26-001-iii-test':DETAIL}
        rows=harvest('2026-01-01',lambda t:True,get=pages.__getitem__)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['jc'],'TI')
    def test_tinbergen_markup_failure(self):
        with self.assertRaises(ValueError):parse_detail('<html>Changed</html>','url')
    def test_tinbergen_loop_failure(self):
        page='<a href="/discussion-paper/1/26-001-iii-test">Title</a><a rel="next" href="/discussion-papers">Next</a>'
        with self.assertRaises(RuntimeError):harvest('2026-01-01',lambda t:False,get=lambda u:page)
    def test_crossref_all_pages(self):
        responses=[{'message':{'items':[{'DOI':'1'},{'DOI':'2'}],'next-cursor':'two'}},{'message':{'items':[{'DOI':'3'}]}}]
        with patch.object(daily,'get_json',side_effect=responses),patch.object(daily.time,'sleep'):
            result=daily.get_paginated_metadata('https://api.crossref.org/works?rows=2')
        self.assertEqual(len(result['message']['items']),3)
    def test_failure_not_silent_complete(self):
        with patch.object(daily,'get_json',side_effect=RuntimeError('offline')):
            with self.assertRaises(RuntimeError):daily.get_paginated_metadata('https://api.crossref.org/works?rows=2')
    def test_reassessment_retains_followed_scholar(self):
        old={'t':'Covariance matrices','fs':['A'],'doi':'10.1/x','p':'B','tp':[],'custom':'preserve'}
        w={'title':'Covariance matrices','abstract_inverted_index':{'Score-driven':[0],'covariance':[1],'matrix':[2]}}
        row=apply_work(w,old)
        self.assertEqual(row['fs'],['A']);self.assertEqual(row['custom'],'preserve');self.assertTrue(row['tp'])
        self.assertEqual(old['tp'],[])
    def test_missing_abstract_kept_unresolved(self):self.assertIsNone(apply_work({'title':'Covariance matrix'}))
    def test_unrelated_abstract_not_promoted(self):
        self.assertIsNone(apply_work({'title':'Travel diaries','abstract_inverted_index':{'Tourism':[0]}}))


class EmailTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp=tempfile.TemporaryDirectory();self.data=Path(self.tmp.name)
        self.row={'t':'Covariance matrices','j':'Journal','jc':'J','a':'Author','d':'2026-12-21','y':'2026','u':'https://example.org','fs':[],'tp':[],'ab':''}
    def tearDown(self):self.tmp.cleanup()
    def test_missing_credentials_do_not_report_success(self):
        with patch.dict(daily.os.environ,{},clear=True),patch.object(daily,'DATA_DIR',self.data):
            with self.assertRaises(RuntimeError):daily.send_email_digest('2026-12-21',[self.row],1,'OK',b'')
    def test_success_only_once_per_day(self):
        with patch.dict(daily.os.environ,{'SMTP_USER':'fixture','SMTP_PASS':'fixture'},clear=True),patch.object(daily,'DATA_DIR',self.data),patch.object(daily.smtplib,'SMTP_SSL') as smtp:
            self.assertTrue(daily.send_email_digest('2026-12-21',[self.row],1,'OK',b''))
            self.assertFalse(daily.send_email_digest('2026-12-21',[self.row],1,'OK',b''))
            self.assertEqual(smtp.return_value.__enter__.return_value.send_message.call_count,1)
    def test_ambiguous_delivery_requires_review(self):
        import json
        with patch.dict(daily.os.environ,{'SMTP_USER':'fixture','SMTP_PASS':'fixture'},clear=True),patch.object(daily,'DATA_DIR',self.data),patch.object(daily.smtplib,'SMTP_SSL') as smtp:
            smtp.return_value.__enter__.return_value.send_message.side_effect=OSError('fixture disconnect')
            with self.assertRaises(OSError):daily.send_email_digest('2026-12-21',[self.row],1,'OK',b'')
            self.assertEqual(json.loads((self.data/'email_delivery.json').read_text())['2026-12-21']['status'],'delivery_unknown')
            with self.assertRaises(RuntimeError):daily.send_email_digest('2026-12-21',[self.row],1,'OK',b'')
            self.assertEqual(smtp.return_value.__enter__.return_value.send_message.call_count,1)

class ArxivTests(unittest.TestCase):
    def test_arxiv_paginates_until_old_submission(self):
        import io
        from unittest.mock import MagicMock
        def feed(date, identifier):
            return f'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>https://arxiv.org/abs/{identifier}</id><title>Dynamic covariance matrices</title><published>{date}T00:00:00Z</published><summary>Score-driven covariance model</summary></entry></feed>'.encode()
        responses=[]
        for date,identifier in [('2026-12-10','2612.00001'),('2026-10-01','2610.00001')]:
            context=MagicMock();context.__enter__.return_value=io.BytesIO(feed(date,identifier));responses.append(context)
        for _ in range(4):
            context=MagicMock();context.__enter__.return_value=io.BytesIO(b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"></rdf:RDF>');responses.append(context)
        with patch.object(daily.urllib.request,'urlopen',side_effect=responses) as fetch,patch.object(daily,'get_paginated_metadata',return_value={'message':{'items':[]}}),patch('tinbergen_source.harvest',return_value=[]),patch.object(daily.time,'sleep'):
            errors=[];rows,ok=daily.harvest_working_papers(set(),set(),'2026-12-01',errors,max_per_source=1)
        self.assertEqual(fetch.call_count,6);self.assertEqual(len(rows),1);self.assertEqual(ok,5);self.assertFalse(errors)
        self.assertIn('start=1',fetch.call_args_list[1].args[0].full_url)



class HistoryResumeTests(unittest.TestCase):
    def test_seen_doi_reassessment_and_resumption(self):
        import json, tempfile
        import reassess_history as history
        with tempfile.TemporaryDirectory() as temp:
            data=Path(temp)
            (data/'baseline.json').write_text(json.dumps({'all_retrieved_dois':['10.1/one','10.1/two']}))
            (data/'radar.json').write_text(json.dumps({'updated_at':'2026-12-21','stats':{},'rows':[{'t':'Covariance matrices','doi':'10.1/one','ab':'','p':'B','tp':[],'fs':['Followed'],'custom':'keep'}]}))
            def response(url,**kwargs):
                if 'openalex' in url:
                    return {'results':[{'doi':'https://doi.org/10.1/two','title':'Covariance matrices','abstract_inverted_index':{'Score-driven':[0],'covariance':[1]},'primary_location':{'source':{'display_name':'Journal of Econometrics'}}}]}
                return {'message':{'DOI':'10.1/one','title':['Covariance matrices'],'abstract':'Score-driven covariance estimation'}}
            with patch.object(history,'DATA',data),patch.object(history.radar_api,'get_json',side_effect=response),patch.object(history.time,'sleep'),patch.object(sys,'argv',['reassess_history','--limit','50']):
                history.main()
            rows=json.loads((data/'radar.json').read_text())['rows'];self.assertEqual(len(rows),2)
            self.assertEqual(rows[0]['fs'],['Followed']);self.assertEqual(rows[0]['custom'],'keep');self.assertTrue(rows[0]['ab'])
            self.assertEqual(rows[1]['jc'],'JoE');self.assertFalse((data/'pending_email.json').exists())
            with patch.object(history,'DATA',data),patch.object(history.radar_api,'get_json') as fetch,patch.object(sys,'argv',['reassess_history','--limit','50']):
                history.main();fetch.assert_not_called()

if __name__=='__main__':unittest.main()
