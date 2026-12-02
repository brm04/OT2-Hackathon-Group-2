from opentrons import protocol_api

metadata = {
    "protocolName": "OT-2 Glycerol Pipetting & Mixing Test (Tn5 Step 5)",
    "author": "ZihaoYang Group2",
    "description": "Reagent-block parameter sweep for 100% glycerol 252 uL prep/mix (P1000) and ~61% glycerol 12.08 uL dispensing (P20)",
}
requirements = {
    "robotType": "OT-2",
    "apiLevel": "2.26",
}

# ==============================================================================
# 可调参数配置区（每次修改数字或注释掉某组字典即可重新上机测试）
# ==============================================================================
WASTE_WELL = "A5"  # 反向移液弃置余量用的废液管（位于 reagent_block）

# 阶段 1：P1000 测试（252 uL 100% 甘油 -> 预装 231 uL 染料水相，总体积 483 uL）
STAGE1_TESTS = [
    {
        "name": "S1_Fast_Fwd", "src": "A1", "dst": "B1",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 100.0, "disp_rate": 100.0, "blow_rate": 100.0,
        "asp_delay": 1.0, "disp_delay": 1.0, "retract_speed": 40.0,
        "push_out": 0.0, "blow_out": True, "touch_tip": False,
        "mix_reps": 5, "mix_vol": 300.0, "mix_rate": 100.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,  # 单高度混匀基线
    },
    {
        "name": "S1_Slow_Fwd_Blow", "src": "A1", "dst": "B2",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 30.0, "disp_rate": 25.0, "blow_rate": 25.0,
        "asp_delay": 3.0, "disp_delay": 3.0, "retract_speed": 15.0,
        "push_out": 15.0, "blow_out": True, "touch_tip": True,
        "mix_reps": 10, "mix_vol": 300.0, "mix_rate": 50.0, "mix_delay": 1.0,
        "mix_asp_z": 2.0, "mix_disp_z": 9.0,  # 管底吸 -> 中上层吐，消除沉底分层
    },
    {
        "name": "S1_UltraSlow_Fwd", "src": "A2", "dst": "B3",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 15.0, "disp_rate": 15.0, "blow_rate": 15.0,
        "asp_delay": 5.0, "disp_delay": 5.0, "retract_speed": 10.0,
        "push_out": 20.0, "blow_out": True, "touch_tip": True,
        "mix_reps": 12, "mix_vol": 320.0, "mix_rate": 30.0, "mix_delay": 1.5,
        "mix_asp_z": 2.0, "mix_disp_z": 9.0,
    },
    {
        "name": "S1_Reverse_NoBlow", "src": "A2", "dst": "B4",
        "vol": 252.0, "reverse_ul": 60.0,  # 反向移液：吸 312 uL，仅吐 252 uL，余量排入 A5
        "asp_rate": 25.0, "disp_rate": 25.0, "blow_rate": 25.0,
        "asp_delay": 4.0, "disp_delay": 3.0, "retract_speed": 10.0,
        "push_out": 0.0, "blow_out": False, "touch_tip": True,
        "mix_reps": 10, "mix_vol": 300.0, "mix_rate": 40.0, "mix_delay": 1.0,
        "mix_asp_z": 2.0, "mix_disp_z": 9.0,
    },
]

# 阶段 2：P20 测试（从 A3 吸 12.08 uL ~61% 甘油染料 Master Mix -> 预装 188 uL 清水）
STAGE2_TESTS = [
    {
        "name": "S2_Std_Fwd", "src": "A3", "dsts": ["C1", "C2", "C3"],
        "vol": 12.08, "reverse_ul": 0.0,
        "asp_rate": 7.56, "disp_rate": 7.56, "blow_rate": 7.56,
        "asp_delay": 0.0, "disp_delay": 0.0, "retract_speed": 40.0,
        "push_out": 0.0, "blow_out": True, "touch_tip": False,
        "mix_reps": 3, "mix_vol": 15.0, "mix_rate": 7.56, "mix_delay": 0.0,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {
        "name": "S2_Slow_Push", "src": "A3", "dsts": ["C4", "C5", "C6"],
        "vol": 12.08, "reverse_ul": 0.0,
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 2.0, "disp_delay": 2.0, "retract_speed": 15.0,
        "push_out": 2.0, "blow_out": False, "touch_tip": True,  # 关 blow_out 防 Triton 起泡
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 4.0,
    },
    {
        "name": "S2_Slow_Blow", "src": "A3", "dsts": ["D1", "D2", "D3"],
        "vol": 12.08, "reverse_ul": 0.0,
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 2.0, "disp_delay": 2.0, "retract_speed": 15.0,
        "push_out": 0.0, "blow_out": True, "touch_tip": True,
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 4.0,
    },
    {
        "name": "S2_Reverse", "src": "A3", "dsts": ["D4", "D5", "D6"],
        "vol": 12.08, "reverse_ul": 3.0,  # 反向移液：吸 15.08 uL，仅吐 12.08 uL，余量排入 A5
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 2.0, "disp_delay": 2.0, "retract_speed": 15.0,
        "push_out": 0.0, "blow_out": False, "touch_tip": True,
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 4.0,
    },
]


def run(protocol: protocol_api.ProtocolContext) -> None:
    # --------------------------------------------------------------------------
    # 1. 保留 Labware Definition.py 的完整槽位与硬件定义（仅修复第 28 行并注释降温）
    # --------------------------------------------------------------------------
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "7")
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", "11")
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    # Reagent block（本测试所有移液操作均在此槽位完成）
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "8")

    # Heat block（修复：96 孔铝块在 9.0.0 中必须作为 adapter 加载在 PCR 板下方）
    heat_block = protocol.load_module("temperatureModuleV2", "9")
    PCR_block = heat_block.load_labware(
        "opentrons_96_wellplate_200ul_pcr_full_skirt",
        label="200uL Block",
        adapter="opentrons_96_well_aluminum_block",
    )

    # Cold block（测试阶段注释掉 set_temperature(4)，避免开机干等降温）
    cold_block = protocol.load_module("temperatureModuleV2", "1")
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "1.5mL Block")
    # cold_block.set_temperature(4)

    # Work block
    work_block = protocol.load_labware("opentrons_24_tuberack_eppendorf_1.5ml_safelock_snapcap", "3")

    # 声明试剂可视化标注（方便在 Opentrons App 核对加样位置与初始体积）
    liq_gly100 = protocol.define_liquid("100%_Glycerol", "Pure glycerol stock", "#F4A261")
    liq_mix61 = protocol.define_liquid("~61%_Glycerol Dye Mix", "Pre-mixed dyed Master Mix", "#2A9D8F")
    liq_aq_dye = protocol.define_liquid("Dyed Aqueous Buffer", "231 uL buffer + dye", "#457B9D")
    liq_water = protocol.define_liquid("Nuclease-free Water", "188 uL diluent for OD readout", "#A8DADC")
    reagent_block.load_liquid(["A1", "A2"], 750, liq_gly100)
    reagent_block.load_liquid(["A3"], 500, liq_mix61)
    reagent_block.load_liquid(["B1", "B2", "B3", "B4"], 231, liq_aq_dye)
    reagent_block.load_liquid(
        ["C1", "C2", "C3", "C4", "C5", "C6", "D1", "D2", "D3", "D4", "D5", "D6"],
        188,
        liq_water,
    )

    waste = reagent_block[WASTE_WELL]

    # --------------------------------------------------------------------------
    # 2. 扁平化执行函数：吸取 -> 延迟 -> 慢提 -> 吐液 -> 排残/吹打 -> 双高度混匀
    # --------------------------------------------------------------------------
    def run_single_test(pip: protocol_api.InstrumentContext, t: dict, dst_name: str) -> None:
        src = reagent_block[t["src"]]
        dst = reagent_block[dst_name]
        is_rev = t["reverse_ul"] > 0

        protocol.comment(f"[{t['name']}] {t['src']} -> {dst_name} | vol={t['vol']}uL rev={t['reverse_ul']}uL")
        pip.pick_up_tip()

        # 吸取目标体积（反向移液时多吸 reverse_ul 余量）
        pip.aspirate(t["vol"] + t["reverse_ul"], src.bottom(z=2.0), flow_rate=t["asp_rate"])
        if t["asp_delay"] > 0:
            protocol.delay(seconds=t["asp_delay"])
        pip.move_to(src.top(2), speed=t["retract_speed"])  # 慢速提离液面，减少外壁拉丝

        # 吐出目标体积（仅非反向移液且 push_out > 0 时启用过推，避免 API 报错）
        push_arg = t["push_out"] if (not is_rev and t["push_out"] > 0) else None
        pip.dispense(t["vol"], dst.bottom(z=2.0), flow_rate=t["disp_rate"], push_out=push_arg)
        if t["disp_delay"] > 0:
            protocol.delay(seconds=t["disp_delay"])

        if not is_rev:
            # 正向移液：API 2.26 需先设置 flow_rate.blow_out 再调 blow_out()
            if t["blow_out"]:
                pip.flow_rate.blow_out = t["blow_rate"]
                pip.blow_out(dst.top(-2))
            if t["touch_tip"]:
                pip.touch_tip(dst, v_offset=-2, speed=20)
        else:
            # 反向移液：慢提离开目的管 -> 将余量排入 A5 废液管 -> 换新枪头再混匀
            pip.move_to(dst.top(2), speed=t["retract_speed"])
            if t["touch_tip"]:
                pip.touch_tip(dst, v_offset=-2, speed=20)
            pip.dispense(t["reverse_ul"], waste.top(-2), flow_rate=t["disp_rate"])
            pip.flow_rate.blow_out = t["blow_rate"]
            pip.blow_out(waste.top(-2))
            pip.drop_tip()
            if t["mix_reps"] > 0:
                pip.pick_up_tip()

        # 双高度循环混匀（底吸 -> 中上层吐，打散高密度甘油沉底分层）
        if t["mix_reps"] > 0:
            for _ in range(t["mix_reps"]):
                pip.aspirate(t["mix_vol"], dst.bottom(z=t["mix_asp_z"]), flow_rate=t["mix_rate"])
                if t["mix_delay"] > 0:
                    protocol.delay(seconds=t["mix_delay"])
                pip.dispense(t["mix_vol"], dst.bottom(z=t["mix_disp_z"]), flow_rate=t["mix_rate"])
                if t["mix_delay"] > 0:
                    protocol.delay(seconds=t["mix_delay"])
            pip.move_to(dst.top(2), speed=t["retract_speed"])
            if t["touch_tip"]:
                pip.touch_tip(dst, v_offset=-2, speed=20)

        pip.drop_tip()

    # --------------------------------------------------------------------------
    # 3. 依次运行阶段 1（P1000）与阶段 2（P20）全部测试组合
    # --------------------------------------------------------------------------
    for test in STAGE1_TESTS:
        run_single_test(p1000, test, test["dst"])

    for test in STAGE2_TESTS:
        for dst_well in test["dsts"]:
            run_single_test(p20, test, dst_well)
