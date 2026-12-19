import unittest, threading, requests, hashlib, base64
from unittest.mock import patch
import tests  # Set isolated PUNCH_HOME before importing the engine.
import browser_auth as b

class Browser(unittest.TestCase):
    def test_return(self):
        params={}
        def visit(url):
            params.update(b.parse_qs(b.urlsplit(url).query))
            self.assertEqual(params['prompt'],['select_account'])
            def send():
                for state in ['wrong',params['state'][0]]:
                    results.append(requests.get(b.REDIRECT,params={'state':state,'code':'test'},timeout=3).status_code)
            worker=threading.Thread(target=send); workers.append(worker);worker.start()
        results=[];workers=[]
        with patch.object(b.webbrowser,'open',side_effect=visit),patch.object(b.da,'request',return_value=(200,{'access_token':'mock'})) as req:
            self.assertEqual(b.login('test',threading.Event(),lambda _:None)['access_token'],'mock')
            verifier=req.call_args.kwargs['data']['code_verifier']
            self.assertEqual(params['code_challenge'][0],base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('='))
        workers[0].join(3)
        self.assertEqual(results,[400,200])
