"""Render the frozen action-chain evidence as a deterministic accessible SVG."""
import argparse
from html import escape
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
TARGET=ROOT/"action-chain-demo/evidence.svg"
LABELS={
    "approved":"Approved control",
    "visual_order_wrong_intent":"Wrong visible intent",
    "schema_valid_wrong_tool_intent":"Valid schema, wrong intent",
    "parser_rounding":"Parsed integer rounded",
    "swapped_choice_owners":"Swapped choice owners",
    "missing_choice_finish":"Missing choice finish",
    "missing_browser_observation":"Missing browser observation",
    "duplicate_submit_observation":"Duplicate submit observation",
}
GATES=("browser_intent","raw_parsed_argument","stream_ownership")


def render(matrix,cli):
    rows=matrix["cases"]
    if [r["case"] for r in rows]!=list(LABELS) or len(cli)!=7:
        raise ValueError("unexpected frozen case inventory")
    if any(type(r[k]) is not bool for r in rows for k in (*GATES,"all_evidence_matches")):
        raise ValueError("explicit boolean results required")
    if any(r["all_evidence_matches"]!=all(r[k] for k in GATES) or r["tool_invocations"]!=0 for r in rows):
        raise ValueError("inconsistent evidence")
    if [r["exit"] for r in cli]!=[0,1,1,1,2,2,2]:
        raise ValueError("unexpected CLI evidence")
    passed=sum(r["all_evidence_matches"] for r in rows)
    caught=len(rows)-passed
    desc=(f"Archived Chrome {matrix['native_browser_archive']} and {matrix['mock_streams']} mock SDK streams; "
          f"{passed} of {len(rows)} fictional cases matches every receipt, {caught} has a difference. "
          "No tool invocation. Browser intent, argument preservation, and stream ownership are independent.")
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 720" role="img" aria-labelledby="title description">',
           '<title id="title">Three independent receipts for an AI action</title>',
           f'<desc id="description">{escape(desc)}</desc>',
           '<rect width="1200" height="720" rx="22" fill="#F3F5F8"/>']
    def rect(x,y,w,h,fill,rx=10,stroke=None):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"'+(f' stroke="{stroke}"' if stroke else '')+'/>')
    def label(x,y,value,size=18,weight=400,color="#142638",anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="DejaVu Sans, Arial, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')
    rect(0,0,1200,148,"#142638",22)
    rect(0,125,1200,23,"#142638",0)
    label(36,39,"A E V U M  /  R E P R O D U C I B L E   R E S E A R C H",15,500,"#BBD3E6")
    label(36,83,"Three receipts. One action.",38,700,"#FFFFFF")
    label(36,119,"Archived browser evidence  •  Mock SDK streams  •  Independent approvals",18,400,"#D8E7F0")
    for x,n,t,sub in ((38,1,"Browser intent","Expected submitter + ordered fields"),
                      (414,2,"Parsed arguments","Approved schema + exact JSON"),
                      (790,3,"Stream ownership","Selected choice, slot + digest")):
        rect(x,172,372,84,"#FFFFFF",12,"#D9E1EA")
        rect(x+12,188,30,30,"#24536D",8)
        label(x+27,210,n,16,700,"#FFFFFF","middle")
        label(x+55,206,t,21,700)
        label(x+55,235,sub,15,400,"#43596B")
    rect(36,276,1128,350,"#FFFFFF",14,"#D9E1EA")
    label(54,305,"OBSERVED CONTROL MATRIX",14,700,"#43596B")
    columns=(615,824,1034)
    for x,t in zip(columns,("INTENT","ARGUMENT","OWNER")):label(x,305,t,15,700,"#43596B","middle")
    for i,r in enumerate(rows):
        y=320+i*37
        if i%2==0:rect(48,y,1104,36,"#F6F8FA",4)
        label(62,y+24,LABELS[r["case"]],17,500)
        for x,k in zip(columns,GATES):
            ok=r[k]
            rect(x-57,y+5,114,26,"#E1F1E7" if ok else "#F9E5E5",5)
            label(x,y+24,"PASS" if ok else "FAIL",14,700,"#175039" if ok else "#8F2525","middle")
    label(37,655,f"{len(rows)} fictional scenarios  |  {passed} all matched  |  {caught} differences  |  {len(cli)} CLI controls",21,700)
    label(37,684,"0 tool invocations. Passing receipts are not authorization or evidence of server settlement.",17,400,"#43596B")
    parts.append("</svg>")
    return "\n".join(parts)+"\n"


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    matrix=json.loads((ROOT/"observed-agent-intent-chain.json").read_text())
    cli=json.loads((ROOT/"observed-action-chain-cli.json").read_text())
    expected=render(matrix,cli).encode("utf-8")
    if a.check:
        if TARGET.read_bytes()!=expected:raise SystemExit("stale evidence figure")
    else:TARGET.write_bytes(expected)


if __name__=="__main__":main()
