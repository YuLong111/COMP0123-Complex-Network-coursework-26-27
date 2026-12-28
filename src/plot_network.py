"""Plot the 2020/21 transfer network. Run python src/plot_network.py from the repo."""
from collections import Counter
from pathlib import Path
import csv
import numpy as np
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "football_transfers_six_seasons.csv"
if not DATA.is_file():
    DATA = ROOT.parent / DATA.name
OUTPUT = ROOT / "output_plot" / "network-2020-21.pdf"
GROUPED = OUTPUT.with_name("network-2020-21-grouped.pdf")
# Centre, horizontal and vertical radii, label baseline (PDF points).
REGIONS = {
    "CONCACAF": (44, 203, 34, 32, 244),
    "UEFA": (176, 177, 77, 59, 244),
    "CONMEBOL": (44, 79, 36, 35, 28),
    "AFC": (185, 70, 51, 29, 28),
}
PALETTE = dict(UEFA="#2469A0", AFC="#D97913", CONMEBOL="#008469", CONCACAF="#994884")
INK = "#183347"


def read_network():
    clubs, edges, seen = {}, Counter(), set()
    with DATA.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["season"] != "2020/21":
                continue
            mid = row["movement_id"]
            if mid in seen or int(row["weight"]) != 1:
                raise ValueError(mid)
            seen.add(mid)
            pair = []
            for side in ("source_", "target_"):
                i = int(row[side+"club_id"])
                info = tuple(row[side+k] for k in ("club", "system", "confederation"))
                if clubs.setdefault(i, info) != info:
                    raise ValueError(info)
                pair.append(i)
            edges[tuple(pair)] += 1
    return clubs, edges


def layout(ids, edges):
    # Fruchterman-Reingold forces. Both directions attract for positioning only.
    n = len(ids)
    index = {v:i for i,v in enumerate(ids)}
    a = np.zeros((n,n))
    for (i,j), w in edges.items():
        a[index[i],index[j]] += w
    a = (a+a.T)**0.5
    p = np.random.default_rng(2020).random((2,n))
    k = 1 / np.sqrt(n)
    for t in np.linspace(.06, .00012, 220):
        dx, dy = (v[:,None]-v for v in p)
        d2 = np.maximum(dx*dx+dy*dy, 1e-8)
        force = k*k/d2 - a*np.sqrt(d2)/k
        step = np.array([(force*v).sum(axis=1) for v in (dx,dy)])
        step -= .05*(p-p.mean(axis=1,keepdims=True))
        p += step*t/np.maximum(np.linalg.norm(step,axis=0),1e-8)
    p = (p-p.min(axis=1,keepdims=True))/np.ptp(p,axis=1,keepdims=True)
    return dict(zip(ids, (p.T*[245,213]+[8,33])))


def grouped_layout(clubs, edges, radius):
    positions = {}
    for conf,(x,y,rx,ry,_) in REGIONS.items():
        ids = sorted(i for i in clubs if clubs[i][2] == conf)
        local = {(i,j):w for (i,j),w in edges.items()
                 if clubs[i][2] == clubs[j][2] == conf}
        coords = layout(ids, local)
        p = np.array([coords[i] for i in ids])
        p = (p - p.mean(axis=0)) / p.std(axis=0)
        # Spread the dense core and keep outliers inside the group's ellipse.
        d = np.linalg.norm(p,axis=1)
        rank = d.argsort().argsort()
        p *= (np.sqrt((rank+.5)/len(ids))/np.maximum(d,1e-9))[:,None]
        scale = np.array([rx,ry])
        p *= scale
        r = np.array([radius[i] for i in ids])
        gap = r[:,None]+r[None,:]+.55
        for _ in range(80):
            dx,dy = (v[:,None]-v for v in p.T)
            dist = np.maximum(np.hypot(dx,dy),1e-8)
            push = .35*np.maximum(gap/dist-1,0)
            p += np.column_stack(((push*dx).sum(1),(push*dy).sum(1)))
            p /= np.maximum(1,np.linalg.norm(p/scale,axis=1))[:,None]
        positions.update(zip(ids,p+[x,y]))
    return positions


def render(clubs, edges, output, grouped=False):
    strength = Counter()
    for (i,j),w in edges.items():
        strength[i] += w
        strength[j] += w
    radius = {i:.51*np.sqrt(s) for i,s in strength.items()}
    pos = grouped_layout(clubs,edges,radius) if grouped else layout(sorted(clubs),edges)
    c = Canvas(str(output),pagesize=(452,279),invariant=1)
    c.setTitle("Club transfers in 2020/21")
    def label(x,y,s,size=10,bold=False,center=False):
        c.setFillColor(HexColor(INK))
        c.setFont("Helvetica-Bold" if bold else "Helvetica",size)
        (c.drawCentredString if center else c.drawString)(x,y,s)

    def dot(x,y,r,color):
        c.setFillColor(HexColor(color))
        c.setStrokeColorRGB(1,1,1)
        c.setLineWidth(.35)
        c.circle(x,y,r,stroke=1,fill=1)

    def arrow(start,end,width,head,color):
        u = end-start
        u /= np.linalg.norm(u)
        v = np.array([-u[1],u[0]])
        base = end-u*head
        c.setStrokeColor(color)
        c.setFillColor(color)
        c.setLineWidth(width)
        c.line(*start,*(base+.15*head*u))
        path = c.beginPath()
        path.moveTo(*end)
        for sign in (1,-1):
            path.lineTo(*(base+sign*.49*head*v))
        path.close()
        c.drawPath(path,fill=1,stroke=0)

    label(2,265,"A   Clubs by confederation" if grouped else "A   All sampled clubs",11,True)
    label(275,265,"B   Watford's repeated routes",11,True)
    c.setStrokeColor(HexColor("#CBD7DE"))
    c.line(265,5,265,275)
    def draw_order(item):
        (i,j),w = item
        return (grouped and clubs[i][2] != clubs[j][2],w)

    for (i,j),w in sorted(edges.items(),key=draw_order):
        u = pos[j]-pos[i]
        length = np.linalg.norm(u)
        u /= length
        # Offset reciprocal arrows to opposite sides.
        offset = np.array([-u[1],u[0]])*(.45 if (j,i) in edges else 0)
        margin = min(.32*length,radius[j]+.2)
        color = HexColor("#52697B").clone(alpha=.21)
        if grouped:
            margin = radius[j]+.15
            color = (HexColor("#274961").clone(alpha=.34) if clubs[i][2]!=clubs[j][2]
                     else HexColor("#728695").clone(alpha=.16))
        arrow(pos[i]+offset,pos[j]-margin*u+offset,.22*w,min(1.25+.18*w,length*.35),color)
    for i,(x,y) in pos.items():
        dot(x,y,radius[i],PALETTE[clubs[i][2]])
    if grouped:
        sizes = Counter(info[2] for info in clubs.values())
        for conf,(x,_,_,_,baseline) in REGIONS.items():
            label(x,baseline,f"{conf} ({sizes[conf]})",9,True,True)
        for x,color,title in [(5,"#A7B5BF","Within confederations"),(132,"#274961","Between confederations")]:
            c.setStrokeColor(HexColor(color))
            c.setLineWidth(1.2)
            c.line(x,10,x+13,10)
            label(x+17,7,title,9)
        print("Clubs by confederation:",dict(sizes))
    else:
        for x,conf in zip([6,56,102,183],PALETTE):
            dot(x,10,3.8,PALETTE[conf])
            label(x+7,6.5,conf,9)

    focus = next(i for i in clubs if clubs[i][0]=="Watford FC")
    partners = sorted((j for (i,j),w in edges.items() if i==focus and w>=2),
                      key=lambda j:(-edges[focus,j],clubs[j][0]))
    names = {"Brighton & Hove Albion":"Brighton","Udinese Calcio":"Udinese",
             "Granada CF":"Granada","Villarreal CF":"Villarreal"}
    label(275,247,"Movements in each direction",10)
    origin = np.array([298.,132.])
    for j,y in zip(partners,np.linspace(220,43,len(partners))):
        target = np.array([389.,y])
        name,system,conf = clubs[j]
        for a,b,start,end in [(focus,j,origin,target),(j,focus,target,origin)]:
            w = edges[a,b]
            if not w:
                continue
            u = (end-start)/np.linalg.norm(end-start)
            v = np.array([-u[1],u[0]])
            offset = 5*v if edges[b,a] else 0*v
            arrow(start+offset*(.15 if a==focus else 1)+2*u,end+offset*(.15 if b==focus else 1)-(2*radius[b]+1)*u,w*.82,6,HexColor("#476478"))
            x0,y0 = (.34*origin+.66*target)+offset*.7+(6.5*v if edges[b,a] else 8*v)
            label(x0,y0-3,str(w),10,True,True)
        dot(*target,2*radius[j],PALETTE[conf])
        label(401,y+1,names.get(name,name),10,True)
        label(401,y-11,system,9)
    dot(*origin,2*radius[focus],PALETTE[clubs[focus][2]])
    label(294,107,"Watford",10,True,True)
    label(294,95,"England",9,False,True)
    counts = [edges[a,b] for j in partners for a,b in [(focus,j),(j,focus)] if edges[a,b]]
    print("Clubs, directed links, movements:",len(clubs),len(edges),sum(edges.values()))
    print("Detail:",len(partners)+1,len(counts),sum(counts))
    c.save()
    with pdfium.PdfDocument(str(output)) as doc:
        doc[0].render(scale=3).to_pil().save(output.with_suffix(".png"))


def main():
    clubs, edges = read_network()
    OUTPUT.parent.mkdir(exist_ok=True)
    render(clubs,edges,OUTPUT)
    render(clubs,edges,GROUPED,grouped=True)


if __name__ == "__main__":
    main()


