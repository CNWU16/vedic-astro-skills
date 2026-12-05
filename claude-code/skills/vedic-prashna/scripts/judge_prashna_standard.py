#!/usr/bin/env python3
"""judge_prashna_standard.py — 即时盘标准层证据单（读取象单，出成事账、星况、能力层、行动链、限定语）

分工（2026-10-29 重建；2026-12-04 判档改由模型权衡）：模型按 question-decomposition.md 写取象单 prashna_plan.json；
本脚本读盘面事实与取象单，把每条规则读出来、把能算的都算好，写 prashna_evidence.json 与 prashna_evidence.md；
模型再按 judgment-rubric.md §2 权衡定档，写 prashna_verdict.md，然后写判读单。证据单不出档、不给分数。
规则只在 prashna_rules.py 实现一份；本脚本不读问题原文，不读其他 prashna 目录。

证据只按所给的提问时刻与地点算（产品取消息到达服务器的时刻）。另在前后各取一盘（只给城市名 ±60 秒，
精确经纬度 ±30 秒），本题账本随之改变的只在核对区"输入提示"记一行，不改档，不进给用户看的部分。

用法:
    python judge_prashna_standard.py \\
        --datetime "2026-10-28 15:24:00.696168" --lat 30.27 --lon 120.15 --tz "Asia/Shanghai" \\
        --plan prashna_20261028_152400_private-meeting/prashna_plan.json \\
        --out-dir prashna_20261028_152400_private-meeting
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CALC = _HERE.parent.parent / "vedic-calculator" / "scripts"
if str(_CALC) not in sys.path:
    sys.path.insert(0, str(_CALC))

from prashna_rules import DIRECTION_TEXT, Plan, judge  # noqa: E402
from prashna_time import SIGNS, calculate_prashna_chart, format_wall_time, parse_local_datetime, shift_seconds  # noqa: E402

WINDOW = {"city": 60, "exact": 30}
REFERENCE = ("sum", "tier", "strength", "branches")  # 对照档（prashna_rules._tier），不进证据单


def charts(dt, lat, lon, tz, location, arudha=None):
    with contextlib.redirect_stdout(io.StringIO()):
        base = calculate_prashna_chart(dt, lat, lon, tz, arudha)
        w = WINDOW[location]
        variants = [(f"−{w} 秒", calculate_prashna_chart(shift_seconds(dt, -w), lat, lon, tz, arudha)),
                    (f"+{w} 秒", calculate_prashna_chart(shift_seconds(dt, w), lat, lon, tz, arudha))]
    return base, variants


def evidence(v):
    """证据单 json：去掉对照档与每条的分数（模型判档不看条数，rubric §2.2）。"""
    out = {k: x for k, x in v.items() if k not in REFERENCE}
    out["ledger"] = [{k: x for k, x in e.items() if k != "score"} for e in v["ledger"]]
    out["sensitive"] = [{k: x for k, x in s.items() if k != "tier"} for s in v["sensitive"]]
    out["hard"] = hard_rules(v)
    return out


def hard_rules(v):
    """硬规则（rubric §2.2 第 1 步）：成立时档已定，模型照写，其余条目只讲怎么不成、卡在哪。"""
    if v["matter"] == "描述":
        return []
    out = []
    if v["ability"]["verdict"] == "严重受损":
        out.append("能力否决（M-XIV.39）：判偏不成·能力不足")
    if v["strength"] == "盘面未给方向":
        out.append("账本没有任何有方向或混合的条目：判持平·盘面未给方向")
    if v["condition_failed"]:
        out.append(f"必要条件 {'、'.join(v['condition_failed'])} 不成立：答“按这个条件不能”，不给时间（档照常判）")
    return out


def star_lines(v):
    L = ["**星况**（强弱列只看尊贵度：强＝入旺、本座、天然友座，弱＝落陷，M-XIV.39–40 Raman 注。燃烧、逆行另列，是折损；落陷、燃烧、"
         "逆行占两项及以上讲成弱。怎样影响分量按 `house-meanings.md` 第 7 节第 3 问读：吉标签星打折则助力减轻，凶标签星的压力不因它弱"
         "而变轻）：\n",
         "| 行星 | 落宫（星座） | 所管宫 | D1 尊贵度 | 强弱 | 燃烧／逆行 |", "|---|---|---|---|---|---|"]
    for s in v["stars"]:
        cr = "、".join(x for x, on in (("燃烧", s["combust"]), ("逆行", s["retro"])) if on) or "—"
        L.append(f"| {s['planet']} | {s['house']}（{s['sign']}） | {'、'.join(map(str, s['rules'])) or '—'} | {s['dignity']} | "
                 f"{s['strength']}{'（' + s['why'] + '）' if s['why'] else ''} | {cr} |")
    return L + [""]


def render(v, plan, dt):
    """核对区引用的 markdown：取象、成事账、硬规则、能力层、星况、限定语、行动链、输入提示、时间副层。不出档、不给分数。"""
    L = ["## 证据单（judge_prashna_standard.py）\n", f"提问时刻 {format_wall_time(dt)}；事项 {v['matter']}，"
         f"事项宫 {v['matter_house']}，支持级 {v['level']}。"
         + (f"第 1 宫取 Arudha {v['arudha']['sign']}（提问时刻上升 {v['arudha']['udaya']}，rubric §14.1）。" if v.get("arudha") else "")
         + "\n"]
    if plan.keywords:
        L.append("**取象**：" + "；".join(
            f"{k['word']} → {'、'.join(map(str, k.get('houses', ()))) or '—'} 宫"
            f"{'；' + '、'.join(k.get('planets', ())) if k.get('planets') else ''}（{k['polarity']}，{k['source']}）"
            for k in plan.keywords) + (f"；所需征象星 {'、'.join(plan.needed_planets)}" if plan.needed_planets else "") + "\n")
    if v["matter"] == "描述":
        return "\n".join(L + render_describe(v))
    L.append("**成事账**（每条说什么：本事古法见 `matter-rules.md` 登记表与第 4 节，其余见 `judgment-rubric.md` §1.1、§3；档由模型按 "
             "rubric §2 权衡，不按条数，混合条目两面各自称分量）：\n")
    L.append("| rule_id | 支持级 | 适用理由 | 原始证据 | 方向 |")
    L.append("|---|---|---|---|---|")
    for e in v["ledger"]:
        d = DIRECTION_TEXT[e["direction"]] + (f"；第二读法 {DIRECTION_TEXT[e['alt']]}" if e["alt"] else "")
        extra = "；".join(x for x in (e["note"], e["excluded"]) if x)
        L.append(f"| `{e['rule_id']}` | {e['level']} | {e['reason']} | {e['evidence']}{'（' + extra + '）' if extra else ''} | "
                 f"{'不入账' if e['excluded'].startswith('语境不合') else d} |")
    hard = hard_rules(v)
    L.append("\n**硬规则**：" + ("；".join(hard) if hard else "无") + "\n")
    ab = v["ability"]
    L.append(f"**能力层**：指标星 {ab['planet']}（{ab['house']} 宫主），折损项 {'、'.join(ab['factors']) or '无'}，"
             f"救应 {'、'.join(ab['rescue']) or '无'} → {ab['verdict']}"
             + (f"（{ab['note']}）" if ab.get("note") else "")
             + (f"；按需减项：{'；'.join(ab['dropped'])}" if ab["dropped"] else "") + "\n")
    L += star_lines(v)
    for q in v["qualifiers"]:
        L.append(f"**限定语·{q['name']}**：{q['result']}（{q['basis']}）\n")
    if v["chain"]:
        c = v["chain"]
        L.append(f"**行动链**：行动者 {c['actor']} 宫；① 起意 {'；'.join(c['start']) or '—'}；② 行动 {c['move'] or '—'}；"
                 f"③ 指向你 {'；'.join(c['point']) or '—'}；④ 严重受损 {'、'.join(c['weak']) or '—'} → {c['verdict']}"
                 "（只答会不会动，不进成事权衡）\n")
    if v["sensitive"]:
        L.append("**输入提示**（不改档）：" + "；".join(f"{s['at']} 时 {'、'.join(s['rules'])} 改变" for s in v["sensitive"])
                 + "。只记在这里，判读单不提。\n")
    L.append(f"**时间副层**：{'不运行（硬规则或题型不给时间）' if v['timing'] == 'none' else '判偏成、持平时运行，--mode ' + v['timing'] + '；判偏不成不运行'}\n")
    return "\n".join(L)


def render_describe(v):
    """描述型：指标星能力与连接、影响者逐颗事实、关键词落点、M-XIV.117；不建账、不定档、不给时间。"""
    d, ab = v["describe"], v["ability"]
    L = ["**描述型**：不建成事账、不定档、不给时间；判读单讲局面与相处的样子，不预言结果（`judgment-writing.md` 第 4 节）。\n",
         f"**指标星**：{ab['planet']}（{ab['house']} 宫主），折损项 {'、'.join(ab['factors']) or '无'}，"
         f"救应 {'、'.join(ab['rescue']) or '无'} → {ab['verdict']}{('（' + ab['note'] + '）') if ab.get('note') else ''}；与 Lagna 主 {d['link']}\n",
         "| 位置 | 方式 | 行星 | 从 Lagna 所管 | 吉凶标签 | D1 尊贵度 | 燃烧／逆行 | 措辞点到 |",
         "|---|---|---|---|---|---|---|---|"]
    for r in d["influences"]:
        cr = "、".join(x for x, on in (("燃烧", r["combust"]), ("逆行", r["retro"])) if on) or "—"
        L.append(f"| {r['at']} | {r['how']} | {r['planet']} | {'、'.join(map(str, r['rules'])) or '—'} | {r['label']} | "
                 f"{r['dignity']} | {cr} | {'；'.join(r['hits'])} |")
    if not d["influences"]:
        L.append("| — | — | 无同宫、照射之星 | — | — | — | — | — |")
    for k in d["keywords"]:
        L.append(f"\n**关键词落点·{k['word']}**：{k['result']}（{k['basis']}）")
    m = d["M-XIV.117"]
    L.append(f"\n**`M-XIV.117`**（Moon 或 Venus 与凶星同落 7、4 宫，与女性起争执；问相处时读）：{m['result']}（{m['basis']}）\n")
    if v["chain"]:
        c = v["chain"]
        L.append(f"**行动链**：行动者 {c['actor']} 宫；① 起意 {'；'.join(c['start']) or '—'}；② 行动 {c['move'] or '—'}；"
                 f"③ 指向你 {'；'.join(c['point']) or '—'}；④ 严重受损 {'、'.join(c['weak']) or '—'} → {c['verdict']}\n")
    L.append("**时间副层**：不运行（描述型）\n")
    return L


def main():
    ap = argparse.ArgumentParser(description="Prashna 标准层证据单")
    ap.add_argument("--datetime", required=True)
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--tz", required=True)
    ap.add_argument("--plan", required=True, help="取象单 prashna_plan.json")
    ap.add_argument("--out-dir", required=True, help="当前 prashna_* 目录")
    ap.add_argument("--arudha", choices=SIGNS, help="起盘产物元信息「后续脚本另加」写了才照抄")
    a = ap.parse_args()
    out = Path(a.out_dir)
    if not (out / "structured_prashna.md").exists():
        ap.error(f"{out} 下没有 structured_prashna.md；先运行 build_prashna_data.py")
    plan = Plan.from_dict(json.loads(Path(a.plan).read_text(encoding="utf-8")))
    dt = parse_local_datetime(a.datetime, a.tz)
    base, variants = charts(dt, a.lat, a.lon, a.tz, plan.location, a.arudha)
    v = judge(base, plan, variants=variants)
    if base.get("arudha"):
        v["arudha"] = base["arudha"]
    (out / "prashna_evidence.json").write_text(json.dumps(evidence(v), ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "prashna_evidence.md").write_text(render(v, plan, dt), encoding="utf-8")
    if v["matter"] == "描述":
        print(f"[OK] 描述型：不定档，只出事实\n     {out / 'prashna_evidence.md'}")
        return
    hard = hard_rules(v)
    print("[OK] 证据单" + (f"；硬规则：{'；'.join(hard)}" if hard else "；无硬规则")
          + (f"；行动链 {v['chain']['verdict']}" if v["chain"] else "")
          + f"\n     {out / 'prashna_evidence.md'}\n     下一步：按 judgment-rubric.md §2 权衡定档，写 {out / 'prashna_verdict.md'}")


if __name__ == "__main__":
    main()
