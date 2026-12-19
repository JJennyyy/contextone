import json, os, pathlib
import pytest
from fastapi.testclient import TestClient
from app import core
from app.main import app
@pytest.fixture
def setup(tmp_path,monkeypatch):
    monkeypatch.setenv('CONTEXTONE_HOME',str(tmp_path));monkeypatch.setenv('CONTEXTONE_MODE','extractive');core.init();core.seed()
    a=core.create_user('a','analyst');b=core.create_user('b','admin')
    with TestClient(app) as c: yield c,{'Authorization':'Bearer '+a},{'Authorization':'Bearer '+b}
def test_auth_and_assets(setup):
    c,a,b=setup;assert c.get('/api/v1/assets').status_code==401
    assert len(c.get('/api/v1/assets',headers=a).json())==2
    assert len(c.get('/api/v1/assets',headers=b).json())==3
def test_task_citations_trace_and_ownership(setup):
    c,a,b=setup;r=c.post('/api/v1/tasks',headers=a,json={'query':'客户复购率如何计算'}).json();assert r['status']=='succeeded';assert r['mode']=='extractive';assert '未调用大模型' in r['result']['answer'];assert r['events'][-1]['type']=='run.succeeded'
    for e in r['result']['evidence']: assert c.get('/api/v1/evidence/'+e['id'],headers=a).status_code==200
    assert c.get('/api/v1/tasks/'+r['id'],headers=b).status_code==404
    assert c.get('/api/v1/tasks/'+r['id'],headers=a).json()==r
def test_acl_and_no_evidence(setup):
    c,a,b=setup
    r=c.post('/api/v1/tasks',headers=b,json={'query':'SECRET-DEMO-7391'}).json();assert r['status']=='succeeded';e=r['result']['evidence'][0];assert e['classification']=='restricted'
    assert c.get('/api/v1/evidence/'+e['id'],headers=a).status_code==404
    r=c.post('/api/v1/tasks',headers=a,json={'query':'SECRET-DEMO-7391'}).json();assert r['status']=='partial';assert r['result'] is None
    assert c.post('/api/v1/tasks',headers=a,json={'query':'火星轨道推进器'}).json()['error']=='NO_EVIDENCE'
def test_delete_and_version(setup,tmp_path):
    c,a,b=setup;d=core.ROOT/'data/demo/metric.md';x=core.ingest(d,'demo/metric.md','synthetic','all');assert x[1:]==(1,False)
    r=c.post('/api/v1/tasks',headers=a,json={'query':'客户复购率'}).json();eid=r['result']['evidence'][0]['id'];assert c.get('/api/v1/evidence/'+eid,headers=a).status_code==200
    core.delete_source('demo/metric.md');assert c.get('/api/v1/tasks/'+r['id'],headers=a).status_code==404;assert c.get('/api/v1/evidence/'+eid,headers=a).status_code==404
    assert core.ingest(d,'demo/metric.md','synthetic','all')[1:]==(2,True)
def test_egress_consent_and_restricted(setup,monkeypatch):
    c,a,b=setup;monkeypatch.setenv('CONTEXTONE_MODE','api');monkeypatch.setenv('CONTEXTONE_ALLOW_EXTERNAL','1');monkeypatch.setenv('CONTEXTONE_BASE_URL','https://example.invalid/v1');
    assert c.post('/api/v1/tasks',headers=a,json={'query':'客户复购率'}).json()['error']=='EGRESS_CONSENT_REQUIRED'
    assert c.post('/api/v1/tasks',headers=b,json={'query':'SECRET-DEMO-7391','allow_external':True}).json()['error']=='EGRESS_DENIED'
def test_model_contract_mock(setup,monkeypatch):
    c,a,b=setup;monkeypatch.setenv('CONTEXTONE_MODE','local');monkeypatch.setenv('CONTEXTONE_MODEL','test-double');monkeypatch.setenv('CONTEXTONE_BASE_URL','http://127.0.0.1:11434/v1')
    class Client:
        def __init__(self,**kw): pass
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def post(self,url,json=None,headers=None):
            src=__import__('json').loads(json['messages'][1]['content'])['sources'][0]
            claim={'text':'测试替身回答','evidence_id':src['id'],'quote':src['text'][:20]}
            return core.httpx.Response(200,request=core.httpx.Request('POST',url),json={'choices':[{'message':{'content':__import__('json').dumps({'claims':[claim]})}}]})
    monkeypatch.setattr(core.httpx,'Client',Client)
    r=c.post('/api/v1/tasks',headers=a,json={'query':'客户复购率'}).json();assert r['status']=='succeeded';assert r['result']['claims'][0]['text']=='测试替身回答'
def test_invalid_model_citation(setup,monkeypatch):
    c,a,b=setup;monkeypatch.setenv('CONTEXTONE_MODE','local');monkeypatch.setenv('CONTEXTONE_MODEL','test-double');monkeypatch.setenv('CONTEXTONE_BASE_URL','http://127.0.0.1:11434/v1')
    class Client:
        def __init__(self,**kw): pass
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def post(self,url,**kw): return core.httpx.Response(200,request=core.httpx.Request('POST',url),json={'choices':[{'message':{'content':json.dumps({'claims':[{'text':'fake','evidence_id':'fake','quote':'fake'}]})}}]})
    monkeypatch.setattr(core.httpx,'Client',Client);r=c.post('/api/v1/tasks',headers=a,json={'query':'客户复购率'}).json();assert r['status']=='failed';assert r['error']=='INVALID_CITATION';assert r['result'] is None
