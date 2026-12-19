import argparse,json,os
from . import core

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('init'); sub.add_parser('seed'); sub.add_parser('eval')
    u=sub.add_parser('user');u.add_argument('name');u.add_argument('role',choices=['analyst','admin'])
    i=sub.add_parser('ingest');i.add_argument('path');i.add_argument('--key',required=True);i.add_argument('--classification',choices=['public','synthetic','restricted'],required=True);i.add_argument('--acl',choices=['all','admin'],default='admin')
    d=sub.add_parser('delete');d.add_argument('key')
    a=p.parse_args();core.init()
    if a.cmd=='init': print('Initialized',core.home())
    elif a.cmd=='seed': core.seed();print('Seeded three demo sources')
    elif a.cmd=='user': print(core.create_user(a.name,a.role))
    elif a.cmd=='ingest': print(core.ingest(a.path,a.key,a.classification,a.acl))
    elif a.cmd=='delete': core.delete_source(a.key);print('Deleted if present')
    elif a.cmd=='eval':
        # Offline retrieval smoke benchmark; no LLM correctness assertion.
        rows=[]
        for q,role,target,forbidden in [('客户复购率如何计算','analyst','metric.md',None),('Online Retail II 字段','analyst','asset.md',None),('SECRET-DEMO-7391','analyst',None,'restricted.md'),('SECRET-DEMO-7391','admin','restricted.md',None),('销售净额定义','analyst','metric.md',None),('火星轨道推进器','analyst',None,None)]:
            ev=core.retrieve({'role':role},q); titles=[e['title'] for e in ev]
            ok=(target in titles if target else (not ev if forbidden is None else forbidden not in titles))
            rows.append({'query':q,'role':role,'expected':target or ('no forbidden source' if forbidden else 'no evidence'),'returned':titles,'pass':ok})
        result={'kind':'lexical_retrieval_smoke','passed':sum(r['pass'] for r in rows),'total':len(rows),'cases':rows,'note':'Smoke fixture only; not answer accuracy or production benchmark.'}
        with core.db() as c: c.execute('INSERT INTO evaluations VALUES(?,?,?)',(core.uid(),core.now(),json.dumps(result,ensure_ascii=False)))
        print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
