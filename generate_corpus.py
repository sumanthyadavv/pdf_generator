"""Seeded, selectable-text PageIQ test corpus generator."""
from __future__ import annotations
import argparse, csv, hashlib, json, random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
import yaml
from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / "output"
PAGE_W, PAGE_H = letter
NAMES = [("Avery", "Quinn"), ("Jordan", "Patel"), ("Morgan", "Rivera"), ("Casey", "Okafor"), ("Riley", "Chen"), ("Taylor", "Hassan")]
STREETS = ["17 Lantern Way", "208 Maple Row", "44 Harbor Avenue", "91 Juniper Lane"]
LENGTHS, LENGTH_WEIGHTS = list(range(1, 11)), [22, 16, 13, 11, 9, 8, 6, 5, 5, 5]

def load_taxonomy(path):
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")); result = []
    for family in raw["families"]:
        for typ in family["types"]:
            words = [str(k["text"] if isinstance(k, dict) else k) for k in typ["keywords"]]
            codes = [p["pattern"] for k in typ["keywords"] if isinstance(k, dict) for p in k.get("form_code_patterns", [])]
            result.append((family["name"], typ["name"], words, codes))
    return result

def document_text(family, typ, keywords, codes, member, member_id, page, total, rng):
    """All strings are drawn directly into the PDF: they stay selectable."""
    dt = date(2024, 1, 1) + timedelta(days=rng.randrange(900))
    dates = [dt.isoformat(), dt.strftime("%m/%d/%Y"), dt.strftime("%B %d, %Y")]
    code = codes[0] if codes else f"FPF {100 + rng.randrange(800)}"
    notes = ["Member requested review of the enclosed information.", "Supporting records were received and indexed for processing.", "Please retain this page with the member case file.", "The information below is synthetic test data only."]
    return ["FICTIONAL CIVIC BENEFITS ARCHIVE", typ.upper(), f"Family: {family}", f"Page {page} of {total}", f"Document Date: {rng.choice(dates)}", f"Rev. {rng.randrange(1,10)}/{rng.randrange(20,27)}", f"Member Name: {member[0]} {member[1]}", f"Member ID: SYN-{member_id:07d}", f"Form Code: {code}", "Classification phrases: " + " | ".join(keywords[:3]), f"Address: {rng.choice(STREETS)}, Exampleton, EX {rng.randrange(10000,99999)}", *rng.sample(notes, k=3), f"Reference narrative {member_id}-{page}-{rng.randrange(100000,999999)}.", "Signature: ______________________________", "Sign here after reviewing this document."]

def draw_page(pdf, lines, page_num, blob_no):
    pdf.setTitle("PageIQ synthetic selectable-text corpus")
    pdf.setFont("Helvetica-Bold", 9); pdf.drawString(48, PAGE_H - 35, f"PageIQ test corpus — Blob {blob_no:02d}")
    pdf.line(48, PAGE_H - 41, PAGE_W - 48, PAGE_H - 41); y = PAGE_H - 72
    for i, line in enumerate(lines):
        pdf.setFont("Helvetica-Bold" if i == 1 else "Helvetica", 11 if i == 1 else 9.5); pdf.drawString(54, y, line); y -= 28 if i == 1 else 20
    pdf.line(48, 43, PAGE_W - 48, 43); pdf.setFont("Helvetica", 8); pdf.drawRightString(PAGE_W - 48, 28, f"Blob page {page_num}"); pdf.showPage()

def make_ground_truth(out):
    labels = {(r["blob"], r["page_number"]): r for r in csv.DictReader((out / "manifest.csv").open(encoding="utf-8"))}
    with (out / "ground_truth.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["page_id", "true_type", "true_family"])
        for pdf in sorted((out / "blobs").glob("*.pdf")):
            digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
            for n in range(1, len(PdfReader(str(pdf)).pages) + 1):
                row = labels[(pdf.name, str(n))]; w.writerow([f"{digest}#p{n}", row["true_type"], row["true_family"]])

def generate(out, taxonomy_path, blobs, pages_per_blob, seed):
    rng, types = random.Random(seed), load_taxonomy(taxonomy_path); out.mkdir(parents=True, exist_ok=True); (out / "blobs").mkdir(exist_ok=True)
    rows, answers, type_counts, family_counts, lengths = [], [], Counter(), Counter(), Counter()
    for blob_no in range(1, blobs + 1):
        name = f"blob_{blob_no:02d}.pdf"; pdf = Canvas(str(out / "blobs" / name), pagesize=letter); page_no = doc_seq = 0
        while page_no < pages_per_blob:
            candidates = [n for n in LENGTHS if n <= pages_per_blob - page_no]; total = rng.choices(candidates, LENGTH_WEIGHTS[:len(candidates)])[0]; doc_seq += 1; lengths[total] += 1
            family, typ, keywords, codes = types[(doc_seq - 1 + blob_no * 7) % len(types)]; member = rng.choice(NAMES); member_id = blob_no * 100000 + doc_seq; uid = f"B{blob_no:02d}-D{doc_seq:04d}"; type_counts[typ] += total; family_counts[family] += total
            for doc_page in range(1, total + 1):
                page_no += 1; lines = document_text(family, typ, keywords, codes, member, member_id, doc_page, total, rng); draw_page(pdf, lines, page_no, blob_no)
                rows.append([name,page_no,uid,doc_seq,doc_page,total,family,typ,"printed","native_vector","n/a",.9,typ,"",0,"auto_file","",""," | ".join(keywords[:3]),codes[0] if codes else "","title+marker",f"Page {doc_page} of {total}","clean_auto_file","selectable native text"]); answers.append([name,page_no,typ,doc_seq,doc_page,int(doc_page == 1)])
        pdf.save()
    headers = "blob page_number doc_uid doc_seq_in_blob page_of_document doc_page_count true_family true_type modality scan_type legibility_tier predicted_confidence predicted_top_type predicted_runner_up predicted_runner_up_conf expected_route expected_exception_class expected_boundary_reason keywords_present form_code_present layout_signal page_marker intended_outcome notes".split()
    with (out / "manifest.csv").open("w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([headers, *rows])
    with (out / "answer_key.csv").open("w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["blob","page_number","true_doctype","document_sequence_in_blob","page_of_document","is_first_page_of_document"], *answers])
    report = {"seed":seed,"blobs":blobs,"pages":len(rows),"documents":len({r[2] for r in rows}),"selectable_text":True,"modality":{"printed":len(rows)},"document_lengths":dict(sorted(lengths.items())),"families":dict(family_counts),"types":dict(type_counts)}
    (out / "corpus_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8"); (out / "corpus_report.md").write_text("# Corpus report\n\nAll generated document content is native, selectable PDF text.\n\n" + "\n".join(f"- {k}: {v}" for k,v in report.items() if k not in ("families","types")), encoding="utf-8"); make_ground_truth(out); return report

def verify(out):
    if not (out / "manifest.csv").exists() or not (out / "blobs").exists():
        raise SystemExit(f"VERIFY FAILED: no generated corpus found in {out}. Run without --verify first.")
    rows = list(csv.DictReader((out / "manifest.csv").open(encoding="utf-8"))); by_page = {(r["blob"], int(r["page_number"])): r for r in rows}; failures = []
    for pdf in sorted((out / "blobs").glob("*.pdf")):
        reader = PdfReader(str(pdf))
        if len(reader.pages) != sum(r["blob"] == pdf.name for r in rows): failures.append(f"page count {pdf.name}")
        for n, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""; row = by_page[(pdf.name, n)]
            if len(text.strip()) < 20 or row["page_marker"] not in text: failures.append(f"text/marker {pdf.name} p{n}")
    if failures: raise SystemExit("VERIFY FAILED: " + "; ".join(failures[:10]))
    print(f"VERIFY PASS: {len(rows)} pages contain extractable text and consistent page markers.")

def main():
    p = argparse.ArgumentParser(); p.add_argument("--out", type=Path, default=DEFAULT_OUT); p.add_argument("--taxonomy", type=Path, default=ROOT / "config" / "taxonomy.yaml"); p.add_argument("--blobs", type=int, default=10); p.add_argument("--pages-per-blob", type=int, default=1000); p.add_argument("--seed", type=int, default=20260817); p.add_argument("--verify", action="store_true"); a = p.parse_args()
    if a.verify:
        verify(a.out)
    else:
        print(json.dumps(generate(a.out,a.taxonomy,a.blobs,a.pages_per_blob,a.seed),indent=2))
if __name__ == "__main__": main()
