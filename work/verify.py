"""团花双语抽查判定（只读核对，不发起新检索）。"""
import json
import sqlite3
import sys

DB = "/workspace/work/audit.sqlite3"
EVID = "/workspace/work/evidence"

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row

# 线上唯一在用版本
live = con.execute("SELECT generation FROM live").fetchone()[0]
print(f"线上 generation = {live}")

# 该代发布快照里每个可借(teaching)扇样的指定底图
designated = {}
for r in con.execute("SELECT document_id, body FROM release_documents WHERE generation=?", (live,)):
    b = json.loads(r["body"])
    if b.get("status") == "teaching":
        designated[r["document_id"]] = b["image"]
print("指定底图（teaching 范围）:", designated)

results = []
for lang, path in (("中文 团花", f"{EVID}/final-zh-tuanhua.json"),
                   ("英文 round floral", f"{EVID}/final-en-roundfloral.json")):
    d = json.load(open(path))
    same_version = (d["generation"] == live and d["snapshot"] ==
                    con.execute("SELECT checksum FROM releases WHERE generation=?", (live,)).fetchone()[0])
    top3 = d["items"][:3]
    # 前三张里每张都必须是可借扇样，且底图等于该代指定底图
    base_ok = all(it["reference_image_id"] == designated.get(it["id"]) for it in top3) and len(top3) >= 1
    restricted_leak = any(it["id"] == "FS-140" for it in top3)
    verdict = same_version and base_ok and not restricted_leak
    results.append(verdict)
    print(f"\n[{lang}] generation={d['generation']} revision={d['revision']} 同版={same_version}")
    print("  前三张:", [(it["id"], it["reference_image_id"]) for it in top3])
    print(f"  底图全部为指定底图={base_ok}  restricted 泄露={restricted_leak}  => {'过' if verdict else '不过'}")

print("\n抽查结论：团花", "通过（保留，不换）" if all(results) else "不通过（应撤换）")

# 流水：只做元数据核对，不计入抽查
row = con.execute("SELECT sequence, body FROM documents WHERE id='FS-130'").fetchone()
body = json.loads(row["body"])
print(f"\n流水 FS-130（未抽查）：当前 sequence={row['sequence']}，底图={body['image']}（换底图已随第2代发布生效）")
