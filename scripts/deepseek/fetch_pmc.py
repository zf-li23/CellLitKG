"""获取 PMC 开放获取全文，只保留金标准抽取需要的章节（PLAN.md 4.2）。

步骤
1. PMID → PMCID：NCBI PMC ID Converter（每批 200 个）。
2. 全文 XML：Europe PMC REST `/{PMCID}/fullTextXML`（只对开放获取论文可用）。
3. 解析 JATS XML，保留：标题、摘要、Methods / Materials and methods、Data / Code availability、
   所有表格（标题 + 单元格文本）、Results 里提到的 benchmark/compare 段落；其余正文丢弃，控制 token。

输出
  data/fulltext/xml/{pmid}.xml                  原始 XML（缓存）
  data/fulltext/text/{pmid}.txt                 截取后的纯文本
  --out 指定的 JSONL：在输入记录上加 pmcid、fulltext_status、fulltext_path、fulltext_chars

用法：python scripts/deepseek/fetch_pmc.py --input <jsonl，含 pmid> --out annotations/gold/fulltext_input.jsonl
      [--order-by gold_priority --silver annotations/silver/silver_v1.jsonl] [--limit 40]
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import requests
from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
XML_DIR = ROOT / "data" / "fulltext" / "xml"
TXT_DIR = ROOT / "data" / "fulltext" / "text"
IDCONV = "https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
NCBI_EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
UA = {"User-Agent": "CellLitKG-research-script/0.1"}
KEEP_SEC = re.compile(r"method|material|data avail|code avail|availability|software|experimental procedures|"
                      r"star\s*\+?\s*methods|online methods|resource", re.I)
RESULT_CUE = re.compile(r"benchmark|compar|outperform|baseline|state-of-the-art|accuracy|ARI|F1", re.I)


def pmid_to_pmcid(pmids: list[str]) -> dict[str, str]:
    out = {}
    for i in range(0, len(pmids), 200):
        ids = pmids[i:i + 200]
        for attempt in range(4):
            try:
                r = requests.get(IDCONV, params={"ids": ",".join(ids), "format": "json", "tool": "CellLitKG"},
                                 headers=UA, timeout=60)
                r.raise_for_status()
                for rec in r.json().get("records", []):
                    if rec.get("pmcid"):
                        out[str(rec["pmid"])] = rec["pmcid"]
                break
            except Exception as e:
                print(f"  idconv 失败（第 {attempt + 1} 次）：{e}")
                time.sleep(2 ** attempt)
        time.sleep(0.4)
    return out


def fetch_xml(pmid: str, pmcid: str) -> bytes | None:
    """先查 NCBI PMC efetch（稳定、快），没有正文再查 Europe PMC。两个来源都没有正文时缓存为空文件。"""
    f = XML_DIR / f"{pmid}.xml"
    if f.exists():
        return f.read_bytes() or None
    XML_DIR.mkdir(parents=True, exist_ok=True)
    transient = False
    try:
        r = requests.get(NCBI_EFETCH, params={"db": "pmc", "id": pmcid.replace("PMC", ""), "retmode": "xml"},
                         headers=UA, timeout=60)
        r.raise_for_status()
        time.sleep(0.4)
        if b"<body" in r.content:
            f.write_bytes(r.content)
            return r.content
    except Exception as e:
        print(f"  NCBI efetch 失败（{pmcid}）：{e}")
        transient = True
    try:
        r = requests.get(EPMC.format(pmcid=pmcid), headers=UA, timeout=30)
        if r.status_code == 200 and b"<body" in r.content:
            f.write_bytes(r.content)
            return r.content
        if r.status_code >= 500:
            transient = True
    except Exception as e:
        print(f"  Europe PMC 失败（{pmcid}）：{e}")
        transient = True
    if not transient:
        f.write_bytes(b"")  # 确认没有开放获取正文
    return None


def text_of(el) -> str:
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip()


def extract_sections(xml: bytes) -> str:
    root = etree.fromstring(xml)
    parts = []
    t = root.find(".//article-meta//article-title")
    if t is not None:
        parts.append("# " + text_of(t))
    for ab in root.findall(".//article-meta/abstract"):
        parts.append("## Abstract\n" + text_of(ab))
    body = root.find(".//body")
    kept_ids = set()
    if body is not None:
        for sec in body.iter("sec"):
            title_el = sec.find("title")
            title = text_of(title_el) if title_el is not None else ""
            if KEEP_SEC.search(title) or KEEP_SEC.search(sec.get("sec-type", "")):
                # 祖先已经保留时跳过，避免重复
                if any(id(a) in kept_ids for a in sec.iterancestors("sec")):
                    continue
                kept_ids.add(id(sec))
                parts.append(f"## {title}\n" + "\n".join(text_of(p) for p in sec.iter("p")))
        # Results 中和比较、benchmark 相关的段落
        cue_paras = [text_of(p) for p in body.iter("p") if RESULT_CUE.search(text_of(p))
                     and not any(id(a) in kept_ids for a in p.iterancestors("sec"))]
        if cue_paras:
            parts.append("## Results (comparison-related paragraphs)\n" + "\n".join(cue_paras[:30]))
    # 后置部分的数据可用性声明、表格
    for sec in root.findall(".//back//sec") + root.findall(".//back//notes"):
        title_el = sec.find("title")
        title = text_of(title_el) if title_el is not None else ""
        if KEEP_SEC.search(title):
            parts.append(f"## {title}\n" + text_of(sec))
    for tw in root.iter("table-wrap"):
        cap = tw.find(".//caption")
        rows = []
        for tr in tw.iter("tr"):
            rows.append(" | ".join(text_of(c) for c in tr if c.tag in ("td", "th")))
        parts.append("## Table: " + (text_of(cap) if cap is not None else "") + "\n" + "\n".join(rows[:60]))
    return "\n\n".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--silver", help="银标准 JSONL；给了的话按 gold_priority 排序（schema §7 的同分规则）")
    ap.add_argument("--limit", type=int, default=None, help="最多获取多少篇有全文的论文")
    args = ap.parse_args()

    items = [json.loads(l) for l in open(args.input) if l.strip()]
    if args.silver:
        gp = {}
        for l in open(args.silver):
            if l.strip():
                r = json.loads(l)
                d = r.get("gold_priority_detail") or {}
                gp[r["pmid"]] = (-(r.get("gold_priority") or 0), -len(d.get("expected_fulltext") or []),
                                 r.get("pub_year") or 9999)
        items = [x for x in items if x["pmid"] in gp]
        items.sort(key=lambda x: gp[x["pmid"]])
    pmc = pmid_to_pmcid([x["pmid"] for x in items])
    print(f"输入 {len(items)} 篇，有 PMCID 的 {len(pmc)} 篇")

    TXT_DIR.mkdir(parents=True, exist_ok=True)
    out, n_text = [], 0
    for x in items:
        rec = dict(x)
        rec["pmcid"] = pmc.get(x["pmid"])
        if args.limit and n_text >= args.limit:
            rec["fulltext_status"] = "skipped_limit"
        elif not rec["pmcid"]:
            rec["fulltext_status"] = "no_pmcid"
        else:
            xml = fetch_xml(x["pmid"], rec["pmcid"])
            if not xml:
                rec["fulltext_status"] = "not_open_access"
            else:
                try:
                    txt = extract_sections(xml)
                except etree.XMLSyntaxError:
                    txt = ""
                if len(txt) < 1500:
                    rec["fulltext_status"] = "too_short"
                else:
                    p = TXT_DIR / f"{x['pmid']}.txt"
                    p.write_text(txt)
                    rec.update(fulltext_status="ok", fulltext_path=str(p), fulltext_chars=len(txt))
                    n_text += 1
        out.append(rec)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    st = Counter(r["fulltext_status"] for r in out)
    chars = [r["fulltext_chars"] for r in out if r.get("fulltext_chars")]
    print(f"全文状态：{dict(st)}；平均 {sum(chars) / max(1, len(chars)):.0f} 字符（约 {sum(chars) / max(1, len(chars)) / 4:.0f} token）")


if __name__ == "__main__":
    main()
