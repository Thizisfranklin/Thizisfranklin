#!/usr/bin/env python3
"""Render Franklin's Learning Pond from actual public DataScience_Lab commit days.

Requires Pillow. The animation is independent of the Git Koi project.
The 14-day strip measures repository activity, not completed study sessions.
"""
import argparse
import io
import json
import math
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

W, H = 240, 84
SCALE = 2
COLORS = {
    "navy": "#172a35", "sky": "#203945", "far": "#233f49",
    "water": "#205a62", "deep": "#174953", "deepest": "#133b47",
    "light": "#75c2b1", "foam": "#c9eee2", "gold": "#e5ab62",
    "orange": "#df774d", "cream": "#f9dfb7", "green": "#537b68",
    "darkgreen": "#375d58", "text": "#f2e6cc", "muted": "#a6c2bb",
}
C = COLORS

def activity(repo, end):
    beginning = end - timedelta(days=13)
    counts = {str(beginning + timedelta(days=i)): 0 for i in range(14)}
    token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "learning-pond"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    page = 1
    while True:
        query = urlencode({"since": str(beginning) + "T00:00:00Z",
                           "until": str(end + timedelta(days=1)) + "T00:00:00Z",
                           "per_page": 100, "page": page})
        req = Request(f"https://api.github.com/repos/{repo}/commits?{query}", headers=headers)
        with urlopen(req, timeout=30) as response:
            commits = json.load(response)
        for commit in commits:
            day = commit["commit"]["author"]["date"][:10]
            if day in counts:
                counts[day] += 1
        if len(commits) < 100:
            break
        page += 1
    return counts

def polygon(d, points, fill):
    d.polygon([(round(x), round(y)) for x, y in points], fill=fill)

def fish(d, x, y, angle, phase, color, accent, length=12):
    # Original sprite geometry, turned to face the direction of travel.
    co, si = math.cos(angle), math.sin(angle)
    k = length / 12
    def transform(points):
        return [(x + k*(px*co - py*si), y + k*(px*si + py*co)) for px, py in points]
    def p(points, fill):
        polygon(d, transform(points), fill)
    tail = math.sin(phase) * 2
    p([(-5,-1),(-11,-4+tail),(-10,0),(-11,4+tail),(-5,2)], accent)
    p([(-7,0),(-4,-4),(1,-5),(5,-3),(7,0),(4,3),(-1,4),(-5,3)], color)
    p([(-3,-4),(0,-6),(2,-4),(0,-2)], accent)
    p([(-3,2),(-2,5),(1,3),(1,1)], accent)
    p([(-4,-3),(-1,-4),(0,-1),(-2,1),(-4,0)], accent)
    p([(2,-4),(5,-2),(3,0),(1,-1)], accent)
    p([(5,-1),(6,-1),(6,0),(5,0)], C["navy"])

def draw_frame(i, count, counts):
    t = 2*math.pi*i/count
    img = Image.new("RGB", (W,H), C["sky"])
    d = ImageDraw.Draw(img)
    # A still, dusk-blue sky and distant, blocky shoreline.
    d.rectangle((0,0,W,15),fill=C["navy"])
    d.ellipse((190,5,201,16),fill="#eace91")
    d.ellipse((194,4,203,13),fill=C["navy"])
    for x,y in [(26,5),(51,12),(84,7),(113,14),(148,5),(221,9)]:
        d.point((x,y),fill="#9bbab4")
    polygon(d,[(0,29),(0,20),(18,20),(18,18),(35,18),(35,23),(52,23),
               (52,21),(70,21),(70,25),(95,25),(95,22),(122,22),(122,25),
               (145,25),(145,20),(169,20),(169,23),(194,23),(194,19),
               (216,19),(216,23),(240,23),(240,29)],C["far"])
    d.rectangle((0,29,W,64),fill=C["water"])
    d.rectangle((0,51,W,64),fill=C["deep"])
    d.rectangle((0,62,W,65),fill=C["deepest"])
    # Water sheen shifts softly, in pixel-length strokes.
    for j in range(19):
        x=(j*37+9+round(3*math.sin(t+j)))%234
        y=31+(j*11)%29
        col = "#3b797d" if y<52 else "#2e626a"
        d.line((x,y,min(x+4+(j%5)*2,239),y),fill=col)
    for j in range(12):
        x=j*21+3
        d.line((x,29+round(math.sin(t+j*.7)),min(239,x+11),29+round(math.sin(t+j*.7))),fill="#629e97")

    # Reeds and lily pads frame the scene, leaving the fish clear.
    for x,height in [(4,12),(9,8),(15,15),(21,8),(220,10),(226,15),(233,9),(238,14)]:
        d.line((x,63,x+2,63-height),fill=C["darkgreen"],width=2)
        d.line((x+2,63-height,x+5,60-height),fill=C["green"],width=1)
    for x,y in [(25,33),(42,40),(213,34),(198,48)]:
        d.ellipse((x-7,y-2,x+7,y+2),fill=C["darkgreen"])
        d.line((x-3,y-1,x+4,y-1),fill=C["green"])
    d.rectangle((23,29,26,32),fill="#d7b2a8")
    d.point((24,28),fill="#f0d3c2")

    # Small second koi circles under the water.
    sx=122+74*math.cos(t+.6)
    sy=49+8*math.sin(t+.6)
    sa=math.atan2(8*math.cos(t+.6),-74*math.sin(t+.6))
    fish(d,sx,sy,sa,t*6,"#a5d7c7","#48968c",length=7)

    # The ivory-and-orange koi makes one full lap; a smooth breach and splash
    # occur during the forward leg. Derivative controls its facing direction.
    def route(p):
        xx=120+83*math.sin(p-math.pi/2)
        yy=48+7*math.sin(p)
        # The jump occupies the middle of the forward leg, smoothly enclosed.
        mid=math.pi/2
        width=.73
        u=(p-mid)/width
        if abs(u)<1:
            yy-=42*(1-u*u)**2
        return xx, yy
    x,y=route(t)
    x1,y1=route(t+.012)
    x0,y0=route(t-.012)
    angle=math.atan2(y1-y0,x1-x0)
    # Surface ripples are triggered near takeoff and landing.
    for when, pos in [(1.17,88),(1.98,153)]:
        age=(t-when)%(2*math.pi)
        if age<.85:
            reach=3+int(age*23)
            for rr in (reach,reach+4):
                d.arc((pos-rr,27-rr//5,pos+rr,31+rr//5),0,360,fill="#8fcfc1")
            if age<.48:
                for k in range(5):
                    xx=pos+int((k-2)*age*16)
                    yy=28-int((2+k%2*2)*math.sin(math.pi*age/.48))
                    d.point((xx,yy),fill=C["foam"])
    fish(d,x,y,angle,t*9,C["cream"],C["orange"],length=12)
    d.line((0,65,239,65),fill="#39666d")

    # Status strip: each tile is a real UTC commit day in the lab.
    d.rectangle((0,66,W,H),fill=C["navy"])
    for index, day in enumerate(counts):
        value=counts[day]
        xx=145+index*6
        col="#2d4950" if not value else "#68b9a4" if value<4 else "#e0b477"
        d.rounded_rectangle((xx,72,xx+4,76),radius=1,fill=col)

    # Render at twice the native pixel size; crisp type is overlaid afterward.
    out=img.resize((W*SCALE,H*SCALE),Image.Resampling.NEAREST)
    draw=ImageDraw.Draw(out)
    try:
        titlefont=ImageFont.truetype("DejaVuSansMono-Bold.ttf",12)
        smallfont=ImageFont.truetype("DejaVuSans.ttf",10)
    except OSError:
        titlefont=ImageFont.load_default()
        smallfont=titlefont
    active=sum(v>0 for v in counts.values())
    draw.text((14,136),"LEARNING POND",font=titlefont,fill=C["text"])
    draw.text((14,151),f"Lab activity  ·  {active}/14 active days",font=smallfont,fill=C["muted"])
    return out

def render(counts, output):
    frames=[draw_frame(i,84,counts) for i in range(84)]
    # Use one shared adaptive palette, reducing size and avoiding flicker.
    sheet=Image.new("RGB",(W*SCALE,H*SCALE*len(frames)))
    for i,frame in enumerate(frames):
        sheet.paste(frame,(0,i*H*SCALE))
    pal=sheet.quantize(colors=64,method=Image.Quantize.MEDIANCUT)
    frames=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
    output.parent.mkdir(parents=True,exist_ok=True)
    frames[0].save(output,save_all=True,append_images=frames[1:],duration=70,loop=0,optimize=True,disposal=1)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",default="Thizisfranklin/DataScience_Lab")
    parser.add_argument("--as-of",type=date.fromisoformat,default=datetime.now(timezone.utc).date())
    parser.add_argument("--snapshot",type=Path,help="Optional JSON date-to-count mapping for an offline render")
    parser.add_argument("--output",type=Path,default=Path("assets/learning-pond.gif"))
    args=parser.parse_args()
    if args.snapshot:
        raw=json.loads(args.snapshot.read_text())
        counts={str(args.as_of-timedelta(days=13-i)): int(raw.get(str(args.as_of-timedelta(days=13-i)),0)) for i in range(14)}
    else:
        counts=activity(args.repo,args.as_of)
    render(counts,args.output)

if __name__=="__main__":
    main()
