"""Generates the illustrated demo meal pictures in static/meals/*.svg.
To use real photos instead, drop <meal-key>.jpg (e.g. rice-dal.jpg) into static/meals/ - it overrides the SVG."""
import random, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "meals")
def c(x, y, r, f, extra=""): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" {extra}/>'
def e(x, y, rx, ry, f, rot=0): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{f}" transform="rotate({rot} {x} {y})"/>'
def r(x, y, w, h, f, rx=6, rot=0): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" transform="rotate({rot} {x+w/2} {y+h/2})"/>'
def scatter(seed, n, cx, cy, rad, fn):
    rnd = random.Random(seed); out = []
    for _ in range(n):
        a = rnd.random() * 6.283; d = rad * rnd.random() ** .5
        out.append(fn(cx + d * __import__("math").cos(a), cy + d * __import__("math").sin(a), rnd))
    return "".join(out)
def grains(s, cx, cy, rad, col="#fffdf5"): return scatter(s, 70, cx, cy, rad, lambda x, y, q: e(round(x), round(y), 5, 2.4, col, q.randint(0, 180)))
def spots(s, cx, cy, rad, col, n=18): return scatter(s, n, cx, cy, rad, lambda x, y, q: c(round(x), round(y), q.randint(2, 4), col))
def bowl(x, y, rad, fill): return c(x, y, rad + 6, "#bdb5b3") + c(x, y, rad + 2, "#f6f3f2") + c(x, y, rad - 4, fill)
ART = {
 "rice-dal": c(160,150,58,"#fffaf0")+grains(1,160,150,50)+bowl(268,150,40,"#e0a526")+c(268,150,24,"#f2c14e")+spots(2,268,150,34,"#4c8c4a",10),
 "roti-paneer": c(150,165,64,"#d9a35b")+spots(3,150,165,54,"#a9692f",16)+c(150,165,64,"none",'stroke="#c58a43" stroke-width="3"')+bowl(268,135,46,"#e4572e")+"".join(r(x,y,22,22,"#fff1cf",5,a) for x,y,a in [(250,125,10),(274,140,-12),(258,150,20),(282,120,5)])+spots(4,268,135,38,"#4c8c4a",6),
 "salad": scatter(5,26,200,150,82,lambda x,y,q:e(round(x),round(y),22,13,q.choice(["#4c8c4a","#6aa84f","#8cc66b"]),q.randint(0,180)))+scatter(6,7,200,150,66,lambda x,y,q:c(round(x),round(y),12,"#e4572e"))+scatter(7,9,200,150,70,lambda x,y,q:c(round(x),round(y),9,"#cfe8b0",'stroke="#8cc66b" stroke-width="2"'))+scatter(8,6,200,150,64,lambda x,y,q:c(round(x),round(y),7,"#f08a24")),
 "chips": r(105,55,190,200,"#ff4f63",14,-4)+r(105,120,190,52,"#1b2838",0,-4)+'<text x="200" y="154" font-family="Manrope,sans-serif" font-weight="800" font-size="26" fill="#e6e1df" text-anchor="middle" transform="rotate(-4 200 150)">CRUNCH</text>'+scatter(9,9,200,225,70,lambda x,y,q:e(round(x),round(y),20,14,"#f2c14e",q.randint(0,180))),
 "idli-sambar": "".join(e(x,y,40,24,"#fffdf5")+e(x,y-6,34,14,"#fff")for x,y in [(140,120),(215,110),(165,170)])+bowl(280,170,40,"#c8651b")+spots(10,280,170,32,"#4c8c4a",8)+spots(11,280,170,30,"#e4572e",6),
 "masala-dosa": e(190,150,120,46,"#d99a3e",-14)+e(190,150,112,38,"#eab656",-14)+scatter(12,14,190,150,70,lambda x,y,q:c(round(x),round(y),q.randint(2,4),"#b9742a"))+e(180,150,46,22,"#f2d06b",-14)+bowl(88,230,26,"#fffdf5")+bowl(312,232,26,"#6aa84f"),
 "poha": c(200,150,70,"#f2cf4a")+grains(13,200,150,62,"#f7e07a")+spots(14,200,150,60,"#8a5a2b",20)+spots(15,200,150,58,"#4c8c4a",16)+e(285,98,22,14,"#f2e45f",30)+e(285,98,15,8,"#fff3a0",30),
 "chicken-curry": bowl(145,150,70,"#b8431f")+scatter(16,5,145,150,44,lambda x,y,q:r(round(x)-14,round(y)-11,28,22,"#e8b774",9,q.randint(0,90)))+spots(17,145,150,52,"#4c8c4a",8)+c(290,150,48,"#fffaf0")+grains(18,290,150,42),
 "fruit-bowl": bowl(200,160,92,"#f6e7d6")+scatter(19,7,200,150,60,lambda x,y,q:c(round(x),round(y),17,"#e4244c"))+scatter(20,8,200,150,64,lambda x,y,q:c(round(x),round(y),9,"#1f3a6b"))+scatter(21,4,200,150,50,lambda x,y,q:c(round(x),round(y),19,"#f08a24"))+e(200,120,60,12,"#f2cf4a",-18),
 "oatmeal": bowl(200,155,92,"#e9d9bd")+spots(22,200,155,74,"#cdb68d",40)+scatter(23,9,200,150,56,lambda x,y,q:c(round(x),round(y),11,"#c2185b"))+scatter(24,10,200,150,60,lambda x,y,q:c(round(x),round(y),8,"#1f3a6b"))+e(200,150,22,8,"#fff",0),
}
BASE = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300"><rect width="400" height="300" fill="#d3ccca"/><circle cx="60" cy="40" r="90" fill="#e6e1df" opacity=".6"/><ellipse cx="200" cy="272" rx="130" ry="10" fill="#1b2838" opacity=".12"/><circle cx="200" cy="150" r="124" fill="#f3f0ef" stroke="#bdb5b3" stroke-width="3"/><circle cx="200" cy="150" r="102" fill="#ece8e6"/>{}</svg>'
for k, v in ART.items():
    body = v if k == "chips" else v
    open(os.path.join(OUT, k + ".svg"), "w").write(BASE.format(body))
print("wrote", len(ART), "pictures")
