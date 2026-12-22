#!/usr/bin/env python3
"""Render a profile graphic using only public GitHub repository metadata."""
import argparse
import collections
import html
import json
import os
import pathlib
import re
import urllib.request

COLORS = {"JavaScript":"#f1da62","Python":"#60a5fa","CSS":"#c084fc","HTML":"#f79c81","TypeScript":"#5ad6e6","PHP":"#a5a6ee","C":"#a5b4c7","C++":"#fa88b6","Unclassified":"#7787a7","Other":"#8592a8"}

def public_repos(owner, token=None):
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", owner):
        raise ValueError("Invalid GitHub owner")
    headers={"Accept":"application/vnd.github+json","User-Agent":"multimedia-zauber-profile-stats","X-GitHub-Api-Version":"2022-11-28"}
    if token:
        headers["Authorization"] = "Bearer " + token
    result=[]
    for page in range(1, 101):
        url=f"https://api.github.com/users/{owner}/repos?type=owner&per_page=100&page={page}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
            data=json.load(response)
        if not isinstance(data,list):
            raise ValueError("Expected a public repository list")
        result.extend(data)
        if len(data)<100:
            return result
    raise ValueError("Exceeded supported pagination")

def summarise(repos, owner):
    items=[r for r in repos if isinstance(r,dict) and r.get("private") is False and r.get("fork") is False and str(r.get("owner",{}).get("login","")).lower()==owner.lower() and str(r.get("name","")).lower()!=owner.lower()]
    languages=collections.Counter(str(r.get("language") or "Unclassified")[:40] for r in items)
    ranked=sorted(languages.items(),key=lambda t:(-t[1],t[0].lower()))
    if len(ranked)>8:
        ranked=ranked[:7]+[("Other",sum(n for _,n in ranked[7:]))]
    return {"repositories":len(items),"stars":sum(max(0,int(r.get("stargazers_count",0))) for r in items),"forks":sum(max(0,int(r.get("forks_count",0))) for r in items),"languages":ranked}

def render(s):
    total=s["repositories"]
    chart=s["languages"]
    pieces=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="376" viewBox="0 0 960 376" role="img" aria-labelledby="title desc">',
            '<title id="title">Public GitHub activity and primary languages</title>',
            '<desc id="desc">Statistics from public, non-fork repositories, excluding the profile repository.</desc>',
            '<defs><linearGradient id="surface" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#111c31"/><stop offset="1" stop-color="#1c1935"/></linearGradient><clipPath id="bar"><rect x="32" y="211" width="896" height="14" rx="7"/></clipPath></defs>',
            '<rect x=".5" y=".5" width="959" height="375" rx="15" fill="url(#surface)" stroke="#344767"/>',
            '<g font-family="system-ui, Segoe UI, sans-serif"><text x="32" y="36" font-weight="700" font-size="22" fill="#edf4ff">Public GitHub projects</text>']
    for (x,label,value,color) in [(32,"Own repositories",total,"#5ce0ef"),(336,"Received stars",s["stars"],"#a4b7ff"),(640,"Repository forks",s["forks"],"#c69bff")]:
        pieces.append(f'<rect x="{x}" y="54" width="288" height="101" rx="10" fill="#10192b" stroke="#334567"/><text x="{x+18}" y="83" font-size="15" fill="#a5b6d0">{label}</text><text x="{x+18}" y="131" font-size="39" font-weight="750" fill="{color}">{value:,}</text>')
    pieces.append('<text x="32" y="190" fill="#edf4ff" font-size="18" font-weight="650">Primary languages by repository</text><rect x="32" y="211" width="896" height="14" rx="7" fill="#34405b"/><g clip-path="url(#bar)">')
    offset=32
    palette=["#87d8af","#fdaf78","#b8a9e9","#71c8dc","#a9b7d0"]
    for i,(language,count) in enumerate(chart):
        width=896*count/total if total else 0
        color=COLORS.get(language,palette[i%len(palette)])
        pieces.append(f'<rect x="{offset:.3f}" y="211" width="{width:.3f}" height="14" fill="{color}"/>')
        offset+=width
    pieces.append('</g>')
    for i,(language,count) in enumerate(chart):
        x=32+(i%2)*456
        y=253+(i//2)*29
        color=COLORS.get(language,palette[i%len(palette)])
        safe=html.escape(language[:24])
        percent=100*count/total if total else 0
        pieces.append(f'<circle cx="{x+6}" cy="{y}" r="6" fill="{color}"/><text x="{x+19}" y="{y+5}" fill="#e4eafa" font-size="15">{safe}</text><text x="{x+427}" y="{y+5}" text-anchor="end" fill="#b4c3dc" font-size="14">{count} · {percent:.1f}%</text>')
    if not chart:
        pieces.append('<text x="32" y="260" fill="#a5b6d0" font-size="16">No public project languages yet.</text>')
    pieces.append('<text x="32" y="359" fill="#92a5c7" font-size="12">Public own repositories only · Primary language counts, not lines of code</text></g></svg>')
    return "\n".join(pieces)+"\n"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--owner",default=os.environ.get("GITHUB_REPOSITORY_OWNER","Multimedia-Zauber"))
    parser.add_argument("--snapshot",type=pathlib.Path,help="Optional local public-repository JSON snapshot for offline generation")
    parser.add_argument("--output",type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[1]/"assets"/"stats.svg")
    args=parser.parse_args()
    repos=json.loads(args.snapshot.read_text(encoding="utf-8")) if args.snapshot else public_repos(args.owner,os.environ.get("GH_TOKEN"))
    stats=summarise(repos,args.owner)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(render(stats),encoding="utf-8")
    print(f"Generated public stats for {stats['repositories']} repositories")

if __name__=="__main__":
    main()
