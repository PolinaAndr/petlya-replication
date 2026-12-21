"""Пересобираем PRE в pickle для post-processing"""
import gzip,json,re,pickle,csv,collections,datetime as dt
from pathlib import Path
import numpy as np
import sys
sys.path[:0]=['/root/study16','/root/events/code','/root/events']
import federal_incremental16 as P
csv.field_size_limit(10**9)
S=Path('/root/study16');E=P.EVENTS
SUFF=re.compile(r'_(local|mac|recovered|manual).*$')
def base_reg(k):return SUFF.sub('',k.rsplit('_',1)[0])
def hr(s):
    try:return (dt.datetime.fromisoformat(s)-dt.datetime(2022,1,1,tzinfo=dt.timezone.utc)).total_seconds()/3600
    except:return None

fed_buf={}
for pth in ('/root/study16/fed_scan70/buffer.pkl','/root/study16/fed_scan18/buffer.pkl'):
    try:
        b=pickle.load(open(pth,'rb'))
        for k,v in b.items():fed_buf.setdefault(k,[]).extend(v)
    except:pass
fed_by_region={}
for (reg,yr),items in fed_buf.items():
    for d,ch in items:
        t=hr(d)
        if t is None:continue
        fed_by_region.setdefault(reg,[]).append((t,ch))
for reg in fed_by_region:fed_by_region[reg].sort()

stories={}
for qp in sorted((S/'queries').glob('*.json.gz')):
    k=qp.name[:-8];reg=base_reg(k);yr=k.rsplit('_',1)[1]
    adir0=S/'published/authority_incremental'/k
    if not adir0.is_dir() or not any(adir0.glob('*.json.gz')):continue
    try:
        with gzip.open(qp,'rt') as h:evs=json.load(h)['events']
    except:continue
    ev_posts={}
    csvp=E/'results/events'/f'{k}.csv.gz'
    if not csvp.is_file():continue
    try:
        with gzip.open(csvp,'rt') as h:
            for row in csv.DictReader(h):
                t=hr(row['date'])
                if t is None:continue
                ev_posts.setdefault(row['event_id'],[]).append(t)
    except:continue
    auth_events=collections.defaultdict(list)
    for fp in adir0.glob('*.json.gz'):
        try:
            with gzip.open(fp,'rt') as h:d=json.load(h)
            for l in d.get('links',[]):
                t=hr(l.get('date',''))
                if t is not None:auth_events[str(l.get('event_id',''))].append(t)
        except:pass
    story_evs=collections.defaultdict(list)
    for e in evs:
        s=e.get('story')
        if s in (None,'','0',0):continue
        story_evs[s].append(str(e['id']))
    for s,eids in story_evs.items():
        pubs=sorted(sum((ev_posts.get(e,[]) for e in eids),[]))
        auths=sorted(sum((auth_events.get(e,[]) for e in eids),[]))
        if not pubs:continue
        stories[(reg,yr,s)]=dict(pubs=pubs,auths=auths)

PRE=[]
for (reg,yr,sid),d in stories.items():
    pubs=d['pubs'];auths=d['auths']
    t_start=pubs[0];t_end=pubs[-1]+48
    fed=fed_by_region.get(reg,[])
    fed_ts=[t for t,_ in fed if t_start-3<=t<=t_end]
    PRE.append(dict(reg=reg,yr=yr,sid=sid,
                    pub=np.array(pubs)-t_start,
                    auth=np.array(auths)-t_start,
                    fe=np.array(fed_ts)-t_start,
                    T=t_end-t_start))
pickle.dump(PRE,open('/root/study16/results_v3/pre_stories.pkl','wb'))
print(f'PRE saved: {len(PRE)} stories')
