"""Compute seasonal networks and the seeded randomisation benchmark."""
import csv, sys, json, random, math, statistics as stats, hashlib
from collections import Counter, defaultdict, deque
from pathlib import Path

def corr(x,y):
    return stats.correlation(x,y)

def topology(pairs, clubs):
    adj={i:set() for i in clubs}
    und={i:set() for i in clubs}
    for i,j in pairs:
        adj[i].add(j)
        und[i].add(j)
        und[j].add(i)
    # Nodes with identical forward reachable sets are mutually reachable.
    components=defaultdict(list)
    distances={}
    for i in sorted(clubs):
        q=deque([i])
        d={i:0}
        while q:
            j=q.popleft()
            for k in adj[j]:
                if k not in d:
                    q.append(k)
                    d[k]=d[j]+1
        distances[i]=d
        components[frozenset(d)].append(i)
    big=max(components.values(),key=len)
    n=len(big)
    path=sum(distances[i][j] for i in big for j in big)/(n*(n-1))
    cl=stats.mean(sum(len(und[j]&a) for j in a)/(len(a)*(len(a)-1))
                  if len(a)>1 else 0 for a in und.values())
    kin=Counter(j for i,j in pairs)
    r=corr([len(adj[i]) for i,j in pairs],[kin[j] for i,j in pairs])
    return dict(scc=n,hops=path,clustering=cl,out_in_r=r,
        in_degree_histogram=dict(Counter(kin[i] for i in clubs)),
        out_degree_histogram=dict(Counter(len(adj[i]) for i in clubs)))

def mixing(edges,label):
    flow=defaultdict(Counter)
    for i,j in edges:
        flow[label[i]][label[j]]+=1
    m=len(edges)
    groups=sorted(set(label[i] for pair in edges for i in pair))
    e=sum(sum(flow[g].values())*sum(flow[h][g] for h in groups) for g in groups)/m**2
    same=sum(flow[g][g] for g in groups)
    q=same/m-e
    return dict(cross=m-same,share=1-same/m,expected_same=e,Q=q,r=q/(1-e),matrix=flow)

def swaps(edges,labels,year):
    # Labeled moves, symmetric proposals. Keep rejected steps in the chain.
    src=[i for i,j in edges]
    original=[j for i,j in edges]
    m=len(edges)
    chains=[]
    for seed in range(4):
        rng=random.Random(100*int(year[:4])+seed)
        rand=rng.randrange
        dst=original.copy()
        reject=0
        traces=[[],[]]
        for step in range(270):
            for _ in range(m):
                a=rand(m)
                b=rand(m-1)
                if b>=a: b+=1
                if src[a]==dst[b] or src[b]==dst[a]:
                    reject+=1
                    continue
                dst[a],dst[b]=dst[b],dst[a]
            if step>=20:
                for trace,l in zip(traces,labels):
                    trace.append(sum(l[i]!=l[j] for i,j in zip(src,dst))/m)
        assert Counter(dst)==Counter(original) and all(i!=j for i,j in zip(src,dst))
        chains.append((reject/(270*m),traces))
    results={'loop_rejection':stats.mean(r for r,t in chains)}
    for k,key in enumerate(['system','confederation']):
        ts=[t[k] for r,t in chains]
        pool=sum(ts,[])
        results[key]=dict(mean=stats.mean(pool),sd=stats.stdev(pool),
            chain_means=list(map(stats.mean,ts)),lag1=[corr(t[:-1],t[1:]) for t in ts],
            range95=[sorted(pool)[24],sorted(pool)[974]],minimum=min(pool))
    return results

def main(path,quick=False):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    assert len({r['movement_id'] for r in rows})==len(rows)
    seasons=sorted({r['season'] for r in rows})
    common=set.intersection(*[{r[z+'_club_id'] for r in rows if r['season']==y
        for z in ['source','target']} for y in seasons])
    out={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'common':len(common)}
    for y in seasons:
        a=[r for r in rows if r['season']==y]
        labels=[{},{}]
        edges=[]
        for r in a:
            i,j=r['source_club_id'],r['target_club_id']
            assert i and j and i!=j and r['weight']=='1'
            for z,c in [('source',i),('target',j)]:
                for name,l in zip(['system','confederation'],labels):
                    v=r[z+'_'+name]
                    assert v and l.setdefault(c,v)==v
            assert (labels[0][i]==labels[0][j])==bool(int(r['domestic']))
            assert (labels[1][i]!=labels[1][j])==bool(int(r['cross_confederation']))
            edges.append((i,j))
        pairs=list(dict.fromkeys(edges))
        result=out[y]={'topology':topology(pairs,labels[0]),
            'source':dict(Counter(r['record_source'] for r in a)),
            'missing_dates':sum(not r['transfer_date'] for r in a),
            'missing_players':sum(not r['player_id'] for r in a)}
        for name,b in [('all',edges),('common',[(i,j) for i,j in edges if i in common and j in common]),
            ('noFlaggedLoans',[e for e,r in zip(edges,a) if r['is_loan_related']=='0']),
            ('base24NoReturns',[e for e,r in zip(edges,a) if r['record_source']=='Cumetti' and r['move_type']!='loan_return']),
            ('noSaudi',[e for e,r in zip(edges,a) if r['involves_saudi']=='0']),
            ('tier1',[e for e,r in zip(edges,a) if r['source_tier']==r['target_tier']=='1']),
            ('binary',pairs),('base24',[e for e,r in zip(edges,a) if r['record_source']=='Cumetti'])]:
            s,c=[mixing(b,l) for l in labels]
            if name!='all':
                del s['matrix'],c['matrix']
            result[name]=dict(n=len(set(i for pair in b for i in pair)),W=len(b),L=len(set(b)),
                system=s,confederation=c)
        if not quick: result['null']=swaps(edges,labels,y)
    return out

if __name__ == "__main__":
    import argparse
    root = Path(__file__).resolve().parents[1]
    dataset = root / "football_transfers_six_seasons.csv"
    if not dataset.exists():
        dataset = root.parent / dataset.name
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", nargs="?", type=Path, default=dataset)
    parser.add_argument("--quick", action="store_true", help="Skip simulations and save separately")
    args = parser.parse_args()
    result = main(args.dataset, args.quick)
    target = root / "output_data" / ("quick.json" if args.quick else "analysis_results.json")
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(target)
