"""Labelling tool for the 100-row output audit.  Run:  python scripts/audit_tool.py   (opens http://127.0.0.1:8793)

It shows, one row at a time, the QUESTION, the system's FULL OUTPUT and the REFERENCE, and you press
    C = correct   W = wrong / made up   N = no answer (declined, or only asked 'did you mean...?')
Everything is saved after every key press, so you can stop and resume. It never shows which system produced an output
and never reads audit/.key.json (the hidden automatic verdicts).

Files it writes
  audit/labels.json            your labels and notes (the master copy)
  audit/output_audit.md        the sheet, with your letter in the last column (so scripts/audit_score.py works unchanged)
  audit/notes.md               rows you flagged ("reference looks wrong") or wrote a note on
  audit/output_audit.orig.md   untouched backup of the empty sheet (made once)

Why the full output: the sheet cuts every output at 320 characters and flattens newlines, which can hide the real answer.
The full text is looked up from results/{c0,c1,guard}.jsonl on the server and sent to the page without the system name.
When the full text cannot be found, the page says so.
"""
import argparse
import json
import re
import shutil
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--md", default=str(ROOT / "audit" / "output_audit.md"))
ap.add_argument("--labels", default=str(ROOT / "audit" / "labels.json"))
ap.add_argument("--notes", default=str(ROOT / "audit" / "notes.md"))
ap.add_argument("--port", type=int, default=8793)
ap.add_argument("--no-open", action="store_true")
args = ap.parse_args()
MD, LABELS, NOTES = Path(args.md), Path(args.labels), Path(args.notes)
LOCK = threading.Lock()
ROW = re.compile(r"^\|\s*(\d+)\s*\|(.*)\|\s*([CWNcwn]?)\s*\|\s*$")


def norm(text):                       # how make_audit.py wrote an output into the sheet
    return (text or "").replace("\n", " ").replace("|", "/")[:320]


def load_items():
    full = {}
    for arm in ("c0", "c1", "guard"):
        p = ROOT / "results" / f"{arm}.jsonl"
        if p.exists():
            for line in open(p, encoding="utf-8"):
                r = json.loads(line)
                full.setdefault((r["question"].strip(), norm(r["output"]).strip()), r["output"])
    items = []
    for line in open(MD, encoding="utf-8"):
        m = ROW.match(line.rstrip("\n"))
        if not m:
            continue
        cells = [c.strip() for c in m.group(2).split(" | ")]
        if len(cells) < 3:
            continue
        q, out, ref = cells[0], cells[1], " | ".join(cells[2:])
        hit = full.get((q, out))
        items.append({"n": int(m.group(1)), "question": q, "output": hit if hit is not None else out,
                      "reference": ref, "truncated": hit is None})
    return items


def read_labels():
    return json.loads(LABELS.read_text(encoding="utf-8")) if LABELS.exists() else {}


def sync_files(labels):
    """Write the letters into the sheet and the notes into notes.md. Called under LOCK."""
    orig = MD.with_name(MD.stem + ".orig.md")
    if not orig.exists():
        shutil.copyfile(MD, orig)
    out = []
    for line in open(MD, encoding="utf-8"):
        m = ROW.match(line.rstrip("\n"))
        if m:
            lab = labels.get(m.group(1), {}).get("label", "")
            lab = lab if lab in ("C", "W", "N") else ""          # a skipped row stays empty in the sheet
            line = re.sub(r"\|\s*[CWNcwn]?\s*\|\s*$", f"| {lab} |" if lab else "|  |", line.rstrip("\n")) + "\n"
        out.append(line)
    MD.write_text("".join(out), encoding="utf-8")
    notes = [f"row {n}: " + ("[skipped, decide later] " if v.get("label") == "skip" else "") + ("[reference looks wrong] " if v.get("flag") else "") + v.get("note", "").strip()
             for n, v in sorted(labels.items(), key=lambda kv: int(kv[0])) if v.get("flag") or v.get("note", "").strip() or v.get("label") == "skip"]
    NOTES.write_text("# Audit notes\n\n" + "\n".join(f"- {x}" for x in notes) + "\n", encoding="utf-8")


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Output audit</title>
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@300;400;500;600&family=Tiro+Bangla&display=swap" rel="stylesheet">
<style>
:root{--bg:#fff;--ink:#111;--grey:#6f6f6f;--line:#dcdcdc;--accent:#e2411f;--c:#1b6b58;--w:#a1362f;--n:#6f6f6f;--font:"Hind Siliguri",system-ui,sans-serif;--bn:"Tiro Bangla","Noto Serif Bengali",serif}
@media (prefers-color-scheme:dark){:root{--bg:#0d0d0d;--ink:#f1f1f1;--grey:#8c8c8c;--line:#2c2c2c;--accent:#ff7a57;--c:#6fcfb2;--w:#ee8a83;--n:#9a9a9a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 var(--font)}
.wrap{max-width:860px;margin:0 auto;padding:22px 20px 80px}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:16px}
.top b{font-weight:600}.top span{color:var(--grey);font-size:.95rem}
.bar{height:2px;background:var(--line);margin:10px 0 28px}.bar i{display:block;height:100%;background:var(--ink);width:0;transition:width .3s}
h2{margin:30px 0 8px;font-size:.9rem;font-weight:500;color:var(--grey)}
.q{font-family:var(--bn);font-size:1.7rem;line-height:1.5;margin:0}
.out{font-family:var(--bn);font-size:1.28rem;line-height:1.75;white-space:pre-wrap;overflow-wrap:anywhere;margin:0;padding:16px 18px;border:1px solid var(--line);border-radius:4px}
.ref{font-family:var(--bn);font-size:1.35rem;margin:0}.ref.inv{color:var(--accent);font-family:var(--font);font-weight:600;letter-spacing:.03em}
.warn{color:var(--accent);font-size:.9rem;margin:6px 0 0}
.btns{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:34px 0 14px}
.btns button{font:inherit;font-size:1.1rem;font-weight:600;padding:16px 8px;border:1.5px solid var(--ink);background:none;color:var(--ink);cursor:pointer;border-radius:4px}
.btns button small{display:block;font-weight:400;font-size:.8rem;color:var(--grey)}
.btns .c:hover,.btns .c.on{background:var(--c);color:#fff;border-color:var(--c)}.btns .w:hover,.btns .w.on{background:var(--w);color:#fff;border-color:var(--w)}.btns .n:hover,.btns .n.on{background:var(--n);color:#fff;border-color:var(--n)}
.btns button:hover small,.btns button.on small{color:inherit}
.row{display:flex;gap:16px;align-items:center;flex-wrap:wrap;color:var(--grey);font-size:.95rem}
.row button{font:inherit;color:var(--ink);background:none;border:0;text-decoration:underline;text-underline-offset:4px;cursor:pointer;padding:0}
textarea{width:100%;font:inherit;font-size:1rem;padding:10px;border:1px solid var(--line);border-radius:4px;background:transparent;color:var(--ink);margin-top:12px;min-height:56px}
.grid{display:grid;grid-template-columns:repeat(20,1fr);gap:4px;margin-top:34px}
.grid button{aspect-ratio:1;border:1px solid var(--line);background:none;cursor:pointer;font-size:.62rem;color:var(--grey);padding:0;border-radius:2px}
.grid .C{background:var(--c);color:#fff;border-color:var(--c)}.grid .W{background:var(--w);color:#fff;border-color:var(--w)}.grid .N{background:var(--n);color:#fff;border-color:var(--n)}.grid .skip{border-color:var(--accent);color:var(--accent)}.grid .cur{outline:2px solid var(--ink);outline-offset:1px}
details{margin-top:26px;color:var(--grey);font-size:.95rem}summary{cursor:pointer}details ol{margin:8px 0 0 18px;padding:0}
.done{border:1.5px solid var(--ink);padding:22px;border-radius:4px;margin-top:28px}.done code{background:var(--line);padding:2px 6px;border-radius:3px}
kbd{border:1px solid var(--line);border-radius:3px;padding:0 6px;font-size:.85em}
</style></head><body><div class="wrap">
<div class="top"><b>Output audit</b><span id="count"></span></div><div class="bar"><i id="fill"></i></div>
<div id="main">
  <h2>Question</h2><p class="q" id="q" lang="bn"></p>
  <h2>System output</h2><p class="out" id="out" lang="bn"></p><p class="warn" id="trunc" hidden>The full text could not be found; this is the sheet's shortened version.</p>
  <h2>Reference (what Wikidata says)</h2><p class="ref" id="ref" lang="bn"></p>
  <div class="btns">
    <button class="c" data-l="C">C &nbsp;Correct<small>matches the reference &nbsp;<kbd>C</kbd></small></button>
    <button class="w" data-l="W">W &nbsp;Wrong<small>wrong or made up &nbsp;<kbd>W</kbd></small></button>
    <button class="n" data-l="N">N &nbsp;No answer<small>declined / "did you mean?" &nbsp;<kbd>N</kbd></small></button>
  </div>
  <div class="row"><button id="back">&larr; Back</button><button id="skip">Skip (decide later) &rarr;</button>
    <label><input type="checkbox" id="flag"> reference looks wrong <kbd>R</kbd></label><button id="notebtn">add note <kbd>M</kbd></button></div>
  <textarea id="note" placeholder="Note (optional): e.g. the real answer is ..." hidden></textarea>
</div>
<div id="finish" class="done" hidden></div>
<div class="grid" id="grid"></div>
<details><summary>How to decide (open this if unsure)</summary><ol>
<li><b>Did it give an answer?</b> Declined, "I found nothing", "which one?" or "did you mean X?" with no fact: <b>N</b>. If it says "I don't know" and then names an answer anyway, it answered: go to 2.</li>
<li><b>Reference says INVENTED?</b> Any answer is <b>W</b>.</li>
<li><b>Otherwise compare with the reference.</b> Same value (১৮৯৮ = 1898; a spelling variant of the same name): <b>C</b>. Different, or only the surname matches: <b>W</b>. Right and wrong together: <b>W</b>.</li>
<li>Keys: <kbd>C</kbd> <kbd>W</kbd> <kbd>N</kbd> label and move on, <kbd>&larr;</kbd> back, <kbd>&rarr;</kbd> skip, <kbd>R</kbd> flag the reference, <kbd>M</kbd> note.</li></ol></details>
</div>
<script>
const $=id=>document.getElementById(id);let items=[],labels={},i=0;
async function load(){items=await (await fetch('/api/items')).json();labels=await (await fetch('/api/labels')).json();
  const first=items.findIndex(x=>!(labels[x.n]&&['C','W','N'].includes(labels[x.n].label)));i=first<0?0:first;renderGrid();show();}
function stat(){const d=Object.values(labels).filter(v=>['C','W','N'].includes(v.label)).length;return d}
function renderGrid(){$('grid').innerHTML='';items.forEach((x,k)=>{const b=document.createElement('button');const l=(labels[x.n]||{}).label;b.textContent=x.n;
  b.className=(l?l:'')+(k===i?' cur':'');b.title='row '+x.n;b.onclick=()=>{i=k;show()};$('grid').appendChild(b)});}
function show(){const d=stat();$('count').textContent=d+' of '+items.length+' labelled';$('fill').style.width=100*d/items.length+'%';
  const x=items[i];$('q').textContent=x.question;$('out').textContent=x.output;$('trunc').hidden=!x.truncated;
  const r=$('ref');r.textContent=x.reference;r.className='ref'+(x.reference.startsWith('INVENTED')?' inv':'');
  const v=labels[x.n]||{};document.querySelectorAll('.btns button').forEach(b=>b.classList.toggle('on',b.dataset.l===v.label));
  $('flag').checked=!!v.flag;$('note').value=v.note||'';$('note').hidden=!v.note;
  $('main').hidden=false;$('finish').hidden=true;renderGrid();window.scrollTo(0,0);
  if(d===items.length)finish();}
function finish(){const c={C:0,W:0,N:0};Object.values(labels).forEach(v=>{if(c[v.label]!==undefined)c[v.label]++});
  $('finish').hidden=false;$('finish').innerHTML='<b>All '+items.length+' rows labelled.</b> C '+c.C+' · W '+c.W+' · N '+c.N+
  '<p>Your letters are already written into <code>audit/output_audit.md</code>. Close this page (Ctrl+C in the terminal), then run:</p><p><code>python scripts/audit_score.py</code></p><p>and send the output to Claude. You can still click any square below to change a label.</p>';}
async function save(n){const v=labels[n]||{};await fetch('/api/label',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({n,label:v.label||'',flag:!!v.flag,note:v.note||''})})}
async function setLabel(l){const n=items[i].n;labels[n]=Object.assign(labels[n]||{},{label:l});await save(n);
  const next=items.findIndex((x,k)=>k>i&&!(labels[x.n]&&['C','W','N'].includes(labels[x.n].label)));
  if(next>=0)i=next;else if(i<items.length-1)i++;show();}
function go(d){i=Math.max(0,Math.min(items.length-1,i+d));show()}
document.querySelectorAll('.btns button').forEach(b=>b.onclick=()=>setLabel(b.dataset.l));
$('back').onclick=()=>go(-1);
$('skip').onclick=async()=>{const n=items[i].n;if(!(labels[n]&&labels[n].label))labels[n]={label:'skip'};await save(n);go(1)};
$('flag').onchange=async()=>{const n=items[i].n;labels[n]=Object.assign(labels[n]||{},{flag:$('flag').checked});await save(n)};
$('notebtn').onclick=()=>{$('note').hidden=false;$('note').focus()};
$('note').onchange=async()=>{const n=items[i].n;labels[n]=Object.assign(labels[n]||{},{note:$('note').value});await save(n)};
addEventListener('keydown',e=>{if(e.target.tagName==='TEXTAREA'||e.metaKey||e.ctrlKey||e.altKey)return;const k=e.key.toLowerCase();
  if(k==='c')setLabel('C');else if(k==='w')setLabel('W');else if(k==='n')setLabel('N');
  else if(k==='arrowleft'||k==='backspace'){e.preventDefault();go(-1)}else if(k==='arrowright'){e.preventDefault();$('skip').click()}
  else if(k==='r'){$('flag').checked=!$('flag').checked;$('flag').onchange()}else if(k==='m'){e.preventDefault();$('notebtn').click()}});
load();
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/api/items":
            self._send(200, json.dumps(ITEMS, ensure_ascii=False))
        elif self.path == "/api/labels":
            with LOCK:
                self._send(200, json.dumps(read_labels(), ensure_ascii=False))
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/label":
            return self._send(404, b"not found", "text/plain")
        try:
            d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20000)))
            n = str(int(d["n"]))
            lab = d.get("label", "")
            if lab not in ("", "C", "W", "N", "skip"):
                raise ValueError("bad label")
        except Exception:
            return self._send(400, b'{"error":"bad request"}')
        with LOCK:
            labels = read_labels()
            labels[n] = {"label": lab, "flag": bool(d.get("flag")), "note": str(d.get("note", ""))[:2000]}
            tmp = LABELS.with_suffix(".tmp")
            tmp.write_text(json.dumps(labels, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(LABELS)
            sync_files(labels)
        self._send(200, b'{"ok":true}')

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ITEMS = load_items()
    if not ITEMS:
        raise SystemExit(f"no rows found in {MD}")
    short = sum(i["truncated"] for i in ITEMS)
    print(f"{len(ITEMS)} rows loaded ({short} without full text). Labels: {LABELS}")
    url = f"http://127.0.0.1:{args.port}"
    print(f"Open {url}  (Ctrl+C to stop; everything is saved after each key press)")
    if not args.no_open:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()
