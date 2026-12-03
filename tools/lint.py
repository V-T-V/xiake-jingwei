# -*- coding: utf-8 -*-
"""霞客经纬 · lint（确定性检查，失败即红）
用法: python tools/lint.py
类别（承方舆/水道经纬 lint 哲学——文字指令与 lint 冲突时 lint 是对的）：
  1  版本一致性   index/sw/js/3d 的 ?v= 全等于 sw.js VERSION
  2  资源存在性   index.html 引用的 script/css 存在；sw SHELL_FILES 全部存在
  3  数据哨兵     游程=52（gx22+kr21+ws9 三源）· 日条≥900 · 锚定≥450 · 覆盖≥50%
                 原文 40-50 万字 · 地名表≥350 · 可信里程≥20000km · stats 同口径
  4  禁用模式     map.fire("click") / innerHTML.indexOf 验证 / window._ftw / git mv -q / || true
  5  Worker 纯净  ftworker.js 不引用 document/window
  6  深链一致     app.js 深链语法（#trip=/#t=/#m=）
  7  manifest     icons 存在
  8  游线连续性   跳段 ≤ 4（现基线 2：闽游后回杭州、粤西二真仙岩折返）
  9  3D 页        3d.html 存在 + index 底栏入口
 10  论文哨兵     ANALYSIS.md 改动而 PDF 未重排即红（学 HHH check_docs_sync，60s 容差）
 11  互查桥       data/xref_fy.js 存在 · 锚数=trips 锚定 · 匹配+无对应=总 · 深链 ../HHH/ 前缀
 12  导出口径     docs/export 三格式齐 · 行数=锚定 · 首行=首锚（与前端同口径防漂移）
 13  水经桥       data/xref_sjz.js 存在 · 水道计数自洽 · 深链 ../SDJW/#r= 前缀 · 对读 ≥2 对
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails, checks = [], 0


def ok(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    # ── 1 版本一致性 ──
    sw = read("sw.js")
    mver = re.search(r'VERSION = "v(\d+)"', sw)
    ok(mver, "sw.js 缺 VERSION 常量")
    ok(re.search(r'^V = .*sw\.js.*VERSION = "v', open(os.path.join(ROOT, "tools", "offline_check.py"), encoding="utf-8").read(), re.M),
       "offline_check.V 须从 sw.js VERSION 读取（不手写——教训 13：bump 漏改即离线断供）")
    ver = mver.group(1) if mver else ""
    files = ["index.html", "sw.js", "3d.html"] + \
            ["js/" + x for x in os.listdir(os.path.join(ROOT, "js")) if x.endswith(".js")]
    for f in files:
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        for bad in set(re.findall(r"\?v=(\d+)", t)):
            ok(bad == ver, f"{f} 含过期版本 ?v={bad}（当前 v{ver}）——版本 bump 用脚本全站替换")

    # ── 2 资源存在性 ──
    idx = read("index.html")
    for src in re.findall(r'(?:src|href)="([^"#?]+)(?:\?[^"]*)?"', idx):
        if src.startswith(("http", "data:")):
            continue
        ok(os.path.exists(os.path.join(ROOT, src)), f"index.html 引用缺失: {src}")
    for m2 in re.finditer(r'"(\./[^"]+?)(?:\?[^"]*)?"', sw):
        rel = m2.group(1)[2:]
        ok(os.path.exists(os.path.join(ROOT, rel)), f"sw SHELL_FILES 缺失: {rel}")

    # ── 3 数据哨兵 ──
    trips = json.load(open(os.path.join(ROOT, "data/intermediate/trips.json"), encoding="utf-8"))
    m = trips["meta"]
    ok(m["pieces"] == 52, f"游程 {m['pieces']} ≠ 52（gx22+kr21+ws9 三源）")
    ok(m["days"] >= 900, f"日条 {m['days']} < 900")
    ok(m["anchored"] >= 450, f"锚定 {m['anchored']} < 450")
    ok(m["coverage"] >= 50, f"锚覆盖率 {m['coverage']}% < 50%")
    ok(400000 <= m["charsOrig"] <= 500000, f"原文字数 {m['charsOrig']} 越界 40-50 万")
    ok(m["gazetteer"] >= 350, f"地名表 {m['gazetteer']} < 350")
    ok(m["kmTotal"] >= 20000, f"可信里程 {m['kmTotal']} < 20000 km")
    # 三源构成：gx 22 + kr 21 + ws 9
    n_gx = sum(1 for t in trips["trips"] if t.get("source", "gx") == "gx")
    n_kr = sum(1 for t in trips["trips"] if t.get("source") == "kr")
    n_ws = sum(1 for t in trips["trips"] if t.get("source") == "ws")
    ok(n_gx == 22 and n_kr == 21 and n_ws == 9,
       f"三源构成 gx{n_gx}+kr{n_kr}+ws{n_ws} ≠ 22+21+9")
    ok(all(("source" in t) for t in trips["trips"]), "trips 缺 source 字段（三源口径）——重跑 build_trip_data.py")
    ok(m["confQu"] + m["confTui"] == m["anchored"], "置信计数与锚定数不一致")
    # stats.js 同口径
    sj = read("data/stats.js")
    mm = re.search(r'"charsOrig":(\d+)', sj)
    ok(mm and int(mm.group(1)) == m["charsOrig"], "stats.js 与 trips.json 字数口径不一致——重跑 build_stats.py")
    ok('"kmTotal":%d' % m["kmTotal"] in sj, "stats.js 里程口径不一致——重跑 build_stats.py")
    # 阅读层/检索层文件齐（52 篇）
    for i in range(52):
        ok(os.path.exists(os.path.join(ROOT, f"data/read/{i:03d}.js")), f"data/read/{i:03d}.js 缺失")
        ok(os.path.exists(os.path.join(ROOT, f"data/text/p{i + 1:02d}.js")), f"data/text/p{i + 1:02d}.js 缺失")

    # ── 4 折线连续性（跳段基线） ──
    jumps = sum(1 for t in trips["trips"] for dd in t["days"] if dd["jump"])
    ok(jumps <= 4, f"跳段 {jumps} > 基线 4")

    # ── 5 禁用模式 ──
    banned = [
        (r'map\.fire\(\s*["\']click', "map.fire(click) 委托分发不可靠——用 canvas.dispatchEvent"),
        (r'innerHTML\.indexOf\(', "innerHTML.indexOf 验证会因 & 序列化失效——用 textContent"),
        (r'window\._ft', "闭包 let 量不在 window 上——用存取函数"),
        (r'git mv -q', "git mv 无 -q flag"),
        (r'\|\|\s*true', "|| true 兜底吞错（教训 20）"),
    ]
    jss = ["js/" + x for x in os.listdir(os.path.join(ROOT, "js")) if x.endswith(".js")]
    for f in jss:
        t = open(f if os.path.isabs(f) else os.path.join(ROOT, f), encoding="utf-8").read()
        for pat, why in banned:
            ok(not re.search(pat, t), f"{f} 触禁：{why}")

    # ── 6 Worker 纯净 ──
    w = read("js/ftworker.js")
    ok("document" not in w and "window" not in w, "ftworker.js 引用 DOM（Worker 无 DOM）")

    # ── 7 深链一致 ──
    app = read("js/app.js")
    for frag in ["#trip=", "#t=", "#m="]:
        ok(frag in app or frag.replace("#", "") in app, f"app.js 深链语法缺 {frag}")

    # ── 8 manifest ──
    mani = read("manifest.json")
    for icon in re.findall(r'"src":\s*"(icons/[^"]+)"', mani):
        ok(os.path.exists(os.path.join(ROOT, icon)), f"manifest 引用图标缺失: {icon}")

    # ── 9 3D 页存在与版本（index 底栏入口） ──
    ok(os.path.exists(os.path.join(ROOT, "3d.html")), "3d.html 缺失（index 底栏形胜入口指向它）")
    ok("tdlink" in idx, "index.html 缺 3D 入口（#tdlink）")

    # ── 10 论文哨兵：ANALYSIS.md 改动必须重排 PDF（学 HHH check_docs_sync） ──
    pdf = os.path.join(ROOT, "docs", "霞客经纬-论文.pdf")
    ok(os.path.exists(pdf), "docs/霞客经纬-论文.pdf 缺失——重跑 tools/build_paper_pdf.py")
    if os.path.exists(pdf):
        mt = os.path.getmtime(os.path.join(ROOT, "docs", "ANALYSIS.md"))
        pt = os.path.getmtime(pdf)
        ok(mt <= pt + 60, "文档失同步：ANALYSIS.md 新于论文 PDF——重跑 tools/build_paper_pdf.py")

    # ── 11 互查桥：data/xref_fy.js 与 trips.json 同口径 ──
    xf = os.path.join(ROOT, "data", "xref_fy.js")
    ok(os.path.exists(xf), "data/xref_fy.js 缺失——重跑 tools/build_xref_fy.py")
    if os.path.exists(xf):
        xraw = read("data/xref_fy.js")
        xm = re.search(r"window\.XXK_FYXREF = (\{.*\});", xraw, re.S)
        ok(xm, "xref_fy.js 无 XXK_FYXREF 载体")
        if xm:
            import json as _j
            X = _j.loads(xm.group(1))
            ok(X["total"] == m["anchored"], f"互查桥锚数 {X['total']} ≠ 锚定 {m['anchored']}——重跑 build_xref_fy.py")
            ok(X["matched"] + X["unmatched"] == X["total"], "互查桥 匹配+无对应 ≠ 总数")
            ok(X["matched"] >= X["total"] * 0.4, f"互查桥匹配率 {X['matched']}/{X['total']} < 40%——匹配法退化？")
            nsum = sum(t["matched"] + t["unmatched"] for t in X["byTrip"])
            ok(nsum == X["total"], f"互查桥分组计数和 {nsum} ≠ {X['total']}")
            hrefs = [e["href"] for t in X["byTrip"] for e in t["examples"]]
            ok(hrefs and all(h.startswith("../HHH/#mode=") for h in hrefs),
               "互查桥深链须为 ../HHH/#mode= 前缀（父目录同根服务约定）")

    # ── 13 水经桥：data/xref_sjz.js 与 SDJW 水道谱同口径 ──
    sjzf = os.path.join(ROOT, "data", "xref_sjz.js")
    ok(os.path.exists(sjzf), "data/xref_sjz.js 缺失——重跑 tools/build_xref_sjz.py")
    if os.path.exists(sjzf):
        sraw = read("data/xref_sjz.js")
        sm = re.search(r"window\.XXK_SJZ = (\{.*\});", sraw, re.S)
        ok(sm, "xref_sjz.js 无 XXK_SJZ 载体")
        if sm:
            import json as _j3
            S = _j3.loads(sm.group(1))
            ok(S["totals"]["watersMatched"] == len(S["waters"]), "水经桥 水道数与 totals 不一致")
            ok(S["totals"]["waterMentions"] == sum(w["n"] for w in S["waters"]),
               "水经桥 提及数与分项和不一致——重跑 build_xref_sjz.py")
            ok(S["totals"]["pairs"] >= 2 and len(S["feature"]["pairs"]) == S["totals"]["pairs"],
               "水经桥对读特辑 < 2 对（岷山/禹贡/导江三题须在）")
            hrefs = [w["href"] for w in S["waters"]] + [e["href"] for b in S["byTrip"] for e in b["hits"]]
            ok(hrefs and all(h.startswith("../SDJW/#r=") for h in hrefs),
               "水经桥深链须为 ../SDJW/#r= 前缀（父目录同根服务约定）")
            ok(len(S["byTrip"]) == m["pieces"], "水经桥按篇分组数 ≠ 篇数")
            ok(len(S["excluded"]) >= 8, "水经桥消歧排除清单缺失（泛称/人名假阳须在案）")

    # ── 12 导出口径：docs/export 与 trips.json 同口径（防前端/脚本漂移） ──
    ex = os.path.join(ROOT, "docs", "export")
    for f in ["霞客经纬-古今对照.csv", "霞客经纬-古今对照.kml", "霞客经纬-古今对照.geojson"]:
        ok(os.path.exists(os.path.join(ex, f)), f"docs/export/{f} 缺失——重跑 tools/export_data.py")
    csv_p = os.path.join(ex, "霞客经纬-古今对照.csv")
    if os.path.exists(csv_p):
        blob = open(csv_p, "rb").read()
        ok(blob[:3] == b"\xef\xbb\xbf", "导出 CSV 缺 BOM（Excel 直开会乱码）")
        lines = blob.decode("utf-8-sig").strip().splitlines()
        ok(len(lines) == m["anchored"] + 2, f"CSV 行数 {len(lines) - 2} ≠ 锚定 {m['anchored']}——重跑 export_data.py")
        first_anchor = next(d["anchor"]["name"] for t in trips["trips"] for d in t["days"] if d["anchor"])
        ok(lines[1].startswith(first_anchor + ","), "CSV 首行 ≠ 首锚（导出口径漂移）")
    kml_p = os.path.join(ex, "霞客经纬-古今对照.kml")
    if os.path.exists(kml_p):
        ok(open(kml_p, encoding="utf-8").read().count("<Placemark>") == m["anchored"],
           "KML Placemark 数 ≠ 锚定数")
    gj_p = os.path.join(ex, "霞客经纬-古今对照.geojson")
    if os.path.exists(gj_p):
        import json as _j2
        g = _j2.load(open(gj_p, encoding="utf-8"))
        ok(len(g["features"]) == m["anchored"], "GeoJSON features 数 ≠ 锚定数")
        ok(all(f["properties"].get("src") == "derived" for f in g["features"][:5]),
           "GeoJSON 未注明示意坐标 src=derived")

    # ── 报告 ──
    print(f"lint：{checks} 项检查")
    if fails:
        print(f"✗ {len(fails)} 项失败：")
        for f in fails:
            print("  -", f)
        sys.exit(1)
    print("✓ 全绿")


if __name__ == "__main__":
    main()
