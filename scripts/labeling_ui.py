"""Local web UI for independent human labeling (ratings, evidence, extraction)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.application.text_extraction import extract_text

ROOT = Path(__file__).resolve().parents[1]
SPLITS = {
    "development": (ROOT / "CV_JD_Dataset", ROOT / "labeling_kit/current_dataset"),
    "holdout": (ROOT / "CV_JD_Holdout", ROOT / "labeling_kit/holdout"),
}

app = FastAPI(title="CV-JD Human Labeling Tool")


def _paths(split: str):
    if split not in SPLITS:
        raise HTTPException(400, f"Invalid split: {split}")
    return SPLITS[split]


def _read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), list(reader.fieldnames or [])


def _write_csv(path: Path, rows: list[dict], fieldnames: list[str]):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _load_doc_text(data_dir: Path, jd_id: str, cv_file: str):
    jd_dir = data_dir / jd_id
    jd_files = [
        p for p in jd_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".txt", ".docx", ".pdf"}
        and not p.name.startswith("~$")
    ]
    jd_text = extract_text(jd_files[0].read_bytes(), jd_files[0].name)[0] if jd_files else ""
    cv_path = jd_dir / "CVs" / cv_file
    cv_text = extract_text(cv_path.read_bytes(), cv_path.name)[0] if cv_path.exists() else ""
    return jd_text, cv_text


class RatingPayload(BaseModel):
    jd_id: str
    cv_file: str
    score_1_5: str
    reviewer: str
    ghi_chu: str = ""


class EvidencePayload(BaseModel):
    id: str
    verdict: str
    reviewer: str
    ghi_chu: str = ""


class ExtractionPayload(BaseModel):
    jd_id: str
    cv_file: str
    reviewer: str
    expected: dict


@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_PAGE


@app.get("/api/doc")
def get_doc(split: str, jd_id: str, cv_file: str):
    data_dir, _ = _paths(split)
    jd_text, cv_text = _load_doc_text(data_dir, jd_id, cv_file)
    return {"jd_text": jd_text, "cv_text": cv_text}


@app.get("/api/ratings")
def get_ratings(split: str = "development", rater: int = 1):
    _, labels_dir = _paths(split)
    path = labels_dir / f"rater_{rater}_labels.csv"
    rows, _ = _read_csv(path)
    return {"rows": rows}


@app.get("/api/compare")
def get_compare(split: str = "holdout"):
    _, labels_dir = _paths(split)
    r1_rows, _ = _read_csv(labels_dir / "rater_1_labels.csv")
    r2_rows, _ = _read_csv(labels_dir / "rater_2_labels.csv")
    by_key_2 = {(r["jd_id"], r["cv_file"]): r for r in r2_rows}
    merged = []
    for r1 in sorted(r1_rows, key=lambda x: (x["jd_id"], x["cv_file"])):
        k = (r1["jd_id"], r1["cv_file"])
        r2 = by_key_2.get(k, {})
        s1 = r1.get("score_1_5", "").strip()
        s2 = r2.get("score_1_5", "").strip()
        diff = abs(int(s1) - int(s2)) if s1.isdigit() and s2.isdigit() else None
        merged.append({
            "jd_id": r1["jd_id"],
            "cv_file": r1["cv_file"],
            "r1_score": s1,
            "r1_reviewer": r1.get("reviewer", "").strip() or "quang",
            "r1_note": r1.get("ghi_chu", "").strip(),
            "r2_score": s2,
            "r2_reviewer": r2.get("reviewer", "").strip() or "lam",
            "r2_note": r2.get("ghi_chu", "").strip(),
            "diff": diff,
        })
    return {"rows": merged}


@app.post("/api/ratings")
def save_rating(payload: RatingPayload, split: str = "development", rater: int = 1):
    if payload.score_1_5 not in {"1", "2", "3", "4", "5"}:
        raise HTTPException(400, "score_1_5 must be 1..5")
    if not payload.reviewer.strip():
        raise HTTPException(400, "reviewer is required")
    _, labels_dir = _paths(split)
    path = labels_dir / f"rater_{rater}_labels.csv"
    rows, fields = _read_csv(path)
    for row in rows:
        if row["jd_id"] == payload.jd_id and row["cv_file"] == payload.cv_file:
            row["score_1_5"] = payload.score_1_5
            row["reviewer"] = payload.reviewer.strip()
            row["source"] = "human"
            row["ghi_chu"] = payload.ghi_chu.strip()
            _write_csv(path, rows, fields)
            return {"ok": True}
    raise HTTPException(404, "Row not found")


@app.get("/api/evidence")
def get_evidence(split: str = "development", rater: int = 1):
    _, labels_dir = _paths(split)
    path = labels_dir / f"evidence_rater_{rater}.csv"
    rows, _ = _read_csv(path)
    return {"rows": rows}


@app.post("/api/evidence")
def save_evidence(payload: EvidencePayload, split: str = "development", rater: int = 1):
    if payload.verdict not in {"dung", "mot_phan", "sai"}:
        raise HTTPException(400, "verdict must be dung, mot_phan, or sai")
    if not payload.reviewer.strip():
        raise HTTPException(400, "reviewer is required")
    _, labels_dir = _paths(split)
    path = labels_dir / f"evidence_rater_{rater}.csv"
    rows, fields = _read_csv(path)
    for row in rows:
        if row["id"] == payload.id:
            row["verdict"] = payload.verdict
            row["reviewer"] = payload.reviewer.strip()
            row["source"] = "human"
            row["ghi_chu"] = payload.ghi_chu.strip()
            _write_csv(path, rows, fields)
            return {"ok": True}
    raise HTTPException(404, "Evidence ID not found")


@app.get("/api/extraction")
def get_extraction(split: str = "development"):
    _, labels_dir = _paths(split)
    path = labels_dir / "extraction_ground_truth.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    return {"rows": rows}


@app.post("/api/extraction")
def save_extraction(payload: ExtractionPayload, split: str = "development"):
    if not payload.reviewer.strip():
        raise HTTPException(400, "reviewer is required")
    _, labels_dir = _paths(split)
    path = labels_dir / "extraction_ground_truth.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    for row in rows:
        if row["jd_id"] == payload.jd_id and row["cv_file"] == payload.cv_file:
            row["reviewer"] = payload.reviewer.strip()
            row["source"] = "human"
            row["expected"] = payload.expected
            path.write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                encoding="utf-8",
            )
            return {"ok": True}
    raise HTTPException(404, "Extraction row not found")


HTML_PAGE = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>CV-JD Human Labeling Tool</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#f5f6fa;color:#1f2937}
header{background:#1e3a8a;color:#fff;padding:12px 20px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
header select,header input{padding:6px 10px;border-radius:6px;border:none;font-size:14px}
.tabs{display:flex;gap:8px;margin-left:auto}
.tabs button{padding:7px 14px;border:none;border-radius:6px;cursor:pointer;background:#3b82f6;color:#fff}
.tabs button.active{background:#f59e0b;color:#111827;font-weight:700}
main{padding:16px 20px;max-width:1400px;margin:auto}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.card{background:#fff;border-radius:8px;padding:14px;box-shadow:0 1px 3px rgba(0,0,0,.1)}
pre{white-space:pre-wrap;font-family:inherit;font-size:13px;max-height:460px;overflow:auto;background:#f9fafb;padding:10px;border-radius:6px;border:1px solid #e5e7eb}
.bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
button.score{padding:8px 16px;border:1px solid #d1d5db;border-radius:6px;cursor:pointer;background:#fff;font-weight:600}
button.score.sel{background:#2563eb;color:#fff;border-color:#2563eb}
input[type=text],textarea{width:100%;padding:7px;border:1px solid #d1d5db;border-radius:6px;box-sizing:border-box}
.status{font-size:13px;color:#059669;font-weight:600}
</style></head><body>
<header>
  <strong>CV-JD Labeling</strong>
  <select id="split" onchange="loadAll()"><option value="development">Development (80 CV)</option><option value="holdout">Holdout (20 CV)</option></select>
  <select id="rater" onchange="loadAll()"><option value="1">Rater 1</option><option value="2">Rater 2</option></select>
  <input id="reviewer" placeholder="Mã reviewer (vd: quang / lam)" value="">
  <div class="tabs">
    <button id="t-ratings" class="active" onclick="setTab('ratings')">1. Chấm điểm 1–5</button>
    <button id="t-evidence" onclick="setTab('evidence')">2. Duyệt bằng chứng</button>
    <button id="t-extraction" onclick="setTab('extraction')">3. Trích xuất</button>
    <button id="t-compare" onclick="setTab('compare')">4. Đối soát 2 Rater</button>
  </div>
</header>
<main id="app"></main>
<script>
let tab='ratings', rows=[], idx=0;
function setTab(t){tab=t; idx=0; document.querySelectorAll('.tabs button').forEach(b=>b.classList.remove('active')); document.getElementById('t-'+t).classList.add('active'); loadAll();}
async function loadAll(){
  const sp=document.getElementById('split').value, rt=document.getElementById('rater').value;
  const url=tab==='extraction'?`/api/extraction?split=${sp}`:tab==='compare'?`/api/compare?split=${sp}`:`/api/${tab}?split=${sp}&rater=${rt}`;
  const data=await (await fetch(url)).json(); rows=data.rows; idx=0; render();
}
function nextUnlabeled(){
  const i=rows.findIndex((r,k)=>k>idx && (tab==='ratings'?!r.score_1_5:tab==='evidence'?!r.verdict:tab==='compare'?(r.diff>=2):!r.expected));
  idx = i>=0 ? i : Math.min(rows.length-1, idx+1); render();
}
async function render(){
  const root=document.getElementById('app'); if(!rows.length){root.innerHTML='<p>Không có dữ liệu.</p>'; return;}
  const r=rows[idx], sp=document.getElementById('split').value;
  const done=rows.filter(x=>tab==='ratings'?x.score_1_5:tab==='evidence'?x.verdict:tab==='compare'?(x.diff!==null&&x.diff<2):x.expected).length;
  const nextLabel=tab==='compare'?'Tới cặp chênh ≥2 ⏭':'Tới mục chưa chấm ⏭';
  const nav=`<div class="bar"><button onclick="idx=Math.max(0,idx-1);render()">← Trước</button>
    <strong>${idx+1} / ${rows.length}</strong> (${tab==='compare'?'Đồng thuận (<2):':'Đã chấm:'} ${done}/${rows.length})
    <button onclick="idx=Math.min(rows.length-1,idx+1);render()">Sau →</button>
    <button onclick="nextUnlabeled()">${nextLabel}</button>
    <span class="status" id="msg"></span></div>`;
  if(tab==='compare'){
    const doc=await (await fetch(`/api/doc?split=${sp}&jd_id=${encodeURIComponent(r.jd_id)}&cv_file=${encodeURIComponent(r.cv_file)}`)).json();
    const warn=r.diff>=2?` <span style="color:#dc2626;font-weight:700">(Chênh ${r.diff} điểm!)</span>`:'';
    root.innerHTML=nav+`<div class="card" style="margin-bottom:12px"><div><strong>${r.jd_id}</strong> — ${r.cv_file}${warn}</div>
      <div class="bar" style="margin-top:8px"><strong>Rater 1 (${esc(r.r1_reviewer)}):</strong>
        ${[1,2,3,4,5].map(s=>`<button class="score ${r.r1_score==s?'sel':''}" onclick="savePair(1,'${s}')">${s}</button>`).join('')}
        <strong style="margin-left:16px">Rater 2 (${esc(r.r2_reviewer)}):</strong>
        ${[1,2,3,4,5].map(s=>`<button class="score ${r.r2_score==s?'sel':''}" onclick="savePair(2,'${s}')">${s}</button>`).join('')}
      </div></div>
      <div class="grid"><div class="card"><h4>JD</h4><pre>${esc(doc.jd_text)}</pre></div><div class="card"><h4>CV</h4><pre>${esc(doc.cv_text)}</pre></div></div>`;
  } else if(tab==='ratings'){
    const doc=await (await fetch(`/api/doc?split=${sp}&jd_id=${encodeURIComponent(r.jd_id)}&cv_file=${encodeURIComponent(r.cv_file)}`)).json();
    root.innerHTML=nav+`<div class="card" style="margin-bottom:12px"><div><strong>${r.jd_id}</strong> — ${r.cv_file}</div>
      <div class="bar" style="margin-top:8px">${[1,2,3,4,5].map(s=>`<button class="score ${r.score_1_5==s?'sel':''}" onclick="saveRating('${s}')">${s}</button>`).join('')}
      <input id="note" type="text" style="max-width:420px" placeholder="Ghi chú ngắn (tùy chọn)" value="${(r.ghi_chu||'').replace(/"/g,'&quot;')}"></div></div>
      <div class="grid"><div class="card"><h4>JD</h4><pre>${esc(doc.jd_text)}</pre></div><div class="card"><h4>CV</h4><pre>${esc(doc.cv_text)}</pre></div></div>`;
  } else if(tab==='evidence'){
    root.innerHTML=nav+`<div class="card"><p><strong>${r.id}</strong> | ${r.jd_id} | ${r.cv_file} (${r.cv_section})</p>
      <p><strong>Nhiệm vụ JD:</strong> ${esc(r.jd_task)}</p><p><strong>Bằng chứng CV:</strong> ${esc(r.cv_evidence)}</p>
      <div class="bar">${['dung','mot_phan','sai'].map(v=>`<button class="score ${r.verdict===v?'sel':''}" onclick="saveEv('${v}')">${v}</button>`).join('')}
      <input id="note" type="text" style="max-width:420px" placeholder="Ghi chú" value="${(r.ghi_chu||'').replace(/"/g,'&quot;')}"></div></div>`;
  } else {
    const doc=await (await fetch(`/api/doc?split=${sp}&jd_id=${encodeURIComponent(r.jd_id)}&cv_file=${encodeURIComponent(r.cv_file)}`)).json();
    const def=r.expected||{personal_info:{name:"",email:"",phone:"",location:""},summary:"",skills:[],experience:[],education:[],projects:[],certificates:[],languages:[]};
    root.innerHTML=nav+`<div class="grid"><div class="card"><h4>${r.jd_id} — ${r.cv_file}</h4><pre>${esc(doc.cv_text)}</pre></div>
      <div class="card"><h4>Ground Truth JSON (8 trường)</h4><textarea id="gtjson" rows="24">${esc(JSON.stringify(def,null,2))}</textarea>
      <div class="bar" style="margin-top:8px"><button class="score sel" onclick="saveEx()">Lưu Ground Truth</button></div></div></div>`;
  }
}
function esc(s){return (s||'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
function rev(){const v=document.getElementById('reviewer').value.trim(); if(!v){alert('Nhập mã reviewer ở thanh trên trước!'); throw 0;} return v;}
async function savePair(rt,s){
  const r=rows[idx], sp=document.getElementById('split').value;
  const rv=rt===1?r.r1_reviewer:r.r2_reviewer, note=rt===1?r.r1_note:r.r2_note;
  await fetch(`/api/ratings?split=${sp}&rater=${rt}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jd_id:r.jd_id,cv_file:r.cv_file,score_1_5:s,reviewer:rv,ghi_chu:note})});
  if(rt===1) r.r1_score=s; else r.r2_score=s;
  r.diff=(r.r1_score&&r.r2_score)?Math.abs(parseInt(r.r1_score)-parseInt(r.r2_score)):null;
  render(); document.getElementById('msg').textContent=`Đã lưu Rater ${rt}!`;
}
async function saveRating(s){
  const r=rows[idx], sp=document.getElementById('split').value, rt=document.getElementById('rater').value, rv=rev(), note=document.getElementById('note').value;
  await fetch(`/api/ratings?split=${sp}&rater=${rt}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jd_id:r.jd_id,cv_file:r.cv_file,score_1_5:s,reviewer:rv,ghi_chu:note})});
  r.score_1_5=s; r.reviewer=rv; r.source='human'; r.ghi_chu=note; document.getElementById('msg').textContent='Đã lưu!'; nextUnlabeled();
}
async function saveEv(v){
  const r=rows[idx], sp=document.getElementById('split').value, rt=document.getElementById('rater').value, rv=rev(), note=document.getElementById('note').value;
  await fetch(`/api/evidence?split=${sp}&rater=${rt}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:r.id,verdict:v,reviewer:rv,ghi_chu:note})});
  r.verdict=v; r.reviewer=rv; r.source='human'; r.ghi_chu=note; document.getElementById('msg').textContent='Đã lưu!'; nextUnlabeled();
}
async function saveEx(){
  const r=rows[idx], sp=document.getElementById('split').value, rv=rev();
  const obj=JSON.parse(document.getElementById('gtjson').value);
  await fetch(`/api/extraction?split=${sp}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jd_id:r.jd_id,cv_file:r.cv_file,reviewer:rv,expected:obj})});
  r.expected=obj; r.reviewer=rv; r.source='human'; document.getElementById('msg').textContent='Đã lưu!'; nextUnlabeled();
}
loadAll();
</script></body></html>"""


def main():
    uvicorn.run(app, host="127.0.0.1", port=8765)


if __name__ == "__main__":
    main()
