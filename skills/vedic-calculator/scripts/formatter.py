"""structured_data.md 格式化输出器 - 按data_contract.md格式输出"""

KARAKA_DESC = {
    'AK': '灵魂指示星', 'AmK': '事业指示星', 'BK': '兄弟指示星',
    'MK': '母亲指示星', 'PiK': '父亲指示星', 'PK': '子女指示星',
    'GK': '障碍指示星', 'DK': '配偶指示星'
}

BAV_ROW_SUMS = {'Sun':48,'Moon':49,'Mars':39,'Mercury':54,'Jupiter':56,'Venus':52,'Saturn':39}
SIGN_ABBR = ['Ar','Ta','Ge','Cn','Le','Vi','Li','Sc','Sg','Cp','Aq','Pi']
SIGNS = ['Aries','Taurus','Gemini','Cancer','Leo','Virgo',
         'Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces']
# 27 宿主星（Vimsottari 序循环 3 遍），供校验区独立重算 Nakshatra 用
NAK_LORDS = ['Ketu','Venus','Sun','Moon','Mars','Rahu','Jupiter','Saturn','Mercury'] * 3
P9 = ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn','Rahu','Ketu']

def format_structured_data(chart, transit_data, meta, user_info):
    """
    chart: calculate_full_chart() 的返回值
    transit_data: calc_transit() 的返回值
    meta: dict with keys: dob, time, place, lat, lon, time_precision, time_source
    user_info: dict with keys: gender, relationship
    """
    lines = []
    
    # === 元信息 ===
    lines.append("## 元信息\n")
    lines.append("```")
    lines.append(f"出生日期: {meta['dob']}")
    lines.append(f"出生时间: {meta['time']}")
    lines.append(f"出生地点: {meta['place']} ({meta['lon']}, {meta['lat']})")
    lines.append(f"时间精度: {meta.get('time_precision', '精确到分钟')}")
    lines.append(f"时间来源: {meta.get('time_source', '未追问')}")
    lines.append(f"有效精度: {meta.get('effective_precision', '±分钟级')}")
    lines.append(f"验证轨道: 轨道1-标准")
    lines.append(f"读盘方式: vedic-calculator直接计算")
    lines.append(f"Ayanamsa: True Chitrapaksha（Lahiri系,差<1′） ({chart['ayanamsa']:.4f}°)")
    if chart.get('calc_meta'):
        cm = chart['calc_meta']
        lines.append(f"计算溯源: engine {cm['engine_version']}｜计算瞬间 UTC {cm['instant_utc']}"
                     f"｜实际岁差 {cm['ayanamsa']:.6f}°（行星与 Lagna 同口径）")
    if chart.get('calc_errors'):
        failed = '；'.join(f"{k}（{v}）" for k, v in chart['calc_errors'].items())
        lines.append(f"计算未完成: ⚠️ {failed}——对应内容缺失，禁止凭通识心算补上")
    if chart.get('dst_info'):
        di = chart['dst_info']
        if di['is_dst']:
            lines.append(f"夏令时: ⚠️ 出生时刻处于当地夏令时期间，报时已按\"墙上钟时间\"处理（实际UTC偏移 {di['utc_offset']}）。若出生记录为标准时（未拨快的时间），需声明后按标准时重排。")
        else:
            lines.append(f"夏令时: 否（UTC偏移 {di['utc_offset']}）")
    lines.append(f"Node模式: Mean Node")
    lines.append("```\n")
    
    # === 用户信息 ===
    lines.append("## 用户信息\n")
    lines.append("```")
    lines.append(f"性别: {user_info.get('gender', '[待填]')}")
    lines.append(f"感情状态: {user_info.get('relationship', '[待填]')}")
    lines.append("```\n")
    
    # === D1基础数据 ===
    lines.append("## D1基础数据\n")
    
    # 行星位置
    lines.append("### 行星位置")
    lines.append("| 行星 | 星座 | 宫位 | 度数 | 逆行 |")
    lines.append("|------|------|------|------|------|")
    l = chart['lagna']
    lines.append(f"| Lagna | {l['sign']} | 1 | {l['deg_str']} | — |")
    for name in ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn','Rahu','Ketu']:
        p = chart['planets'][name]
        r = 'R' if p['retrograde'] else 'D'
        lines.append(f"| {name} | {p['sign']} | {p['house']} | {p['deg_str']} | {r} |")
    lines.append("")
    
    # Chara Karakas (7K主表 — KN Rao体系)
    lines.append("### Chara Karakas")
    lines.append("| 排名 | Karaka | 行星 | 有效度数 | 说明 |")
    lines.append("|------|--------|------|---------|------|")
    for i, (k, planet, deg) in enumerate(chart['karakas']['7k']):
        desc = KARAKA_DESC.get(k, '')
        lines.append(f"| {i+1} | {k} | {planet} | {deg:.1f}° | {desc} |")
    lines.append("")
    lines.append("> KN Rao 7K体系：Sun~Saturn共7颗参与排序\n")
    
    # DK (配偶指示星)
    lines.append("### DK (配偶指示星)")
    lines.append("```")
    lines.append(f"DK = {chart['karakas']['dk_7k']}（7K主用）")
    lines.append(f"8K参考 DK = {chart['karakas']['dk_8k']}")
    lines.append("```\n")
    

    # Nakshatra
    lines.append("### Nakshatra")
    lines.append("| 行星 | Nakshatra | Pada | Nakshatra主 |")
    lines.append("|------|-----------|------|-------------|")
    nak = chart['lagna']['nakshatra']
    lines.append(f"| Lagna | {nak['name']} | {nak['pada']} | {nak['lord']} |")
    for name in ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn','Rahu','Ketu']:
        nak = chart['planets'][name]['nakshatra']
        lines.append(f"| {name} | {nak['name']} | {nak['pada']} | {nak['lord']} |")
    lines.append("")
    
    # Special Points (AL/UL)
    sp = chart.get('special_points', {})
    if sp:
        lines.append("### 特殊点位")
        lines.append("| 点位 | 星座 | 宫位 | 说明 |")
        lines.append("|------|------|------|------|")
        if 'AL' in sp:
            lines.append(f"| AL (Arudha Lagna) | {sp['AL']['sign']} | {sp['AL']['house']} | 外在形象/世人眼中的你 |")
        if 'UL' in sp:
            lines.append(f"| UL (Upapada Lagna) | {sp['UL']['sign']} | {sp['UL']['house']} | 婚姻/伴侣宫 |")
        lines.append("")

    # 反差信号：板块 1 反差句的开关，calc 判（读法见 vedic-core SKILL 板块 1）
    lc = chart.get('lagna_contrast')
    if lc:
        lines.append(f"**反差信号**（板块 1 反差句开关 · calc 判，禁手推）：{lc['text']}")
        lines.append("")
    
    # === 量化数据 ===
    lines.append("## 量化数据\n")
    
    # Shadbala
    lines.append("### Shadbala")
    lines.append("| 行星 | Rupas | 百分比 | 排名 | 强弱 | IshtaPhala | KashtaPhala | calc基准 | 数据来源/校验 |")
    lines.append("|------|-------|--------|------|------|-----------|-------------|----------|---------------|")
    sb = chart['shadbala']
    if 'error' not in sb:
        # Extract rupas for sorting
        sb_items = []
        for name, val in sb.items():
            if isinstance(val, dict) and 'total_rupas' in val:
                sb_items.append((name, val))
        sb_items.sort(key=lambda x: x[1].get('strength_pct', 0), reverse=True)  # 排名按达标率 strength_pct(=Rupas/BPHS_required)，非绝对Rupas——各星required不同(Mer 7/Sat 5)，pct 才反映"强不强"，与强弱列(≥150/≥100)及 house_framework≥120% 同口径
        for rank, (name, val) in enumerate(sb_items, 1):
            rupas = round(val['total_rupas'], 2)
            pct = round(val.get('strength_pct', 0), 2)
            strength = '强' if pct >= 150 else ('中' if pct >= 100 else '弱')
            ishta = round(val.get('ishta_phala', 0), 2)
            kashta = round(val.get('kashta_phala', 0), 2)
            baseline = f"{rupas} / {pct}%"
            lines.append(
                f"| {name} | {rupas} | {pct}% | {rank} | {strength} | "
                f"{ishta} | {kashta} | {baseline} | calc |"
            )
    lines.append("")
    lines.append("> 来源: vedic-calculator引擎 (PyJHora + 9项修正)")
    lines.append("> 如导入同一出生时间的JHora PDF，逐行对照Shadbala；有PDF的行展示PDF值，不一致时标注“calc与PDF不一致；当前采用PDF”。")
    lines.append("> 强: ≥150% | 中: 100-149% | 弱: <100%\n")
    
    # SAV
    lines.append("### SAV (Sarvashtakavarga)\n")
    lines.append("#### 原始值（按星座，用于校验）")
    lines.append("| " + " | ".join(SIGN_ABBR) + " | 总计 |")
    lines.append("|" + "----|" * 12 + "------|")
    sav_vals = [chart['sav'].get(s, 0) for s in SIGNS]
    total = sum(sav_vals)
    lines.append("| " + " | ".join(str(v) for v in sav_vals) + f" | {total} |")
    lines.append("")
    
    lines.append("#### 宫位映射（按宫位，供core/career/love直接使用）")
    lines.append(f"> Lagna星座: {chart['lagna']['sign']}\n")
    lines.append("| " + " | ".join(f"{h}宫" for h in range(1,13)) + " |")
    lines.append("|" + "-----|" * 12)
    house_vals = [str(chart['sav_by_house'][h]['value']) for h in range(1,13)]
    lines.append("| " + " | ".join(house_vals) + " |")
    lines.append("")
    
    # BAV
    lines.append("### BAV (Bhinnashtakavarga)")
    lines.append("| 行星 | " + " | ".join(SIGN_ABBR) + " | 行和 |")
    lines.append("|------|" + "----|" * 12 + "------|")
    for pname in ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn']:
        bav_row = chart['bav'].get(pname, {})
        vals = [bav_row.get(s, 0) for s in SIGNS]
        row_sum = sum(vals)
        lines.append(f"| {pname} | " + " | ".join(str(v) for v in vals) + f" | {row_sum} |")
    lines.append("")
    
    # Dasha
    lines.append("### Vimsottari Dasha")
    lines.append("> 日期边界由 PyJHora 原生 MD/AD/PD 计算；全部区间按 `[起始, 结束)` 解释。")
    lines.append("> 月级问题必须读取 Pratyantardasha（三级运）；只有 MD/AD 时只能输出背景或阶段窗口。\n")
    lines.append("| 大运 | 行星 | 起始 | 结束 | 年数 |")
    lines.append("|------|------|------|------|------|")
    current_dasha = None
    next_dasha = None
    found_current = False
    for d in chart['dashas']:
        marker = '→当前' if d['is_current'] else ''
        lines.append(f"| {marker} | {d['planet']} | {d['start']} | {d['end']} | {d['years']} |")
        if d['is_current']:
            current_dasha = d
            found_current = True
        elif found_current and next_dasha is None:
            next_dasha = d
    lines.append("")
    
    # Chara Dasha (K.N. Rao) — 第二时间系统（双系统交叉验证用）
    if chart.get('chara_dasha'):
        import swisseph as _swe
        cd = chart['chara_dasha']
        lines.append(f"### Chara Dasha 时间线（K.N. Rao，{'顺行' if cd['direction']=='forward' else '逆行'}）")
        lines.append("> 与 Vimsottari 完全独立的第二时间系统（Jaimini 星座大运，KN Rao 变体，")
        lines.append("> 已用 JHora 双盘金标准 24/24 对照验证）。用途：时间窗口的双系统交叉验证——")
        lines.append("> 两系统同指一个主题时段 = 信号硬度升级；仅单系统 = 措辞降一档。")
        lines.append("")
        lines.append("| 大运座 | 起始 | 结束 | 年数 |")
        lines.append("|--------|------|------|------|")
        import datetime as _dt
        _today_jd = _swe.julday(_dt.date.today().year, _dt.date.today().month, _dt.date.today().day, 12.0)
        for md in cd['mahadashas']:
            y1, m1, d1, _ = _swe.revjul(md['start_jd'])
            y2, m2, d2, _ = _swe.revjul(md['end_jd'])
            marker = ' ← 当前' if md['start_jd'] <= _today_jd < md['end_jd'] else ''
            lines.append(f"| {md['sign']} | {y1:04d}-{m1:02d}-{d1:02d} | {y2:04d}-{m2:02d}-{d2:02d} | {md['years']} |{marker}")
        lines.append("")

    # Antardasha — 输出全部大运的小运表（验前事需要扫描过去的时间窗口）
    for d in chart['dashas']:
        if 'antardashas' in d:
            label = '当前' if d['is_current'] else ('下一' if d == next_dasha else '')
            label_str = f"（{label}）" if label else ""
            lines.append(f"### {d['planet']}大运 Antardasha{label_str}")
            lines.append("| 小运 | 起始 | 结束 |")
            lines.append("|------|------|------|")
            for ad in d['antardashas']:
                marker = ' ← 当前' if ad.get('is_current') else ''
                lines.append(f"| {d['planet']}-{ad['planet']} | {ad['start']} | {ad['end']} |{marker}")
            lines.append("")

    # Pratyantardasha — 完整输出全部 MD×AD×PD，供月级问题与交接事件簇审计。
    for d in chart['dashas']:
        if not d.get('antardashas'):
            continue
        lines.append(f"### {d['planet']}大运 Pratyantardasha（三级运）")
        lines.append("| 三级运 | 起始 | 结束 |")
        lines.append("|--------|------|------|")
        for ad in d['antardashas']:
            for pd in ad.get('pratyantardashas', []):
                marker = ' ← 当前' if pd.get('is_current') else ''
                path = f"{d['planet']}-{ad['planet']}-{pd['planet']}"
                lines.append(f"| {path} | {pd['start']} | {pd['end']} |{marker}")
        lines.append("")
    
    # 当前状态汇总
    if current_dasha:
        lines.append("当前状态:")
        lines.append("```")
        lines.append(f"Mahadasha: {current_dasha['planet']} ({current_dasha['start']} ~ {current_dasha['end']})")
        current_ad_info = None
        if 'antardashas' in current_dasha:
            for ad in current_dasha['antardashas']:
                if ad.get('is_current'):
                    current_ad_info = ad
                    break
        if current_ad_info:
            lines.append(f"Antardasha: {current_dasha['planet']}-{current_ad_info['planet']} ({current_ad_info['start']} ~ {current_ad_info['end']})")
            current_pd_info = next(
                (pd for pd in current_ad_info.get('pratyantardashas', []) if pd.get('is_current')),
                None,
            )
            if current_pd_info:
                lines.append(
                    f"Pratyantardasha: {current_dasha['planet']}-{current_ad_info['planet']}-"
                    f"{current_pd_info['planet']} ({current_pd_info['start']} ~ {current_pd_info['end']})"
                )
        lines.append("```\n")
    

    # === 预分析 ===
    lines.append("## 预分析（calculator计算，core直接引用）\n")
    
    # Compound Dignity
    lines.append("### 行星尊贵度（Compound Dignity / Panchadha Maitri）")
    lines.append("| 行星 | 落座 | 座主 | 复合尊贵度 | 说明 |")
    lines.append("|------|------|------|-----------|------|")
    SIGN_LORDS_MAP = {
        'Aries':'Mars','Taurus':'Venus','Gemini':'Mercury','Cancer':'Moon',
        'Leo':'Sun','Virgo':'Mercury','Libra':'Venus','Scorpio':'Mars',
        'Sagittarius':'Jupiter','Capricorn':'Saturn','Aquarius':'Saturn','Pisces':'Jupiter'
    }
    for name in ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn']:
        p = chart['planets'][name]
        dig = chart['dignity'].get(name, {})
        lord = SIGN_LORDS_MAP.get(p['sign'], '?')
        compound = dig.get('compound', '-')
        lines.append(f"| {name} | {p['sign']} | {lord} | {compound} | |")
    lines.append("")

    # 落陷解除（Neecha Bhanga）：calc 逐式核，读法见 p1_p12 P7
    nb = chart.get('neecha_bhanga') or {}
    if nb:
        lines.append("### 落陷解除（Neecha Bhanga · calc 逐式核，禁手推）")
        lines.append("> 解除式按 Phaladeepika 7.26–30、7.3 计数；缓冲项不属落陷解除，只进叙述、不计数"
                     "（其中「受吉星照」在宫位层有出处 BPHS 11.14–16、PD 15.1/15.5，护的是宫、不解除落陷）。"
                     "档位、大运不计落陷（独立式≥3）与结算顺序见 p1_p12 P7；下游一律读本表的档位。")
        lines.append("| 落陷星 | 落座主 | 旺主 | 解除式（证据） | 独立式 | 缓冲项 | 档位 | 大运不计落陷 | 旺主另读 |")
        lines.append("|------|------|------|------|------|------|------|------|------|")
        for name, r in nb.items():
            forms = '；'.join(f"{f['id']}：{f['evidence']}" for f in r['forms']) or '—'
            alt = r.get('alt')
            alt_s = (f"{alt['exaltation_lord']}：{alt['independent']} 式，{alt['tier']}"
                     f"{'，大运不计' if alt['dasha_not_counted'] else ''}") if alt else '—'
            lines.append(f"| {name} | {r['dispositor']} | {r['exaltation_lord']} | {forms} | {r['independent']} | "
                         f"{'；'.join(r['cushions']) or '—'} | {r['tier']} | {'是' if r['dasha_not_counted'] else '否'} | {alt_s} |")
        lines.append("")


    # Graha Drishti（吠陀行星相位=宫位照射，P10/格局互视读本表、禁手推）
    lines.append("### Graha Drishti（吠陀行星相位·宫位照射）")
    lines.append("> ⚠️ Parashari graha drishti（星→宫照射，P10/格局互视/rectifier 第3层读本表、禁手推）；"
                 "吠陀相位=宫位照射，非西占度数 orb 相位（后者不属 KN Rao 体系、已废弃删除）")
    lines.append("| 行星 | 落宫 | 照射宫位 | 照到的行星 |")
    lines.append("|------|------|---------|-----------|")
    gd = chart.get('graha_drishti', {})
    for name in ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu']:
        if name in gd:
            i = gd[name]
            ah = '/'.join(str(x) for x in i['aspected_houses'])
            ap = '/'.join(i['aspected_planets']) or '—'
            tag = '（放大）' if i.get('amplify') else ''
            lines.append(f"| {name}{tag} | {i['from_house']}宫 | {ah}宫 | {ap} |")
    lines.append("")

    # 行星战争（BPHS 79.9，calc 判胜负，禁手推）
    lines.append("### 行星战争（Graha Yuddha · BPHS 79.9 · calc 判，禁手推）")
    lines.append("> 火、水、木、金、土两两相距 1° 以内即交战；金星参战不论南北都胜，其余偏北（黄纬大）者胜；"
                 "日、月、罗、计不参战。败者照「受损」读，同燃烧（大运证据表第 5 项已列）。")
    gy = chart.get('graha_yuddha', [])
    for w in gy:
        a, b = w['pair']
        lines.append(f"- {a} × {b} 相距 {w['separation']}°（黄纬 {a} {w['latitude'][a]}° / {b} {w['latitude'][b]}°）："
                     f"{w['winner']} 胜（{w['basis']}），{w['loser']} 败")
    if not gy:
        lines.append("- 无交战（火、水、木、金、土两两相距都在 1° 以上）")
    lines.append("")

    # 结构格局预扫（全格局：VRY/关系类/落宫/Mahapurusha，calc 核验，禁自推结构/越宫）
    yp = chart.get('yoga_prescan', {})
    if yp:
        lines.append("### 结构格局预扫（全格局·calc 核验·禁自推结构/越宫）")
        lines.append("> ⚠️ 本表只给\"**结构骨架成立=T/F + 参与星**\"；强度评估/污染修正/解除后语义/吉凶程度**一律模型做、禁自推结构是否成立**。"
                     "口径：VRY 12主落12自宫不算；Adhi 从Moon起6/7/8宫（禁越宫）；互动=合相/互视/互溶（见格局关系类段）。")
        lines.append("| 格局 | 结构成立 | 参与 / 说明 |")
        lines.append("|------|---------|-----------|")
        vry = yp.get('vry', {})
        for key, cn in [('harsha', 'VRY-Harsha(6主)'), ('sarala', 'VRY-Sarala(8主)'), ('vimala', 'VRY-Vimala(12主)')]:
            v = vry.get(key, {})
            lines.append(f"| {cn} | {'成立' if v.get('active') else '不成立'} | {v.get('lord','')}落{v.get('lord_house','')}宫 |")
        def yrow(key, cn, note=''):
            v = yp.get(key, {})
            lines.append(f"| {cn} | {'成立' if v.get('active') else '不成立'} | {note} |")
        dk = yp.get('dharma_karma', {}).get('lords', ['', ''])
        yrow('dharma_karma', 'Dharma-Karma', f"9主{dk[0]}/10主{dk[1]} 互动")
        dh = yp.get('dhana', {}).get('lords', ['', ''])
        yrow('dhana', 'Dhana', f"2主{dh[0]}/11主{dh[1]} 互动")
        rbs = yp.get('raja_bphs', {})
        lines.append(f"| Raja | {'成立' if rbs.get('active') else '不成立'} | 严格读法成格 {len(rbs.get('hits', []))} 组，见「吉凶框架·Raja 严格读法」 |")
        yrow('chandra_mangala', 'Chandra-Mangala', 'Moon-Mars 合相/互视')
        yrow('guru_chandala', 'Guru-Chandala', 'Jup-Rahu 合相')
        yrow('gajakesari', 'Gajakesari', 'Jup/Moon 互为角宫')
        ad = yp.get('adhi', {})
        yrow('adhi', 'Adhi', f"吉星{ad.get('benefics', [])}在从Moon起{ad.get('from_moon_678', [])}宫" + ('（有凶混杂）' if ad.get('malefic_contam') else ''))
        km = yp.get('kemadruma', {})
        lines.append(f"| Kemadruma | {'成立' if km.get('active') else '不成立'} | {'已解除' if km.get('cancelled') else '未解除'} |")
        sk = yp.get('shakata', {})
        lines.append(f"| Shakata | {'成立' if sk.get('active') else '不成立'} | {'已解除' if sk.get('cancelled') else '未解除'} |")
        for g, v in yp.get('mahapurusha', {}).items():
            lines.append(f"| Mahapurusha-{g}({v.get('star')}) | {'成立' if v.get('active') else '不成立'} | {v.get('house')}宫 {v.get('sign')} |")
        lines.append("")

    # 格局关系类（互视/互溶下沉，格局条件"互视/互溶"读本段、禁自推）
    md_pairs = chart.get('mutual_drishti', [])
    pv = chart.get('parivartana', [])
    lines.append("### 格局关系类 · 互视 / 互溶（calc 核验·禁自推）")
    lines.append("> ⚠️ 格局条件里的\"互视/互溶\"一律读本段，❌禁手推。**互视=双向**（单向照射已排除）；"
                 "**格局的\"宫主互视\"只取行星宫主对**——节点 Rahu/Ketu 不掌宫、不参与格局判定（下表若含节点对，属数据完整、格局忽略）。")
    lines.append(f"- **互视对（双向 mutual）**：{('、'.join('+'.join(p) for p in md_pairs)) if md_pairs else '无'}")
    if pv:
        lines.append("- **互溶对（parivartana）**：")
        for x in pv:
            lines.append(f"  · {x['houses'][0]}宫↔{x['houses'][1]}宫（{x['lords'][0]}↔{x['lords'][1]}，{x['type']}）")
    else:
        lines.append("- **互溶对（parivartana）**：无")
    lines.append("")

    # House Lords
    lines.append("### 宫主表")
    lines.append("| 宫位 | 领域 | 宫主 | 宫主落宫 |")
    lines.append("|------|------|------|---------|")
    for h in range(1, 13):
        info = chart['house_lords'][h]
        lines.append(f"| {h} | {info['domain']} | {info['lord']} | {info.get('lord_house','?')} |")
    lines.append("")

    # 吉凶框架（BPHS 34 起点·宫位证据·大运证据，engine v1.2.0 起 skill 的 P1、Raja、大运都读本节）
    fnn = chart.get('functional_nature')
    if fnn:
        P7 = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn']
        hs = lambda xs: '、'.join(map(str, xs))
        lines.append("### 吉凶框架（BPHS 34）")
        lines.append("> ⚠️ calc 已算好，❌ 禁手推。P1 起点、Raja、大运与小运都读本节；起点不是结论，后面必须接合成（synthesis.md）。"
                     "受损、救应各列各的，不抵消；强弱只定两面的幅度。")
        lines.append("")
        lines.append("#### 起点（BPHS 34 逐上升表）")
        lines.append("| 行星 | 管的宫 | 起点 | 出处 | 宫义主次（PD 15.11） | 两星合作王格 | 备注 |")
        lines.append("|------|--------|------|------|------|------|------|")
        for name in P7:
            v = fnn[name]
            w = v['weight']
            ws = f"{hs(w['full'])} 宫全显、{hs(w['half'])} 宫减半" if w['half'] else '—'
            py = v['pair_yoga']
            ps = (f"与 {py['with']}：{'成（' + '、'.join(py['relations']) + '）' if py['active'] else '无结合，不成'}") if py else '—'
            lines.append(f"| {name} | {hs(v['lorded_houses'])} | {v['nature_cn']} | {v['source']} | {ws} | {ps} | {v['note'] or '—'} |")
        lines.append("")
        rb = chart.get('yoga_prescan', {}).get('raja_bphs')
        if rb:
            fmt = lambda r: f"{r['trikona']} 宫主×{r['kendra']} 宫主（{'+'.join(r['lords'])}，{'、'.join(r['relations'])}）"
            lines.append("#### Raja 严格读法（BPHS 34.11–12、34.15）")
            lines.append("> 三方主×角宫主有结合才成：互换、同宫且在角宫或三方宫、互视；兼管 3/6/8/11 的不成格（BPHS 34.3–4 的凶宫）；BPHS 点名的例子优先。")
            lines.append(f"- **成格**：{'；'.join(fmt(r) for r in rb['hits']) or '无'}")
            lines.append(f"- **兼管凶宫、不成格**：{'；'.join(fmt(r) + '，' + r['reason'] for r in rb['excluded']) or '无'}")
            lines.append("")
        he = chart.get('house_evidence')
        if he:
            lines.append("#### 宫位证据（受损、救应各列各的，不抵消）")
            lines.append("> 6/8/12 一律从该宫数（宫主与凶宫主同宫一条除外，照 UK 从上升数）。两边都有＝结果混合（PD 15.2），两面都写。")
            lines.append("| 宫 | 宫主 | 宫主落该宫起 | 受损 | 救应 | 结果混合 |")
            lines.append("|----|------|------|------|------|------|")
            for h in range(1, 13):
                e = he[h]
                lines.append(f"| {h} | {e['lord']} | 第 {e['lord_from_bhava']} 宫 | {'；'.join(e['damage']) or '—'} | "
                             f"{'；'.join(e['rescue']) or '—'} | {'是' if e['mixed'] else '—'} |")
            lines.append("")
        pd = chart.get('pd157')
        if pd:
            lines.append("#### 大运星成坏各宫（PD 15.7，位置从该宫数）")
            lines.append("> 坏：该宫起 8 宫主；弱星（六力 <100%）落该宫起第 6、7、8 宫（原颂 ari、aṣṭama、kāma）。"
                         "成（六力 ≥100%）：凶星落该宫起 3/6/11；吉星落该宫起角宫或三方宫；该宫宫主的友星。")
            lines.append("| 行星 | 六力 | 成就 | 损坏 | 既成又坏 |")
            lines.append("|------|------|------|------|------|")
            for name in P7:
                v = pd[name]
                sel = lambda eff: hs([h for h, x in v['houses'].items() if x['effect'] == eff]) or '—'
                lines.append(f"| {name} | {v['strength_pct']}% | {sel('success')} | {sel('destroy')} | {sel('both')} |")
            lines.append("")
        de = chart.get('dasha_evidence')
        if de:
            lines.append("#### 大运证据表（七项固定）")
            lines.append("> 起点、落宫、受损、救应、结合照宫义落成某领域的「得」或「失」（受损只记失，救应记在得一侧）；"
                         "先天只说过程顺还是硬、强弱只说两面各有多大，不单独成条。同一领域两样都有就两样都写；不下总评、不打档位。节点起点读定位星。")
            lines.append("| 星 | 起点 | 落宫 | 先天 | 强弱 | 受损 | 救应 | 结合 |")
            lines.append("|----|------|------|------|------|------|------|------|")
            for name, rows in de.items():
                cells = ['；'.join(r['facts']) or '—' for r in rows]
                lines.append(f"| {name} | " + ' | '.join(cells) + ' |')
            lines.append("")
        am = chart.get('ad_from_md')
        if am:
            order = [n for n in ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'] if n in am]
            lines.append("#### 小运星距大运星（BPHS 52–60）")
            lines.append("> 行＝大运星，列＝小运星，格＝小运星落大运星起第几宫（按星座数）。角宫、三方宫、3、11 记「得」，"
                         "6、8、12 记「失」，2 宫各章说法不一、不记；只是小运证据的一条，不下档。")
            lines.append("| 大运＼小运 | " + ' | '.join(order) + ' |')
            lines.append("|" + "------|" * (len(order) + 1))
            for m in order:
                cells = ['—' if a == m else f"{am[m][a]['pos']}{am[m][a]['effect'] or ''}" for a in order]
                lines.append(f"| {m} | " + ' | '.join(cells) + ' |')
            lines.append("")
    
    # === 分盘 ===
    lines.append("## 分盘数据\n")
    lines.append("### 分盘可信度声明")
    lines.append("```")
    boundary_audit = chart.get('divisional_boundary_audit', {})
    if boundary_audit.get('status') == 'ok':
        span = boundary_audit.get('uncertainty_minutes', 0)
        lines.append(f"边界审计范围: 报时前后±{span}分钟，逐分钟扫描")
        audited = boundary_audit.get('charts', {})
        for key in ('D1', 'D9', 'D10', 'D4', 'D5'):
            item = audited.get(key, {})
            base = item.get('base_sign', '—')
            observed = '→'.join(item.get('observed_signs', [])) or '未取得'
            if item.get('stable'):
                lines.append(f"{key:<3} ✅ 审计区间内稳定（Lagna={base}）")
            else:
                lines.append(f"{key:<3} ⚠️ 边界敏感（Lagna={observed}）；宫位/宫主结论只可条件使用")
    else:
        lines.append("D1  ⚠️ 已直接计算，但未完成报时不确定区间边界审计")
        lines.append("D9  ⚠️ 已直接计算；分盘输入稳定性未验证")
        lines.append("D10 ⚠️ 已直接计算；分盘输入稳定性未验证")
        lines.append("D4  ⚠️ 已直接计算；分盘输入稳定性未验证")
        lines.append("D5  ⚠️ 已直接计算；分盘输入稳定性未验证")
    lines.append("```\n")
    lines.append("> “直接计算”只说明给定时刻的数学结果可复现；出生证/医院记录的来源可靠度，不等于分盘在报时误差内稳定。边界敏感分盘的星座数据可保留，但以分盘Lagna起宫的宫位、宫主和下游事件形态必须降级或分支。")
    lines.append("")
    
    # D9
    lines.append("### D9 Navamsha")
    lines.append("| 行星 | D9星座 | D9宫位 | Vargottama | D9尊贵 | D9定位星 |")
    lines.append("|------|--------|--------|-----------|--------|--------|")
    d9l = chart['d9']['Lagna']
    lines.append(f"| Lagna | {d9l[0]} | 1 | — | — | — |")
    D9_DIG_LABEL = {'exalted':'旺','own':'自庙','debilitated':'陷',
                    'friend':'友','enemy':'敌','neutral':'中性'}
    d9dig = chart.get('d9_dignity', {})
    for name in ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn','Rahu','Ketu']:
        sign, sidx = chart['d9'][name]
        d9_house = ((sidx - chart['d9']['Lagna'][1]) % 12) + 1
        varg = '是' if chart['vargottama'].get(name, False) else '否'
        dd = d9dig.get(name, {})
        dlab = D9_DIG_LABEL.get(dd.get('dignity'), '—')
        disp = dd.get('dispositor') or chart.get('node_dispositors', {}).get('D9', {}).get(name, '—')
        lines.append(f"| {name} | {sign} | {d9_house} | {varg} | {dlab} | {disp} |")
    lines.append("> D9尊贵/定位星为 calculator 查表确定值，读盘直接引用，禁止自行判读入旺/落陷；节点无尊贵度（P7.4），只列定位星。")
    lines.append("")

    # Pushkara（落陷补丁维度：落入者受滋养保护，受损行星有恢复缓冲）
    pk = chart.get('pushkara')
    if pk and 'error' not in pk:
        nav = '、'.join(pk.get('pushkara_navamsa', [])) or '无'
        bhaga = '、'.join(pk.get('pushkara_bhaga', [])) or '无'
        lines.append(f"Pushkara Navamsa（滋养保护区）: {nav}")
        lines.append(f"Pushkara Bhaga（精确滋养度）: {bhaga}")
        lines.append("")
    
    # D10
    lines.append("### D10 Dasamsha")
    lines.append("| 行星 | D10星座 | D10宫位 |")
    lines.append("|------|---------|---------|")
    d10l = chart['d10']['Lagna']
    lines.append(f"| Lagna | {d10l[0]} | 1 |")
    for name in ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn','Rahu','Ketu']:
        sign, sidx = chart['d10'][name]
        d10_house = ((sidx - chart['d10']['Lagna'][1]) % 12) + 1
        lines.append(f"| {name} | {sign} | {d10_house} |")
    lines.append("")
    
    # D4
    lines.append("### D4 Chaturthamsha")
    lines.append("| 行星 | D4星座 | D4宫位 |")
    lines.append("|------|--------|--------|")
    d4l = chart['d4']['Lagna']
    lines.append(f"| Lagna | {d4l[0]} | 1 |")
    for name in ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn','Rahu','Ketu']:
        sign, sidx = chart['d4'][name]
        d4_house = ((sidx - chart['d4']['Lagna'][1]) % 12) + 1
        lines.append(f"| {name} | {sign} | {d4_house} |")
    lines.append("")
    
    # D5
    lines.append("### D5 Panchamsha")
    lines.append("| 行星 | D5星座 | D5宫位 |")
    lines.append("|------|--------|--------|")
    d5l = chart['d5']['Lagna']
    lines.append(f"| Lagna | {d5l[0]} | 1 |")
    for name in ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn','Rahu','Ketu']:
        sign, sidx = chart['d5'][name]
        d5_house = ((sidx - chart['d5']['Lagna'][1]) % 12) + 1
        lines.append(f"| {name} | {sign} | {d5_house} |")
    lines.append("")

    # 分盘内部宫主表 + 尊贵度（线A 数据：分盘自身 Lagna 起宫的宫主 + 各星分盘尊贵，禁 AI 自推）
    vi = chart.get('varga_internal', {})
    if vi:
        lines.append("### 分盘内部宫主表 + 尊贵度（线A · calc 查表，禁自推）")
        lines.append("> 线A=用分盘自身 Lagna 推出的分盘宫主(D*-L*)，读此段；线B=本命宫主职落分盘(见上各分盘落宫表)。两线禁混用，断语须标是哪个盘。")
        DIG = {'exalted':'旺','own':'自庙','debilitated':'陷','friend':'友','enemy':'敌','neutral':'中'}
        GRAHA = ['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn']
        for dv in ['D9','D10','D4','D5']:
            v = vi.get(dv)
            if not v:
                continue
            hl = v['house_lords']; dg = v['dignity']
            lords_str = " ".join(f"{dv}-L{h}={hl[h]['lord']}@H{hl[h]['lord_house']}" for h in range(1, 13))
            dig_str = " ".join(f"{n}={DIG.get(dg[n]['dignity'],'?')}/座主{dg[n]['dispositor']}" for n in GRAHA if n in dg)
            nd = chart.get('node_dispositors', {}).get(dv, {})
            dig_str += ''.join(f" {n}=—/座主{nd[n]}" for n in ('Rahu', 'Ketu') if n in nd)
            lines.append(f"**{dv}** Lagna={v['lagna_sign']}（{dv}-Lagna主={v['lagna_lord']}）")
            lines.append(f"  宫主(线A): {lords_str}")
            lines.append(f"  分盘尊贵: {dig_str}")
        lines.append("")

    # === 校验 ===
    lines.append("## 校验结果\n")
    sav_total = sum(chart['sav'].get(s,0) for s in SIGNS)
    sav_ok = '✅' if sav_total == 337 else '❌'
    
    # BAV行常量检查
    bav_ok = '✅'
    bav_detail = ''
    for pname, expected in BAV_ROW_SUMS.items():
        row = chart['bav'].get(pname, {})
        actual = sum(row.get(s,0) for s in SIGNS)
        if actual != expected:
            bav_ok = '❌'
            bav_detail += f'{pname}:{actual}≠{expected} '
    
    # Ra-Ke 180°
    ra_lon = chart['planets']['Rahu']['longitude']
    ke_lon = chart['planets']['Ketu']['longitude']
    ra_ke_diff = abs(ra_lon - ke_lon)
    if ra_ke_diff > 180: ra_ke_diff = 360 - ra_ke_diff
    ra_ke_ok = '✅' if abs(ra_ke_diff - 180) < 0.01 else '❌'
    
    # 燃烧
    comb_list = list(chart['combustion'].keys()) if chart['combustion'] else []
    comb_str = ', '.join(comb_list) if comb_list else '无'
    
    # 盈亏月
    phase = chart['moon_phase']
    phase_str = f"{'盈月' if phase['waxing'] else '亏月'} (距Sun {phase['sun_moon_diff']}°)"

    # Vimsottari层级与边界连续性
    md_count = len(chart.get('dashas', []))
    ad_count = sum(len(md.get('antardashas', [])) for md in chart.get('dashas', []))
    pd_count = sum(
        len(ad.get('pratyantardashas', []))
        for md in chart.get('dashas', [])
        for ad in md.get('antardashas', [])
    )
    dasha_continuous = True
    all_ads = [
        ad
        for md in chart.get('dashas', [])
        for ad in md.get('antardashas', [])
    ]
    dasha_continuous &= all(
        all_ads[i]['end_time'] == all_ads[i + 1]['start_time']
        for i in range(len(all_ads) - 1)
    )
    for md in chart.get('dashas', []):
        ads = md.get('antardashas', [])
        dasha_continuous &= all(ads[i]['end_time'] == ads[i + 1]['start_time'] for i in range(len(ads) - 1))
        for ad in ads:
            pds = ad.get('pratyantardashas', [])
            dasha_continuous &= bool(pds)
            dasha_continuous &= all(pds[i]['end_time'] == pds[i + 1]['start_time'] for i in range(len(pds) - 1))
            if pds:
                dasha_continuous &= pds[0]['start_time'] == ad['start_time']
                dasha_continuous &= pds[-1]['end_time'] == ad['end_time']
    dasha_ok = '✅' if (md_count, ad_count, pd_count) == (9, 81, 729) and dasha_continuous else '❌'

    # ── 以下 8 项此前无条件打 ✅（等于没有校验，报告却写成"已验"）。
    # 改为从 longitude 独立重算后比对 chart 内已存值，走与 engine 不同的推导路径。
    P = chart.get('planets', {})
    # 注：真缺星时上游各表格已 KeyError（fail-fast），走不到这里；本项是结构冗余检查，
    # 实际防的是 chart 被下游改写后再送进来的情形。
    body_count = len([p for p in P9 if p in P]) + (1 if chart.get('lagna') else 0)
    body_ok = '✅' if body_count == 10 else '❌'

    lons = [round(P[p]['longitude'], 6) for p in P9 if p in P]
    uniq_ok = '✅' if len(lons) == len(set(lons)) else '❌'

    retro_ok = '✅' if (
        all(isinstance(P.get(p, {}).get('retrograde'), bool) for p in P9)
        and P.get('Rahu', {}).get('retrograde') and P.get('Ketu', {}).get('retrograde')
    ) else '❌'

    # 燃烧：入列者必须确实落在 Sun 的最宽 orb(17°, Mars)内，且 Sun 自身不得入列
    sun_lon = P.get('Sun', {}).get('longitude')
    comb_ok = '❌' if sun_lon is None else '✅'
    if sun_lon is not None:
        for p in comb_list:
            if p == 'Sun' or p not in P:
                comb_ok = '❌'; break
            _d = abs(P[p]['longitude'] - sun_lon)
            if _d > 180: _d = 360 - _d
            if _d > 17:
                comb_ok = '❌'; break

    # 行星战争：独立重算火水木金土两两角距，<1° 的对必须恰好入列；胜者照 BPHS 79.9 复核
    _war = chart.get('graha_yuddha', [])
    _pool = ['Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn']
    _pairs = set()
    for _i, _a in enumerate(_pool):
        for _b in _pool[_i + 1:]:
            if _a in P and _b in P:
                _d = abs(P[_a]['longitude'] - P[_b]['longitude']) % 360
                if min(_d, 360 - _d) < 1.0:
                    _pairs.add((_a, _b))
    war_ok = '✅' if ({tuple(w['pair']) for w in _war} == _pairs and all(
        w['winner'] == ('Venus' if 'Venus' in w['pair'] else max(w['pair'], key=lambda n: w['latitude'][n]))
        for w in _war)) else '❌'
    war_str = ', '.join(f"{w['pair'][0]}×{w['pair'][1]} {w['winner']}胜" for w in _war) or '无'

    ay = chart.get('ayanamsa')
    aya_ok = '✅' if isinstance(ay, (int, float)) and 22.0 <= ay <= 25.0 else '❌'

    # Nakshatra ↔ 度数：由经度独立重算 pada 与宿主，比对 chart 内已存值
    nak_ok = '✅'
    for p in P9:
        if p not in P:
            nak_ok = '❌'; break
        nk = P[p].get('nakshatra') or {}
        _lon = P[p]['longitude']
        if (nk.get('pada') != int((_lon % (360/27)) / (360/108)) + 1
                or nk.get('lord') != NAK_LORDS[int(_lon / (360/27))]):
            nak_ok = '❌'; break

    # Chara Karaka：独立按星座内度数降序重排，比对 calc 给出的 DK(7K)
    try:
        _k7 = sorted(['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn'],
                     key=lambda n: P[n]['degree'], reverse=True)
        karaka_ok = '✅' if chart.get('karakas', {}).get('dk_7k') == _k7[6] else '❌'
    except (KeyError, TypeError):
        karaka_ok = '❌'

    # D9 交叉：engine 走"元素起点表 + navamsa 序号"，此处走"9×星座序号"等价式。
    # Lagna 也查：D1 Lagna 由 engine 自算、D9 Lagna 由 PyJHora 算，两边基准若不一致（v1.0 前即如此），
    # 分界附近会一个说 Virgo 一个说 Libra，只查行星发现不了。
    d9 = chart.get('d9', {})
    d9_ok = '✅'
    _d9_lons = {p: P[p]['longitude'] for p in P9 if p in P}
    if chart.get('lagna'):
        _d9_lons['Lagna'] = chart['lagna']['longitude']
    for p in P9 + ['Lagna']:
        if p not in _d9_lons or p not in d9:
            d9_ok = '❌'; break
        _lon = _d9_lons[p]
        if d9[p][1] != (9 * int(_lon / 30) + int((_lon % 30) / (30/9))) % 12:
            d9_ok = '❌'; break

    # Ra-Ke 在 D9：经度恒差 180° ⇒ navamsha 恒差 6 座
    try:
        rake_d9_ok = '✅' if (d9['Ketu'][1] - d9['Rahu'][1]) % 12 == 6 else '❌'
    except (KeyError, TypeError, IndexError):
        rake_d9_ok = '❌'

    lines.append("```")
    lines.append(f" 1. SAV={sav_total}          {sav_ok}")
    lines.append(f" 2. BAV行常量        {bav_ok} {bav_detail}")
    lines.append(f" 3. 行星完整性(10)   {body_ok} {body_count}/10")
    lines.append(f" 4. 度数唯一性        {uniq_ok}")
    lines.append(f" 5. Ra-Ke差180°      {ra_ke_ok}")
    lines.append(f" 6. 逆行标记完整      {retro_ok}")
    lines.append(f" 6b. 燃烧检测        {comb_ok} [{comb_str}]")
    lines.append(f" 6c. 行星战争检测    {war_ok} [{war_str}]")
    lines.append(f" 7. Ayanamsa一致     {aya_ok} True Chitra {ay:.4f}°" if isinstance(ay, (int, float))
                 else f" 7. Ayanamsa一致     {aya_ok} True Chitra")
    lines.append(f" 7c. 盈月/亏月       {phase_str}")
    if chart.get('mercury_nature'):
        lines.append(f" 7e. 水星吉凶        {chart['mercury_nature']['text']}（p1_p12 P1.2 · calc 判，禁手推）")
    lines.append(f" 8. Nakshatra↔度数   {nak_ok}")
    lines.append(f" 9. Chara Karaka排序 {karaka_ok}")
    lines.append(f"10. Vimsottari层级   {dasha_ok} MD={md_count}/AD={ad_count}/PD={pd_count} 连续={dasha_continuous}")
    lines.append(f"11. D9公式交叉       {d9_ok}（经度独立重算比对）")
    lines.append(f"12. Ra-Ke分盘校验    {rake_d9_ok}（D9 恒差6座）")
    lines.append("```\n")
    
    # === 过运 ===
    if transit_data:
        lines.append("## 当前过运位置（Transit Data）\n")
        lines.append(f"> 数据来源：vedic-calculator直接计算")
        lines.append(f"> 提取时间点：{transit_data['date']}\n")
        
        lines.append("### 慢行星过运")
        lines.append("| 行星 | 过运星座 | 过运宫位(从Lagna数) | 说明 |")
        lines.append("|------|---------|-------------------|------|")
        for name in ['Saturn','Jupiter','Rahu','Ketu']:
            t = transit_data['planets'][name]
            lines.append(f"| {name} | {t['sign']} | {t['house']} | {t['cycle']} |")
        lines.append("")
        
        lines.append("### Sade Sati初判")
        lines.append("```")
        ss = transit_data['sade_sati']
        lines.append(f"Moon本命星座: {ss['moon_sign']}")
        lines.append(f"Saturn过运星座: {ss['saturn_sign']}")
        lines.append(f"相对位置: {ss['position']}")
        lines.append(f"Sade Sati状态: {ss['status']}")
        lines.append("```\n")
        
        lines.append("### 双过运触发检查（Saturn-Jupiter Double Transit）")
        lines.append("```")
        lines.append(f"Saturn过运相位覆盖宫位: {transit_data['saturn_covers']}")
        lines.append(f"Jupiter过运相位覆盖宫位: {transit_data['jupiter_covers']}")
        lines.append(f"双过运激活宫位: {transit_data['double_transit']}")
        lines.append("```")

        if transit_data.get('future_ingress'):
            lines.append("")
            lines.append("### 未来过运换座时间表（真实天文计算，未来5年）")
            lines.append("> ⚠️ 报告/QA 中所有未来过运窗口必须引用本表日期，禁止凭记忆推算换座时间。")
            lines.append("> 逆行回跨如实列出（同一边界可能 进→退→再进）。")
            lines.append("")
            lines.append("| 日期 | 行星 | 换座 |")
            lines.append("|------|------|------|")
            for ev in transit_data['future_ingress']:
                lines.append(f"| {ev['date']} | {ev['planet']} | {ev['from_sign']} → {ev['to_sign']} |")
            lines.append("")

    return '\n'.join(lines)
