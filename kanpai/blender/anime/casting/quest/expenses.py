"""Read this production's own Modal line items. Never copy account or worker IDs into the repo."""
import argparse, json, sys
from pathlib import Path
from decimal import Decimal
from datetime import datetime, UTC, timedelta
from collections import defaultdict
from gpu import modal, read_spend


def collect(w,online):
    receipts=w/'receipts'
    estimates=read_spend(receipts)
    ids={}
    start=datetime.now(UTC)
    tasks={}
    for f in sorted(receipts.glob('render-*.jsonl')):
        rows=[json.loads(line) for line in f.read_text().splitlines() if line]
        first=rows[0]
        start=min(start,datetime.fromisoformat(first['start']))
        for row in rows:
            for field in ('app_id','sandbox_id'):
                if field in row:ids[row[field]]=f.stem
        tasks[f.stem]={'shot':first['shot'],'gpu':first['gpu'],'cores':first['cores'],'ram':first['ram'],
              'submitted':first['segments'],'seconds':rows[-1]['wall'],'closed':any(r.get('closed') for r in rows),
              'rendered':sum('frame' in r for r in rows),'saved':[r['saved'] for r in rows if 'saved' in r],
              'provision_usd':str(estimates[f.stem])}
    now=datetime.now(UTC)
    output=receipts/'costs.json'
    usage=defaultdict(lambda:Decimal(0))
    if online and ids:
        wk=modal.Workspace.from_context()
        begin=start.replace(minute=0,second=0,microsecond=0)
        rows=wk.billing.report(start=begin,end=now,resolution='h')
        for r in rows:
            if r.object_id in ids:usage[ids[r.object_id]]+=Decimal(str(r.cost))
        by_job={k:str(v) for k,v in usage.items()}
        pending=output.with_suffix('.pending')
        pending.write_text(json.dumps({'at':now.isoformat(),'jobs':by_job},indent=2)+'\n')
        pending.replace(output)
        estimates=read_spend(receipts)
        for key in tasks:tasks[key]['provision_usd']=str(estimates[key])
    elif output.exists():
        usage.update({k:Decimal(v) for k,v in json.loads(output.read_bytes())['jobs'].items()})
    for k,r in tasks.items():r['posted_usd']=str(usage[k]) if k in usage else None
    return dict(ceiling_usd='30.00',estimated_or_reserved_usd=str(sum(estimates.values())),
                posted_usd=str(sum(usage.values())),billing_checked=json.loads(output.read_bytes())['at'] if output.exists() else None,
                batches=list(tasks.values()))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('work',type=Path)
    parser.add_argument('--online',action='store_true')
    parser.add_argument('--out',type=Path)
    opts=parser.parse_args()
    data=collect(opts.work,opts.online)
    if opts.out:opts.out.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k!='batches'},indent=2))
    for x in data['batches'][-4:]:print(json.dumps(x))
