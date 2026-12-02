#!/usr/bin/env python3
"""吉凶框架 v2 回归（engine v1.1.0 起）：起点表、宫义主次、Raja 严格读法、宫位证据、PD 15.7、大运证据表、小运星距大运星、structured_data 一节。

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
    import formatter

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
    assert (n_name, len(codes) - n_name - n_pvr, n_pvr) == (71, 10, 3), (n_name, n_pvr)
    expect = {  # 与 MT 定主判法相反的两格、34.6、34.13、PVR、点名「中」
        ("Cancer", "Jupiter"): "benefic", ("Libra", "Mercury"): "benefic",
        ("Gemini", "Saturn"): "benefic", ("Cancer", "Saturn"): "neutral",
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
    r = engine.calc_raja_bphs(_fake(0, {**base, "Saturn": 5, "Sun": 10, "Moon": 4}), engine.calc_house_lords(0), [])
    ex = [x for x in r["excluded"] if set(x["lords"]) == {"Sun", "Saturn"}]
    assert ex and "互换" in ex[0]["relations"] and "11" in ex[0]["reason"], r     # 土兼管 11：34.15 不成
    r = engine.calc_raja_bphs(_fake(0, {**base, "Mars": 9, "Jupiter": 1, "Sun": 3, "Moon": 4}),
                              engine.calc_house_lords(0), [])
    assert any(set(x["lords"]) == {"Mars", "Jupiter"} for x in r["hits"]), r      # 木兼管 12 不算凶宫；火管 8 照点名豁免


def test_named_examples_precede_34_15():
    """BPHS 34 各上升点名的例子：点名优先于 34.15 总则。"""
    rest = {"Sun": 3, "Moon": 3, "Mars": 3, "Mercury": 3, "Jupiter": 3, "Venus": 3, "Saturn": 3}
    # 天秤上升：月（10）＋水（9、12）点名合作成 Raja；同宫在 10 宫，水兼管 12 也不排除
    r = engine.calc_raja_bphs(_fake(6, {**rest, "Moon": 10, "Mercury": 10}), engine.calc_house_lords(6), [])
    hit = [x for x in r["hits"] if set(x["lords"]) == {"Moon", "Mercury"}]
    assert hit and "点名" in hit[0]["note"], r
    # 白羊上升：火「虽管 8 宫，仍助吉」——火（1、8）与日（5）同宫在 5 宫成格
    r = engine.calc_raja_bphs(_fake(0, {**rest, "Mars": 5, "Sun": 5}), engine.calc_house_lords(0), [])
    assert any(set(x["lords"]) == {"Mars", "Sun"} for x in r["hits"]), r
    # 白羊、双子上升：木土单纯同宫不成（34.19–22、34.25–26）
    for lg in (0, 2):
        r = engine.calc_raja_bphs(_fake(lg, {**rest, "Jupiter": 10, "Saturn": 10}), engine.calc_house_lords(lg), [])
        assert not any(set(x["lords"]) == {"Jupiter", "Saturn"} for x in r["hits"]), (lg, r)
    # 两星合作王格的结合：天秤月水同宫在 11 宫不算；处女金水同宫不限宫（原颂点名同宫）
    fn = engine.calc_functional_nature(6, _fake(6, {**rest, "Moon": 11, "Mercury": 11}), [])
    assert not fn["Moon"]["pair_yoga"]["active"]
    fn = engine.calc_functional_nature(5, _fake(5, {**rest, "Mercury": 12, "Venus": 12}), [])
    assert fn["Venus"]["pair_yoga"]["active"]


def test_chart_fields_old_fields_removed():
    c = _chart(1990, 8, 15, 10, 30, 39.9042, 116.4074, "Asia/Shanghai")    # 基线盘：处女上升
    assert "functional" not in c and "raja" not in c["yoga_prescan"]          # v1.2.0 撤旧字段，没有兼容层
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


def test_house_evidence_lagna_lord_pd1510():
    """PD 15.10：命主星不论吉凶扶它所坐之宫，兼管凶宫以命主论——两条「凶宫主」受损不算命主星。"""
    rest = {p: 3 for p in P7}
    # 双子上升：命主水（1、4）坐 8 宫，从 8 宫数 1 宫是第 6 宫——不算「宫内坐 6 宫主」，记救应
    pl = _fake(2, {**rest, "Mercury": 8})
    he = engine.calc_house_evidence(pl, engine.calc_house_lords(2), {}, set())
    assert "Mercury" not in he[8]["dusthana_lords_in_house"] and he[8]["lagna_lord_in_house"]
    assert "命主星 Mercury 坐此宫（PD 15.10）" in he[8]["rescue"]
    assert any("落该宫起第 8 宫" in x for x in he[1]["damage"])             # 命主落 8：1 宫的受损照列
    # 天秤上升：命主金（1、8）与火（2、7 宫主）同坐 5 宫——2、7 宫不记「宫主与 8 宫主同宫」
    pl = _fake(6, {**rest, "Venus": 5, "Mars": 5})
    he = engine.calc_house_evidence(pl, engine.calc_house_lords(6), {}, set())
    assert he[2]["lord_with_dusthana_lords"] == [] and he[7]["lord_with_dusthana_lords"] == []
    assert "命主星 Venus 坐此宫（PD 15.10）" in he[5]["rescue"]
    # 别的凶宫主照算：木（3、6）也坐 5 宫时，2 宫照记
    pl = _fake(6, {**rest, "Venus": 5, "Mars": 5, "Jupiter": 5})
    he = engine.calc_house_evidence(pl, engine.calc_house_lords(6), {}, set())
    assert he[2]["lord_with_dusthana_lords"] == ["Jupiter"]


def test_ad_from_md():
    """BPHS 52–60：小运星落大运星起角宫、三方宫、3、11 记得，6、8、12 记失，2 宫不记。"""
    pl = {"Jupiter": {"sign_idx": 0}, "Saturn": {"sign_idx": 7}, "Venus": {"sign_idx": 2},
          "Mars": {"sign_idx": 1}, "Moon": {"sign_idx": 9}}
    am = engine.calc_ad_from_md(pl)
    assert am["Jupiter"]["Saturn"] == {"pos": 8, "effect": "失"}
    assert am["Jupiter"]["Venus"] == {"pos": 3, "effect": "得"}
    assert am["Jupiter"]["Mars"] == {"pos": 2, "effect": None}
    assert am["Jupiter"]["Moon"] == {"pos": 10, "effect": "得"}
    assert am["Saturn"]["Jupiter"] == {"pos": 6, "effect": "失"}
    assert "Jupiter" not in am["Jupiter"]


def test_structured_data_section():
    c = _chart(1990, 8, 15, 10, 30, 39.9042, 116.4074, "Asia/Shanghai")
    meta = {"dob": "1990-08-15", "time": "10:30", "place": "Beijing", "lat": 39.9042, "lon": 116.4074}
    md = formatter.format_structured_data(c, None, meta, {})
    assert "### 吉凶框架（BPHS 34）" in md and "#### 小运星距大运星（BPHS 52–60）" in md
    assert "### 功能身份" not in md and "v2 预备数据" not in md and "暂勿用于判档" not in md
    assert "严格读法成格" in md                                               # 结构格局预扫的 Raja 行读严格读法


def test_graha_yuddha_bphs799():
    # BPHS 79.9：金星参战不论南北都胜；其余偏北（黄纬大）者胜。三盘与"经度小者胜"结论相反
    cases = [((1990, 2, 11, 16, 15, -33.9249, 18.4241, "Africa/Johannesburg"), ["Venus", "Saturn"], "Venus"),
             ((1991, 8, 19, 6, 0, 55.7558, 37.6173, "Europe/Moscow"), ["Mercury", "Venus"], "Venus"),
             ((1980, 12, 21, 12, 0, 69.6492, 18.9553, "Europe/Oslo"), ["Jupiter", "Saturn"], "Saturn")]
    for args, pair, win in cases:
        c = _chart(*args)
        gy = c["graha_yuddha"]
        assert [w["pair"] for w in gy] == [pair], gy
        assert gy[0]["winner"] == win and gy[0]["separation"] < 1.0, gy
        loser = gy[0]["loser"]
        f5 = next(x["facts"] for x in c["dasha_evidence"][loser] if x["item"] == "受损")
        assert any(f.startswith(f"行星战争败于 {win}") for f in f5), f5
        if loser == "Mercury":   # 六力战争力胜负同源（v1.2.5）：旧序号规则给水星加分，金星 98.5%；照 BPHS 79.9 金星胜 → 过 100%
            assert c["shadbala"]["Venus"]["strength_pct"] > 100, c["shadbala"]["Venus"]
        md = formatter.format_structured_data(c, None, {"dob": "", "time": "", "place": "", "lat": 0, "lon": 0}, {})
        assert "### 行星战争（Graha Yuddha" in md and f"6c. 行星战争检测    ✅ [{pair[0]}×{pair[1]} {win}胜]" in md
    c = _chart(1990, 8, 15, 10, 30, 39.9042, 116.4074, "Asia/Shanghai")
    assert c["graha_yuddha"] == []


def test_pd157_third_place_is_7th():
    """PD 15.7 原颂 bhāva-ari-aṣṭama-kāma-gāḥ：弱星落该宫起 6、8、7 宫坏该宫（v1.2.6 起；此前误按 6/8/12）。"""
    rest = {p: 3 for p in P7}
    pl = _fake(0, {**rest, "Saturn": 1})                       # 白羊上升，土星（10、11 宫主）坐 1 宫
    sb = {p: {"strength_pct": 80.0} for p in P7}
    rel = {p: {"friend": [], "enemy": []} for p in P7}
    hs = engine.calc_pd157(pl, engine.calc_house_lords(0), sb, set(), rel)["Saturn"]["houses"]
    for h, pos in ((8, 6), (7, 7), (6, 8)):                     # 从 h 宫数，土星落第 pos 宫
        assert hs[h]["effect"] == "destroy" and f"弱星落该宫起第 {pos} 宫" in hs[h]["reasons"]
    assert 2 not in hs                                           # 从 2 宫数土星落第 12 宫：不坏


def test_node_dispositors_v127():
    """节点分盘定位星（v1.2.7）：P7.4.1 第 3 步分盘读节点的分盘定位星；节点无尊贵度，D9 表尊贵列留「—」。"""
    c = _chart(1990, 8, 15, 10, 30, 39.9042, 116.4074, "Asia/Shanghai")
    nd = c["node_dispositors"]
    assert set(nd) == {"D9", "D10", "D4", "D5"}
    for dv, v in nd.items():
        for n in ("Rahu", "Ketu"):
            assert v[n] == engine.SIGN_LORDS[c["divisional_charts"][dv][n]["sign_idx"]]
    assert "Rahu" not in c["d9_dignity"] and all("Rahu" not in c["varga_internal"][dv]["dignity"] for dv in nd)
    md = formatter.format_structured_data(c, None, {"dob": "", "time": "", "place": "", "lat": 0, "lon": 0}, {})
    r9 = c["d9"]["Rahu"][0]
    assert f"| Rahu | {r9} |" in md and f"| — | {nd['D9']['Rahu']} |" in md
    assert f"Rahu=—/座主{nd['D10']['Rahu']} Ketu=—/座主{nd['D10']['Ketu']}" in md


TESTS = [test_bphs34_table, test_functional_nature_weight_and_pair, test_raja_bphs, test_named_examples_precede_34_15,
         test_chart_fields_old_fields_removed, test_house_evidence_lagna_lord_pd1510, test_ad_from_md,
         test_structured_data_section, test_graha_yuddha_bphs799, test_pd157_third_place_is_7th,
         test_node_dispositors_v127]

if __name__ == "__main__":
    failed = 0
    for t in TESTS:
        try:
            t()
            print(f"[PASS] {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"[FAIL] {t.__name__}: {e}")
    print("[GREEN] 吉凶框架 v2 回归全绿。" if not failed else f"[RED] {failed} 项失败")
    sys.exit(1 if failed else 0)
