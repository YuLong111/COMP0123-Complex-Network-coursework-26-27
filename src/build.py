"""Run after analysis.py. Requires reportlab."""
from pathlib import Path
import json,csv,shutil
from statistics import mean,median
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "output_data"
TABLES = ROOT / "output_tables"
PLOTS = ROOT / "output_plot"
if not (DATA / "analysis_results.json").is_file():
    raise SystemExit("Run src/analysis.py without --quick first.")
data = json.loads((DATA / "analysis_results.json").read_text(encoding="utf-8"))
for folder in (TABLES, PLOTS):
    folder.mkdir(exist_ok=True)
for template in (ROOT / "templates" / "tables").glob("*_table.tex"):
    shutil.copyfile(template, TABLES / template.name)
years=sorted(k for k in data if '/' in k)
rows=[data[y] for y in years]
levels=['system','confederation']
def periods(v):
    return [mean(v[i:i+2]) for i in (0,2,4)]
def table(name,head,lines):
    with open(DATA / (name+'.csv'),'w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(head);w.writerows(lines)
    (TABLES / (name+'.tex')).write_text(''.join(' & '.join(map(str,row))+r' \\'+'\n' for row in lines))
    for row in lines: print(*row)
profile=[]; shares=[]; qs=[]; checks=[]; diagnostics=[]
for y,r in zip(years,rows):
    a=r['all']; n=a['n']; l=a['L']; t=r['topology']
    profile.append([y,n,l,a['W'],f'{100*l/n/(n-1):.3f}',f"{t['clustering']:.3f}",t['scc'],f"{t['hops']:.3f}"])
    s,c=[100*a[g]['share'] for g in levels]
    shares.append([100-s,s-c,c])
    qs.append([100*a[g]['Q'] for g in levels])
    for g in levels:
        d=r['null'][g]; assert a[g]['share']<d['minimum']
        diagnostics.append([y,g,100*r['null']['loop_rejection'],100*(max(d['chain_means'])-min(d['chain_means'])),*d['lag1']])
    print(y,[median([int(k) for k,v in t[z+'_degree_histogram'].items() for _ in range(v)]) for z in ('in','out')],shares[-1],qs[-1])
table('profile','season clubs links moves density_pct clustering SCC hops'.split(),profile)
for key,name in [('all','All movements'),('common','Common clubs'),('binary','Distinct links'),('noFlaggedLoans','Excluding loans and returns'),('base24','Core leagues'),('base24NoReturns','Core without returns')]:
    line=[name,sum(r[key]['W'] for r in rows)]
    for g in levels:
        b,p,h=periods([100*r[key][g]['Q'] for r in rows])
        line.extend(f'{x:+.2f}' for x in (p-b,h-b,abs(p-b)-abs(h-b)))
    checks.append(line)
table('checks',['sample','N']+[g+'_'+k for g in levels for k in ['PB','RB','recovery']],checks)
for v in zip(*(s+q for s,q in zip(shares,qs))):print(periods(v))
print('diag',[(min(v),max(v)) for v in list(zip(*diagnostics))[2:4]],max(abs(x) for d in diagnostics for x in d[4:]))
flows={}
for g in levels:
    groups=sorted(set.union(*(set(r['all'][g]['matrix']) for r in rows)))
    f=flows[g]={}
    for i in groups:
        for j in groups:
            f[i,j]=periods([100*r['all'][g]['matrix'].get(i,{}).get(j,0)/r['all']['W'] for r in rows])
    for a,b in [(1,0),(2,1),(2,0)]:
        for diag in (True,False):
            print(g,a,b,sorted([(round(v[a]-v[b],3),i,j) for (i,j),v in f.items() if (i==j)==diag],key=lambda x:-abs(x[0]))[:3])
with open(DATA / 'routes.csv','w',newline='') as h:
    w=csv.writer(h);w.writerow(['partition','from','to','B_pct','P_pct','R_pct','PB_pp','RP_pp','RB_pp'])
    for g in levels:
        for (i,j),(b,p,r) in flows[g].items():w.writerow([g,i,j,b,p,r,p-b,r-p,r-b])
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
ink,red,ochre,grey,grid='#29282C','#CE4527','#F3BD47','#625D59','#DEDAD5'
colors=[ink,red,ochre]
labels=[ink,'#B0361D','#845600']
names=['Baseline','Pandemic','Recovery']
def start(name,height):
    global c
    c=Canvas(str(PLOTS / (name+'.pdf')),pagesize=(510,height),invariant=True)
def txt(x,y,s,size=10,col=ink,b=False,align=0):
    c.setFont('Helvetica-Bold' if b else 'Helvetica',size)
    c.setFillColor(HexColor(col))
    [c.drawCentredString,c.drawString,c.drawRightString][align](x,y,str(s))
def box(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,y,w,h,fill=1,stroke=0)
def line(x,y,X,Y,col=grid,w=.7):
    c.setStrokeColor(HexColor(col));c.setLineWidth(w);c.line(x,y,X,Y)
def dot(x,y,col):
    c.setFillColor(HexColor(col));c.circle(x,y,3.4,fill=1,stroke=0)
start('degree',191)
txt(4,178,'Clubs (%)',11,b=True,align=1)
for j,label in enumerate(['In-degree','Out-degree']):
    box(324+92*j,178,10,8,colors[j])
    txt(339+92*j,178,label,10,align=1)
for k,y in enumerate(years):
    x=29+80*k
    txt(x+35,156,y,10,b=True)
    for h in range(0,61,20):
        line(x,31+1.9*h,x+71,31+1.9*h)
        if not k: txt(22,28+1.9*h,h,9,grey,align=-1)
    for z,label in enumerate(['0','1-4','5-9','10-14','15+']):
        xx=x+7+14*z
        c.saveState();c.translate(xx+2,26);c.rotate(55);txt(0,0,label,8.6,align=-1);c.restoreState()
        for j,d in enumerate(['in','out']):
            hist=rows[k]['topology'][d+'_degree_histogram']
            n=sum(v for a,v in hist.items() if [0,1,5,10,15][z]<=int(a)<[1,5,10,15,1000][z])
            box(xx-5.5+j*5.7,31,5.2,190*n/sum(hist.values()),colors[j])
c.save()
start('mixing',284)
for x,col,title in zip([51,165,374],colors,['Domestic','Other system, same confederation','Other confederation']):
    box(x,270,10,9,col);txt(x+15,270,title,10,align=1,b=True)
for k,y in enumerate(years):
    pos=247-16*k-4*(k//2)
    txt(45,pos+3,y,10,align=-1)
    x=51
    for v,col in zip(shares[k],colors):
        box(x,pos,4.57*v,14,col);txt(x+2.285*v,pos+3,f'{v:.1f}',10,ink if col==ochre else '#FFFFFF',True);x+=4.57*v
groups=['AFC','CONCACAF','CONMEBOL','UEFA']
for k,title in enumerate(names):
    x=23+166*k
    txt(x+72,135,title,11,b=True)
    for i,a in enumerate(groups):
        txt(x+18+i*36,118,'AN SU'.replace(' ','')[i],9,b=True)
        txt(x-10,97-i*21,'ANSU'[i],9,b=True)
        for j,b in enumerate(groups):
            v=flows['confederation'][a,b][k]
            col=['#F6F3EE','#FFDE99','#F4A460','#B6432B','#561E29'][sum(v>=t for t in [.5,1,3,15])]
            box(x+j*36,90-i*21,35,20,col)
            txt(x+j*36+17.5,97-i*21,f'{v:.2f}',9,'#FFFFFF' if v>=3 else ink)
for j,(col,name) in enumerate(zip(['#F6F3EE','#FFDE99','#F4A460','#B6432B','#561E29'],['<0.5%','0.5 to <1%','1 to <3%','3 to <15%','15% or more'])):
    box(23+j*97,5,13,10,col);txt(41+97*j,6,name,9,align=1)
c.save()
start('modularity',190)
for j,title in enumerate(['Football systems','Confederations']):
    x=26+256*j
    txt(x+110,175,title+'  (100 Q)',11,b=True)
    lo=[48,34][j]
    Y=lambda v:35+(v-lo)*11
    v=[q[j] for q in qs]
    for h in range(lo,lo+11,2):
        line(x,Y(h),x+218,Y(h));txt(x-6,Y(h)-3,h,9,align=-1)
    c.setDash(3,3);line(x,Y(periods(v)[0]),x+218,Y(periods(v)[0]),grey,1);c.setDash()
    for k,m in enumerate(periods(v)):
        u=x+36+73*k
        line(u-31,Y(m),u+31,Y(m),colors[k],2)
        txt(u,5,names[k],10,labels[k],True)
        txt(u,157,f'{m:.2f}',11,labels[k],True)
        for i in range(2):
            dot(u-16+i*32,Y(v[2*k+i]),colors[k]);txt(u-16+i*32,20,years[2*k+i][2:],9)
c.save()
start('randomisation',163)
for j,g in enumerate(levels):
    x=52+233*j
    txt(x+107,149,['Between systems','Between confederations'][j]+' (%)',11,b=True)
    for t in range(0,101,25):
        line(x+t*2.12,21,x+t*2.12,140);txt(x+t*2.12,7,t,9)
    for k,r in enumerate(rows):
        y=130-20*k
        if not j:txt(41,y-3,years[k],10,align=-1)
        a,b=[100*t for t in r['null'][g]['range95']]
        o=r['all'][g]['share']*100
        dot(x+o*2.12,y,red);txt(x+o*2.12+6,y-3,f'{o:.1f}',9,labels[1],True,1)
        line(x+a*2.12,y,x+b*2.12,y,ink,8)
        side=-1 if not j else 1
        txt(x+(a if not j else b)*2.12+side*6,y-3,f'{a:.1f} - {b:.1f}',9,ink,True,side)
c.save()
with open(DATA / 'periods.csv','w',newline='') as h:
    w=csv.writer(h)
    w.writerow(['sample','partition','period','within_pct','expected_pct','Q_x100'])
    for key in ['all','common','binary','noFlaggedLoans','base24','base24NoReturns']:
        for g in levels:
            a=[r[key][g] for r in rows]
            for label,o,e,q in zip(names,periods([100*(1-x['share']) for x in a]),periods([100*x['expected_same'] for x in a]),periods([100*x['Q'] for x in a])):
                assert abs(o-e-q)<1e-9
                w.writerow([key,g,label,o,e,q])
