from opentrons import protocol_api

metadata = {
    "protocolName": "OT-2 Glycerol Pipetting & Mixing Test (Tn5 Step 5)",
    "author": "ZihaoYang Group2",
    "description": "Reagent-block parameter sweep for 100%_glycerol 252 uL prep/mix (P1000) and ~61%_glycerol 12.08 uL dispensing (P20)",
}
requirements = {
    "robotType": "OT-2",
    "apiLevel": "2.26",
}

# Stage 1: P1000 tests (252 uL 100% glycerol dye mix -> 231 uL dyed aqueous buffer)
STAGE1_TESTS = [
    {
        "name": "S1_Fast_Fwd", "src": "A1", "dst": "B1",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 100.0, "disp_rate": 100.0, "blow_rate": 100.0,
        "asp_delay": 1.0, "disp_delay": 1.0, "retract_speed": 40.0,
        "push_out": 0.0, "blow_out": True, "touch_tip": False,
        "mix_reps": 5, "mix_vol": 300.0, "mix_rate": 100.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {
        "name": "S1_Slow_Fwd_Blow", "src": "A1", "dst": "B2",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 30.0, "disp_rate": 25.0, "blow_rate": 25.0,
        "asp_delay": 3.0, "disp_delay": 3.0, "retract_speed": 15.0,
        "push_out": 15.0, "blow_out": True, "touch_tip": True,
        "mix_reps": 10, "mix_vol": 300.0, "mix_rate": 50.0, "mix_delay": 1.0,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {
        "name": "S1_UltraSlow_Fwd", "src": "A2", "dst": "B3",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 15.0, "disp_rate": 15.0, "blow_rate": 15.0,
        "asp_delay": 5.0, "disp_delay": 5.0, "retract_speed": 10.0,
        "push_out": 20.0, "blow_out": True, "touch_tip": True,
        "mix_reps": 12, "mix_vol": 300.0, "mix_rate": 30.0, "mix_delay": 1.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {
        "name": "S1_Reverse_NoBlow", "src": "A2", "dst": "B4",
        "vol": 252.0, "reverse_ul": 60.0,
        "asp_rate": 25.0, "disp_rate": 25.0, "blow_rate": 25.0,
        "asp_delay": 4.0, "disp_delay": 3.0, "retract_speed": 10.0,
        "push_out": 0.0, "blow_out": False, "touch_tip": True,
        "mix_reps": 10, "mix_vol": 300.0, "mix_rate": 40.0, "mix_delay": 1.0,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
]

# Stage 2: P20 tests (aspirating 24 uL 60% glycerol dye Master Mix from A3 -> dispensing into pre-filled 12 uL water)
STAGE2_TESTS = [
    {
        "name": "S2_Std_Fwd", "src": "A3", "dsts": ["C1", "C2", "C3"],
        "vol": 24.0, "reverse_ul": 0.0,
        "asp_rate": 7.56, "disp_rate": 7.56, "blow_rate": 7.56,
        "asp_delay": 0.0, "disp_delay": 0.0, "retract_speed": 40.0,
        "push_out": 0.0, "blow_out": True, "touch_tip": False,
        "mix_reps": 3, "mix_vol": 15.0, "mix_rate": 7.56, "mix_delay": 0.0,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {
        "name": "S2_Slow_Push", "src": "A3", "dsts": ["C4", "C5", "C6"],
        "vol": 24.0, "reverse_ul": 0.0,
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 2.0, "disp_delay": 2.0, "retract_speed": 15.0,
        "push_out": 2.0, "blow_out": False, "touch_tip": True,  # 关 blow_out 防 Triton 起泡
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {
        "name": "S2_Slow_Blow", "src": "A3", "dsts": ["D1", "D2", "D3"],
        "vol": 24.0, "reverse_ul": 0.0,
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 2.0, "disp_delay": 2.0, "retract_speed": 15.0,
        "push_out": 0.0, "blow_out": True, "touch_tip": True,
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {
        "name": "S2_Reverse", "src": "A3", "dsts": ["D4", "D5", "D6"],
        "vol": 24.0, "reverse_ul": 3.0,  # 反向移液：吸 27.0 uL，仅吐 24.0 uL，余量排入 A5
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 2.0, "disp_delay": 2.0, "retract_speed": 15.0,
        "push_out": 0.0, "blow_out": False, "touch_tip": True,
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
]


def run(protocol: protocol_api.ProtocolContext):

    # tipracks and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "7")
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", "11")
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    # Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "8")

    # Visualize liquids
    Gly100 = protocol.define_liquid("100%_Glycerol")
    Glymix = protocol.define_liquid("Glycerol Dye Mix")
    BufGly100 = protocol.define_liquid("Dyed Aqueous Buffer", "231 uL buffer + dye", "#457B9D")
    BufGlymix = protocol.define_liquid("Nuclease-free Water", "188 uL diluent for OD readout", "#A8DADC")
    reagent_block.load_liquid(["A1", "A2"], 750, Gly100)
    reagent_block.load_liquid(["A3"], 500, Glymix)
    reagent_block.load_liquid(["B1", "B2", "B3", "B4"], 231, BufGly100)
    reagent_block.load_liquid(["C1", "C2", "C3", "C4", "C5", "C6", "D1", "D2", "D3", "D4", "D5", "D6"], 12, BufGlymix)

    # waste well for reverse pipetting
    waste = reagent_block["A5"]

    # Single test function for both stages, with parameterized pipette and test dict
    def run_single_test(pip: protocol_api.InstrumentContext, t: dict, dst_name: str) -> None:
        src = reagent_block[t["src"]]
        dst = reagent_block[dst_name]
        is_rev = t["reverse_ul"] > 0

        protocol.comment(f"[{t['name']}] {t['src']} -> {dst_name} | vol={t['vol']}uL rev={t['reverse_ul']}uL")
        pip.pick_up_tip()

        # aspirate target volume
        pip.aspirate(t["vol"] + t["reverse_ul"], src.bottom(z=2.0), flow_rate=t["asp_rate"])
        if t["asp_delay"] > 0:
            protocol.delay(seconds=t["asp_delay"])
        pip.move_to(src.top(2), speed=t["retract_speed"]) #slowly retract from source well to avoid splashing

        # dispense target volume
        push_arg = t["push_out"] if (not is_rev and t["push_out"] > 0) else None
        pip.dispense(t["vol"], dst.bottom(z=2.0), flow_rate=t["disp_rate"], push_out=push_arg)
        if t["disp_delay"] > 0:
            protocol.delay(seconds=t["disp_delay"])

        if not is_rev:
            if t["blow_out"]:
                pip.flow_rate.blow_out = t["blow_rate"]
                pip.blow_out(dst.top(-2))
            if t["touch_tip"]:
                pip.touch_tip(dst, v_offset=-2, speed=20)
        else:
            pip.move_to(dst.top(2), speed=t["retract_speed"])
            if t["touch_tip"]:
                pip.touch_tip(dst, v_offset=-2, speed=20)
            pip.dispense(t["reverse_ul"], waste.top(-2), flow_rate=t["disp_rate"])
            pip.flow_rate.blow_out = t["blow_rate"]
            pip.blow_out(waste.top(-2))
            pip.drop_tip()
            if t["mix_reps"] > 0:
                pip.pick_up_tip()

        # mixing in destination well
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

    #Run all tests in STAGE1_TESTS and STAGE2_TESTS

    for test in STAGE1_TESTS:
        run_single_test(p1000, test, test["dst"])

    for test in STAGE2_TESTS:
        for dst_well in test["dsts"]:
            run_single_test(p20, test, dst_well)
