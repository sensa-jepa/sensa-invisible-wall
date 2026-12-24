"""Build the standalone trajectory reader from the committed tables, without a web server."""

from pathlib import Path
import sys
import json
import argparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ROOT, verify, hosted


def build():
    rows, steps = verify()
    outcomes = json.loads((ROOT / "verification/hosted.json").read_bytes())
    totals = hosted(rows, outcomes)
    data = []
    for i, r in enumerate(rows):
        trace = [
            [float(t["goal_distance_m"]) * 100, float(t["controller_ms"])]
            for t in steps
            if int(t["task"]) == i
        ]
        data.append(
            [
                i,
                int(r["first_step"]),
                int(r["wall_hits"]),
                outcomes[i]["first_step"],
                outcomes[i]["wall_hits"],
                trace,
            ]
        )
    return (
        PAGE.replace(
            "DATA_PLACEHOLDER", json.dumps(data, allow_nan=False, separators=(",", ":"))
        )
        .replace("GOALS_PLACEHOLDER", str(totals["goals"]))
        .replace("MATCH_PLACEHOLDER", str(totals["same_first"]))
    )


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' file:; base-uri 'none'; form-action 'none'">
<title>SenSa · Invisible wall · Episode records</title>
<style>
*{box-sizing:border-box}body{max-width:970px;margin:0 auto;padding:32px 5%;font:16px/1.5 system-ui,sans-serif;color:#102435;font-variant-numeric:tabular-nums}
header{display:flex;justify-content:space-between;color:#006f64;letter-spacing:.08em;font-weight:650;font-size:.81em;padding-bottom:12px;border-bottom:1px solid #d5dfe3}
h1{font:600 clamp(25px,4vw,36px)/1.18 Georgia,serif;margin:26px 0 8px}p{margin:0 0 1.15em}a{color:#006f64}select,button{background:white;border:1px solid #b1c2cb;border-radius:4px;padding:8px 13px;color:inherit;font:inherit;cursor:pointer}
nav{display:flex;gap:8px;align-items:center;margin-top:25px}select{font-weight:bold;max-width:180px}button:hover,select:hover{background:#e8f4f1}button:disabled{opacity:.44}
table{width:100%;border-collapse:collapse;font-size:.91em}th,td{text-align:right;border-bottom:1px solid #deeaee;padding:10px 4px}th:first-child,td:first-child{text-align:left}
h2{font-size:1em;margin:23px 0 0}svg,img{width:100%;display:block}figcaption,footer,small{font-size:14px;color:#415c6b}figure{margin:1em 0}footer{margin-top:24px;padding-top:12px;border-top:1px solid #d5dfe3}
[hidden]{display:none}#cursor{width:100%;accent-color:#006f64}output{color:#006f64;font-weight:600;display:block;margin:6px 0}
</style></head>
<body><header><span>SenSa</span><span>PREPLAYWM &nbsp; / &nbsp; CUBE</span></header>
<h1>Transport around an invisible wall</h1>
<p>SenSa reached 50 of 50 goals. The hosted replay reached GOALS_PLACEHOLDER of 50 and matched MATCH_PLACEHOLDER first success steps.</p>
<nav aria-label="Task navigation"><button id="prev" aria-label="Previous task">←</button>
<select aria-label="Task" id="task"></select><button id="next" aria-label="Next task">→</button></nav>
<table><thead><tr><th>Measurement</th><th>First success</th><th>Wall hits</th></tr></thead>
<tbody><tr><td>Original experiment</td><td id="first"></td><td id="hits"></td></tr>
<tr><td>GitHub replay</td><td id="again"></td><td id="contacts"></td></tr></tbody></table>
<h2>Cube-to-goal distance · cm</h2>
<svg id="distance" viewBox="0 0 770 195" role="img" aria-label="Distance in centimetres by action"></svg>
<small>The horizontal line marks the 4 cm success threshold. The vertical line marks the selected action.</small>
<h2>Controller time · ms</h2>
<svg id="time" viewBox="0 0 770 145" role="img" aria-label="Controller latency by action"></svg>
<label for="cursor">Inspect an action</label><input id="cursor" type="range" min="1" value="1">
<output id="value" aria-live="polite"></output>
<p><small>These measurements come from the original controller run. The replay used recorded actions and had no controller calls.</small></p>
<figure id="example"><img id="film" alt="Simulator and local overhead diagnostic"><figcaption>The evaluator reveals the hidden wall in the right panel. The animation plays independently of the selected action.</figcaption></figure>
<footer><a href="episodes.csv">Episode records</a> · <a href="verification/measurements.csv">Per-action measurements</a> · <a href="verification/hosted.json">Hosted outcomes</a> · <a href="SenSa-Invisible-Wall.pdf">Report</a></footer>
<script id="data" type="application/json">DATA_PLACEHOLDER</script>
<script>
const $=id=>document.getElementById(id), data=JSON.parse($("data").textContent);
const task=$("task"),cursor=$("cursor");
data.forEach(row=>task.add(new Option("Task "+row[0],row[0])));
function plot(id,points,index,selected){
 const high=index?145:195,bottom=high-27,top=14;
 const unit=index?5:10,maximum=Math.ceil(Math.max(...points.map(p=>p[index]),unit)/unit)*unit;
 const x=i=>52+i*685/(points.length-1),y=d=>bottom-(bottom-top)*d/maximum;
 let block='';
 for(let i=0;i<5;i++){
  const v=i*maximum/4;
  block+='<path stroke="#dfebef" d="M52 '+y(v)+'H737"/><text x="43" y="'+(y(v)+5)+'" text-anchor="end">'+v+'</text>';
 }
 if(index===0)block+='<path stroke="#ad481d" stroke-dasharray="6 3" d="M52 '+y(4)+'H737"/>';
 const path=points.map((p,i)=>x(i)+','+y(p[index])).join(" ");
 block+='<polyline stroke="#007d72" stroke-width="2.4" points="'+path+'" fill="none"/>';
 block+='<path stroke="#16354a" d="M'+x(selected)+' '+top+'V'+bottom+'"/><circle fill="#16354a" r="4" cx="'+x(selected)+'" cy="'+y(points[selected][index])+'"/>';
 block+='<text x="52" y="'+(high-5)+'">1</text><text x="395" text-anchor="middle" y="'+(high-5)+'">Action</text><text x="737" text-anchor="end" y="'+(high-5)+'">'+points.length+'</text>';
 $(id).innerHTML='<g font-size="15" fill="#415c6b">'+block+'</g>';
}
function inspect(){
 const trace=data[+task.value][5],n=+cursor.value-1;
 plot("distance",trace,0,n);plot("time",trace,1,n);
 $("value").textContent="Action "+(n+1)+" of "+trace.length+" · "+trace[n][0].toFixed(2)+" cm · "+trace[n][1].toFixed(3)+" ms";
}
function show(i){
 const row=data[i];task.value=String(i);
 ["first","hits","again","contacts"].forEach((id,j)=>$(id).textContent=row[j+1]??"Miss");
 $("prev").disabled=i===0;$("next").disabled=i===data.length-1;
 $("example").hidden=i>1;
 if(i<2)$("film").src="verification/task-"+i+".webp";
 cursor.max=row[5].length;cursor.value=cursor.max;inspect();
}
task.onchange=()=>show(+task.value);cursor.oninput=inspect;
$("prev").onclick=()=>show(+task.value-1);$("next").onclick=()=>show(+task.value+1);show(0);
</script></body></html>
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    file = ROOT / "index.html"
    if parser.parse_args().check:
        if file.read_text("utf8") != build():
            raise ValueError("Reader differs from tables")
        print("Offline reader matches all episode, measurement and replay records.")
    else:
        file.write_bytes(build().encode("utf8"))
