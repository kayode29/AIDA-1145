# Worked cumulative batch: version selection, temporal joins and a release gate.
import argparse,csv,hashlib,json,sqlite3
from datetime import datetime,date,timezone
from pathlib import Path

def timestamp(s):
    x=datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ')
    if x.strftime('%Y-%m-%dT%H:%M:%SZ')!=s: raise ValueError('invalid UTC timestamp')
    return x.replace(tzinfo=timezone.utc)
def read(path,fields):
    with path.open(encoding='utf8',newline='') as f:
        r=csv.DictReader(f);missing=set(fields)-set(r.fieldnames or [])
        if missing:raise ValueError('missing columns: '+', '.join(sorted(missing)))
        return list(r)
def hashfile(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(manifest,source,reference,out):
    manifest,source,reference,out=map(Path,(manifest,source,reference,out));out.mkdir(parents=True,exist_ok=False)
    result={'status':'HOLD','inputs':{'manifest':str(manifest),'source':str(source),'reference':str(reference)},'failures':[]}
    ledger=[]
    try:
        result['sha256']={k:hashfile(v) for k,v in [('manifest',manifest),('source',source),('reference',reference)]}
        m=json.loads(manifest.read_text(encoding='utf8'));cutoff=timestamp(m['cutoff_utc']);asof=timestamp(m['snapshot_as_of_utc']);expected=m['expected_ids']
        if not isinstance(expected,list) or not expected or any(not isinstance(x,str) or not x.strip() for x in expected) or len(set(expected))!=len(expected):raise ValueError('invalid expected IDs')
        source_rows=read(source,['event_id','revision','site_id','units','unit_cents','event_time_utc','arrived_at_utc'])
        refs=read(reference,['site_id','region','valid_from','valid_to'])
        if not source_rows or not refs:raise ValueError('source or reference is empty')
        for ref in refs:
            if not ref['site_id'].strip() or not ref['region'].strip() or date.fromisoformat(ref['valid_from'])>=date.fromisoformat(ref['valid_to']):raise ValueError('invalid reference row')
        groups={};errors=0;replays=0
        for n,row in enumerate(source_rows,2):
            entry={'source_line':n,'event_id':row.get('event_id',''),'revision':row.get('revision',''),'classification':'','reason':''};ledger.append(entry)
            try:
                key=row['event_id'].strip();site=row['site_id'].strip();rev=int(row['revision']);units=int(row['units']);cents=int(row['unit_cents']);t=timestamp(row['event_time_utc']);arrival=timestamp(row['arrived_at_utc'])
                if not key or not site or rev<=0 or units<0 or cents<0:raise ValueError('invalid identifier or numeric value')
                if t>cutoff or arrival>asof:raise ValueError('event or arrival outside window')
                item=(key,rev,site,units,cents,row['event_time_utc'],row['arrived_at_utc'])
                group=groups.setdefault(key,{});same=group.setdefault(rev,{})
                if item in same:replays+=1;entry.update(classification='replay',reason='identical event version')
                else:same[item]=entry
            except (ValueError,KeyError,TypeError) as exc:errors+=1;entry.update(classification='error',reason=str(exc))
        selected=[];superseded=0
        for key,versions in groups.items():
            if any(len(v)>1 for v in versions.values()):
                for candidates in versions.values():
                    for entry in candidates.values():entry.update(classification='error',reason='conflict for event ID');errors+=1
            else:
                latest=max(versions)
                for rev,candidates in versions.items():
                    item,entry=next(iter(candidates.items()))
                    if rev==latest:entry['classification']='selected';selected.append(item)
                    else:entry['classification']='superseded';superseded+=1
        ids={x[0] for x in selected};missing=sorted(set(expected)-ids);extra=sorted(ids-set(expected))
        result.update(batch_id=m['batch_id'],input_rows=len(source_rows),selected_events=len(selected),superseded_rows=superseded,replay_rows=replays,error_rows=errors,missing_ids=missing,unexpected_ids=extra)
        if len(source_rows)!=len(selected)+superseded+replays+errors:result['failures'].append('row reconciliation failed')
        if missing or extra:result['failures'].append('event ID set mismatch')
        if errors:result['failures'].append('invalid or conflicting rows')
        con=sqlite3.connect(':memory:');con.execute('CREATE TABLE sites(site_id TEXT,region TEXT,valid_from TEXT,valid_to TEXT)');con.executemany('INSERT INTO sites VALUES (?,?,?,?)',[(r['site_id'],r['region'],r['valid_from'],r['valid_to']) for r in refs])
        diagnostics=[];facts=[]
        for event in selected:
            key,rev,site,units,cents,event_time,arrival=event
            matches=con.execute('SELECT region FROM sites WHERE site_id=? AND valid_from<=? AND ?<valid_to ORDER BY region',(site,event_time[:10],event_time[:10])).fetchall()
            diagnostics.append((key,len(matches)))
            if len(matches)==1:facts.append((key,rev,site,matches[0][0],units,cents,units*cents))
        con.close()
        with (out/'join_diagnostics.csv').open('w',encoding='utf8',newline='') as f:w=csv.writer(f);w.writerow(['event_id','matches']);w.writerows(sorted(diagnostics))
        result['ambiguous_matches']=sum(n>1 for _,n in diagnostics);result['missing_matches']=sum(n==0 for _,n in diagnostics)
        if any(n!=1 for _,n in diagnostics):result['failures'].append('reference match must be exactly one per selected event')
        selected_cents=sum(x[3]*x[4] for x in selected);result['selected_cents']=selected_cents
        if not result['failures']:
            if len(facts)!=len(selected) or sum(x[6] for x in facts)!=selected_cents:result['failures'].append('fact reconciliation failed')
            else:
                totals={}
                for fact in facts:totals[fact[3]]=totals.get(fact[3],0)+fact[6]
                for name,header,rows in [('facts.csv',['event_id','revision','site_id','region','units','unit_cents','amount_cents'],sorted(facts)),('region_report.csv',['region','amount_cents'],sorted(totals.items()))]:
                    with (out/name).open('w',encoding='utf8',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(rows)
                result['report_cents']=sum(totals.values());result['status']='PASS'
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,json.JSONDecodeError) as exc:result['failures'].append(str(exc))
    with (out/'row_ledger.csv').open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=['source_line','event_id','revision','classification','reason']);w.writeheader();w.writerows(ledger)
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');return result
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('manifest');parser.add_argument('source');parser.add_argument('reference');parser.add_argument('output');a=parser.parse_args();print(json.dumps(run(a.manifest,a.source,a.reference,a.output),indent=2))
