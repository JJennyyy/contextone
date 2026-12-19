from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from . import core
import os,json
@asynccontextmanager
async def lifespan(app):
    core.init(); yield
app=FastAPI(title='ContextOne S0',version='0.1.0',lifespan=lifespan)

def auth(authorization: Annotated[str|None,Header()]=None):
    p=core.principal(authorization[7:] if authorization and authorization.startswith('Bearer ') else '')
    if not p: raise HTTPException(401,'UNAUTHORIZED')
    return p
P=Annotated[dict,Depends(auth)]
class Task(BaseModel):
    query: str=Field(min_length=2,max_length=1000)
    allow_external: bool=False
@app.get('/')
def index(): return FileResponse(core.ROOT/'app/static/index.html')
@app.get('/health')
def health(): return {'status':'ok','mode':os.getenv('CONTEXTONE_MODE','extractive')}
@app.get('/api/v1/me')
def me(p:P): return dict(p,mode=os.getenv('CONTEXTONE_MODE','extractive'))
@app.get('/api/v1/assets')
def assets(p:P):
    with core.db() as c:
        return [dict(r) for r in c.execute("SELECT id,title,version,classification,updated FROM documents WHERE active=1 AND (acl='all' OR ?='admin') ORDER BY title",(p['role'],))]
@app.post('/api/v1/tasks')
def task(x:Task,p:P):
    if len(x.query.strip())<2: raise HTTPException(422,'EMPTY_QUERY')
    return core.get_run(p,core.run_task(p,x.query.strip(),x.allow_external)) or {'status':'failed','error':'SOURCE_CHANGED'}
@app.get('/api/v1/tasks')
def tasks(p:P):
    with core.db() as c:
        return [dict(r) for r in c.execute('SELECT id,status,mode,created FROM runs WHERE owner=? ORDER BY created DESC LIMIT 50',(p['id'],))]
@app.get('/api/v1/tasks/{run}')
def detail(run:str,p:P):
    result=core.get_run(p,run)
    if result is None: raise HTTPException(404,'NOT_FOUND')
    return result
@app.get('/api/v1/evidence/{eid}')
def evidence(eid:str,p:P):
    with core.db() as c:
        r=c.execute("SELECT k.id,k.text,k.locator,k.version,d.title,d.classification FROM chunks k JOIN documents d ON d.id=k.doc_id WHERE k.id=? AND d.active=1 AND d.version=k.version AND (d.acl='all' OR ?='admin')",(eid,p['role'])).fetchone()
        if not r: raise HTTPException(404,'NOT_FOUND')
        return dict(r)
@app.get('/api/v1/eval/runs')
def evaluations(p:P):
    if p['role']!='admin': raise HTTPException(403,'FORBIDDEN')
    with core.db() as c: return [dict(id=r['id'],created=r['created'],result=json.loads(r['result'])) for r in c.execute('SELECT * FROM evaluations ORDER BY created DESC LIMIT 10')]
