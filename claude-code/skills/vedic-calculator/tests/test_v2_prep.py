#!/usr/bin/env python3
"""engine v1.1.0 吉凶框架 v2 预备数据回归：起点表、宫义主次、Raja 严格读法、宫位证据、PD 15.7、大运证据表。

期望值来自原典（BPHS 34 逐上升点名与总则、PD 15.5/15.7/15.11）的逐格读法，Raja 用手搭的假盘，不拿被测代码自己比自己。
跑法：python tests/test_v2_prep.py
"""
import io
import sys
import contextlib
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
with contextlib.redirect_stdout(io.StringIO()):
    import engine

P7 = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]


def _chart(*args, **kw):
    with contextlib.redirect_stdout(io.StringIO()):
        return engine.calculate_full_chart(*args, **kw)


def _fake(lagna_idx, houses):
    """假盘：只给 house 与 sign_idx（由上升推），够 Raja、起点用。"""
    return {p: {"house": h, "sign_idx": (lagna_idx + h - 1) % 12} for p, h in houses.items()}


def test_bphs34_table():
    t = engine.BPHS34_NATURE
    assert len(t) == 12 and all(set(v) == set(P7) for v in t.values())
    codes = [c for v in t.values() for _, c, _ in v.values()]
    n_name = sum(c.startswith("名") for c in codes)
    n_pvr = codes.count("PVR")
    assert (n_name, len(codes) - n_name - n_pvr, n_pvr) == (66, 15, 3), (n_name, n_pvr)
    expect = {  # 与 MT 定主判法相反的两格、34.6、34.13、PVR、点名「中」
        ("Cancer", "Jupiter"): "benefic", ("Libra", "Mercury"): "benefic",
        ("Gemini", "Saturn"): "benefic", ("Cancer", "Saturn"): "malefic",
        ("Leo", "Mars"): "yogakaraka", ("Libra", "Saturn"): "yogakaraka", ("Taurus", "Saturn"): "yogakaraka",
        ("Virgo", "Saturn"): "neutral", ("Gemini", "Mercury"): "neutral", ("Pisces", "Jupiter"): "neutral",
        ("Taurus", "Venus"): "malefic", ("Libra", "Venus"): "neutral", ("Sagittarius", "Jupiter"): "neutral",
        ("Capricorn", "Sun"): "neutral", ("Aquarius", "Mercury"): "neutral",
    }
    for (lg, p), nat in expect.items():
        assert t[lg][p][0] == nat, (lg, p, t[lg][p])


def test_functional_nature_weight_and_pair():
    fn = engine.calc_functional_nature(5, _fake(5, {p: 1 for p in P7}), [])  # 处女上升，七星同在 1 宫
    assert fn["Jupiter"]["weight"] == {"full": [4], "half": [7]}           # PD 15.11：射手（MT）在 4 宫
    assert fn["Sun"]["weight"] == {"full": [12], "half": []}
    assert fn["Jupiter"]["source"] == "BPHS 34.31–32 点名"
    assert fn["Mercury"]["pair_yoga"]["with"] == "Venus" and fn["Mercury"]["pair_yoga"]["active"]
    fn2 = engine.calc_functional_nature(5, _fake(5, {"Sun": 1, "Moon": 1, "Mars": 1, "Mercury": 1,
                                                     "Jupiter": 1, "Venus": 3, "Saturn": 1}), [])
    assert not fn2["Venus"]["pair_yoga"]["active"]                         # 不同宫、无互视、无互换：不成
    assert "Rahu" not in fn


def test_raja_bphs():
    base = {"Mars": 1, "Jupiter": 9, "Venus": 7, "Saturn": 11, "Mercury": 6}  # 白羊上升，几颗星各坐本座
    r = engine.calc_raja_bphs(_fake(0, {**base, "Sun": 5, "Moon": 5}), engine.calc_house_lords(0), [])
    assert [(x["trikona"], x["kendra"]) for x in r["hits"]] == [(5, 4)] and r["active"], r
    r = engine.calc_raja_bphs(_fake(0, {**base, "Sun": 3, "Moon": 3}), engine.calc_house_lords(0), [])
    assert not r["hits"] and not r["excluded"], r                         # 同宫在 3 宫：不在角宫或三方宫，不算
    r = engine.calc_raja_bphs(_fake(0, {**base, "Mars": 9, "Jupiter": 1, "Sun": 3, "Moon": 4}),
                              engine.calc_house_lords(0), [])
    assert not r["hits"] and r["excluded"] and "互换" in r["excluded"][0]["relations"], r  # 火管 8、木管 12：34.15


def test_chart_fields_and_old_fields_kept():
    c = _chart(1990, 8, 15, 10, 30, 39.9042, 116.4074, "Asia/Shanghai")    # 基线盘：处女上升
    assert c["functional"]["Jupiter"]["primary_role"] and "raja" in c["yoga_prescan"]   # 旧字段不删
    assert c["functional_nature"]["Jupiter"]["nature"] == "malefic"
    he = c["house_evidence"][4]                                             # 木管 4、落 11＝从 4 起第 8
    assert he["lord_from_bhava"] == 8 and he["damage"] and he["rescue"] and he["mixed"]
    assert "Sun" in he["malefics_on_lord"] and "Venus" in he["benefics_on_lord"]
    pd = c["pd157"]["Jupiter"]["houses"]
    assert pd[9]["effect"] == "destroy"                                     # 从 9 起的 8 宫＝4 宫，宫主木
    assert pd[12]["effect"] == "both"
    de = c["dasha_evidence"]
    assert set(de) == set(P7 + ["Rahu", "Ketu"])
    assert all([r["item"] for r in rows] == ["起点", "落宫", "先天", "强弱", "受损", "救应", "结合"] for rows in de.values())
    assert "定位星 Saturn" in de["Rahu"][0]["facts"][0]


TESTS = [test_bphs34_table, test_functional_nature_weight_and_pair, test_raja_bphs,
         test_chart_fields_and_old_fields_kept]

if __name__ == "__main__":
    failed = 0
    for t in TESTS:
        try:
            t()
            print(f"[PASS] {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"[FAIL] {t.__name__}: {e}")
    print("[GREEN] v2 预备数据回归全绿。" if not failed else f"[RED] {failed} 项失败")
    sys.exit(1 if failed else 0)
