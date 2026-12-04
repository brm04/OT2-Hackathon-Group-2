from opentrons import protocol_api

metadata = {
    "protocolName": "OT-2 Glycerol Pipetting & Mixing Test (Tn5 Step 5)",
    "author": "ZihaoYang Group2",
    "description": "Reagent-block parameter sweep, refined from Stage 0 volume-check results, for 100%_glycerol 252 uL prep/mix (P1000) and ~60%_glycerol mix 16 uL into 8 uL water, 2:1 (P20)",
}
requirements = {
    "robotType": "OT-2",
    "apiLevel": "2.26",
}

# Stage 0 results (gravimetric volume check, dispense into empty tubes):
#   P1000: UltraSlow_Fwd closest to target, then Slow_Fwd_Blow and Reverse_NoBlow; Fast_Fwd far off.
#   P20:   Std_Fwd no result; Slow_Push 17 / 16 uL (good); Slow_Blow 32 uL; Reverse 28 uL.
# Fast methods are out for glycerol. Stage 1 and 2 now vary parameters around the best method
# for each pipette (P1000: UltraSlow_Fwd; P20: Slow_Push), with the Stage 0 winner as baseline.

# Stage 1: P1000 tests (252 uL 100% glycerol dye mix -> 231 uL dyed aqueous buffer)
# P1000 tip height above the tube bottom (mm). The wide P1000 tip wedges into the conical
# bottom of a 1.5 mL tube at 2 mm and seals it; aspirating viscous glycerol then builds a
# vacuum that holds the tube on the tip and lifts it out of the rack. 5 mm keeps a gap.
P1000_Z = 5.0

# Drip height (mm below the tube rim). Instead of retracting above the tube and wiping the tip
# on the wall (touch_tip), the tip moves straight up, stays inside the tube above the liquid,
# and holds for "drip_delay" seconds so glycerol on the outside of the tip runs back down.
DRIP_BELOW_RIM = 5.0

STAGE1_TESTS = [
    {   # Stage 0 winner, repeated as the baseline
        "name": "S1_UltraSlow_Fwd", "src": "A1", "dst": "B1",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 15.0, "disp_rate": 15.0, "blow_rate": 15.0,
        "asp_delay": 5.0, "disp_delay": 5.0, "retract_speed": 10.0,
        "push_out": 20.0, "blow_out": True, "drip_delay": 5.0,
        "mix_reps": 12, "mix_vol": 300.0, "mix_rate": 30.0, "mix_delay": 1.5,
        "asp_z": P1000_Z, "disp_z": P1000_Z,
        "mix_asp_z": P1000_Z, "mix_disp_z": P1000_Z,
    },
    {   # even slower, longer settle times: does more time improve on the winner?
        "name": "S1_UltraSlow_LongDelay", "src": "A2", "dst": "B2",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 10.0, "disp_rate": 10.0, "blow_rate": 10.0,
        "asp_delay": 8.0, "disp_delay": 8.0, "retract_speed": 5.0,
        "push_out": 20.0, "blow_out": True, "drip_delay": 5.0,
        "mix_reps": 12, "mix_vol": 300.0, "mix_rate": 20.0, "mix_delay": 2.0,
        "asp_z": P1000_Z, "disp_z": P1000_Z,
        "mix_asp_z": P1000_Z, "mix_disp_z": P1000_Z,
    },
    {   # winner without blow-out: push-out alone, avoids blowing air/bubbles through glycerol
        "name": "S1_UltraSlow_NoBlow", "src": "A4", "dst": "B3",
        "vol": 252.0, "reverse_ul": 0.0,
        "asp_rate": 15.0, "disp_rate": 15.0, "blow_rate": 15.0,
        "asp_delay": 5.0, "disp_delay": 5.0, "retract_speed": 10.0,
        "push_out": 20.0, "blow_out": False, "drip_delay": 5.0,
        "mix_reps": 12, "mix_vol": 300.0, "mix_rate": 30.0, "mix_delay": 1.5,
        "asp_z": P1000_Z, "disp_z": P1000_Z,
        "mix_asp_z": P1000_Z, "mix_disp_z": P1000_Z,
    },
    {   # reverse pipetting (Stage 0 runner-up) at the winner's ultra-slow rates
        "name": "S1_UltraSlow_Reverse", "src": "A6", "dst": "B4",
        "vol": 252.0, "reverse_ul": 40.0,
        "asp_rate": 15.0, "disp_rate": 15.0, "blow_rate": 15.0,
        "asp_delay": 5.0, "disp_delay": 5.0, "retract_speed": 10.0,
        "push_out": 0.0, "blow_out": False, "drip_delay": 5.0,
        "mix_reps": 12, "mix_vol": 300.0, "mix_rate": 30.0, "mix_delay": 1.5,
        "asp_z": P1000_Z, "disp_z": P1000_Z,
        "mix_asp_z": P1000_Z, "mix_disp_z": P1000_Z,
    },
]

# Stage 2: P20 tests (2:1 mix: 16 uL ~60% glycerol dye Master Mix from A3 -> pre-filled 8 uL water, 24 uL final)
# Blow-out and reverse both over-delivered in Stage 0 (32 / 28 uL), so every test here is
# forward pipetting with push-out and no blow-out (also avoids Triton foaming).
STAGE2_TESTS = [
    {   # Stage 0 winner (17 / 16 uL), repeated as the baseline
        "name": "S2_Slow_Push", "src": "A3", "dsts": ["C1", "C2", "C3"],
        "vol": 16.0, "reverse_ul": 0.0,
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 2.0, "disp_delay": 2.0, "retract_speed": 15.0,
        "push_out": 2.0, "blow_out": False, "drip_delay": 3.0,
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {   # smaller push-out: the winner ran ~1 uL high on one replicate
        "name": "S2_Slow_LowPush", "src": "A3", "dsts": ["C4", "C5", "C6"],
        "vol": 16.0, "reverse_ul": 0.0,
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 2.0, "disp_delay": 2.0, "retract_speed": 15.0,
        "push_out": 1.0, "blow_out": False, "drip_delay": 3.0,
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {   # slower rates and retract: tighter replicates?
        "name": "S2_Slower_Push", "src": "A3", "dsts": ["D1", "D2", "D3"],
        "vol": 16.0, "reverse_ul": 0.0,
        "asp_rate": 1.0, "disp_rate": 1.0, "blow_rate": 2.0,
        "asp_delay": 3.0, "disp_delay": 3.0, "retract_speed": 10.0,
        "push_out": 2.0, "blow_out": False, "drip_delay": 3.0,
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 2.0, "mix_delay": 1.0,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
    {   # winner's rates with longer settle delays and a very slow retract
        "name": "S2_Slow_Push_LongDelay", "src": "A3", "dsts": ["D4", "D5", "D6"],
        "vol": 16.0, "reverse_ul": 0.0,
        "asp_rate": 2.0, "disp_rate": 1.5, "blow_rate": 2.0,
        "asp_delay": 4.0, "disp_delay": 4.0, "retract_speed": 5.0,
        "push_out": 2.0, "blow_out": False, "drip_delay": 3.0,
        "mix_reps": 5, "mix_vol": 15.0, "mix_rate": 3.0, "mix_delay": 0.5,
        "mix_asp_z": 2.0, "mix_disp_z": 2.0,
    },
]


def run(protocol: protocol_api.ProtocolContext):

    # tipracks and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "11")
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", "9")
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    # Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "8")

    # Visualize liquids
    Gly100 = protocol.define_liquid("100%_Glycerol")
    Glymix = protocol.define_liquid("Glycerol Dye Mix")
    BufGly100 = protocol.define_liquid("Dyed Aqueous Buffer", "231 uL buffer + dye", "#457B9D")
    BufGlymix = protocol.define_liquid("Nuclease-free Water", "8 uL water (1 part) for 2:1 glycerol mix", "#A8DADC")
    reagent_block.load_liquid(["A1", "A2", "A4", "A6"], 750, Gly100)
    reagent_block.load_liquid(["A3"], 500, Glymix)
    reagent_block.load_liquid(["B1", "B2", "B3", "B4"], 231, BufGly100)
    reagent_block.load_liquid(["C1", "C2", "C3", "C4", "C5", "C6", "D1", "D2", "D3", "D4", "D5", "D6"], 8, BufGlymix)

    # waste well for reverse pipetting
    waste = reagent_block["A5"]

    # Lift the tip straight up inside the well (same x/y), above the liquid, and hold so
    # glycerol clinging to the tip drips back into the same tube.
    def lift_and_drip(pip: protocol_api.InstrumentContext, well, t: dict) -> None:
        pip.move_to(well.bottom(z=well.depth - DRIP_BELOW_RIM), speed=t["retract_speed"])
        if t["drip_delay"] > 0:
            protocol.delay(seconds=t["drip_delay"])

    # Single test function for both stages, with parameterized pipette and test dict
    def run_single_test(pip: protocol_api.InstrumentContext, t: dict, dst_name: str) -> None:
        src = reagent_block[t["src"]]
        dst = reagent_block[dst_name]
        is_rev = t["reverse_ul"] > 0
        do_mix = t["mix_reps"] > 0

        protocol.comment(f"[{t['name']}] {t['src']} -> {dst_name} | vol={t['vol']}uL rev={t['reverse_ul']}uL")
        pip.pick_up_tip()

        # aspirate target volume
        pip.aspirate(t["vol"] + t["reverse_ul"], src.bottom(z=t.get("asp_z", 2.0)), flow_rate=t["asp_rate"])
        if t["asp_delay"] > 0:
            protocol.delay(seconds=t["asp_delay"])
        lift_and_drip(pip, src, t)

        # dispense target volume
        push_arg = t["push_out"] if (not is_rev and t["push_out"] > 0) else None
        pip.dispense(t["vol"], dst.bottom(z=t.get("disp_z", 2.0)), flow_rate=t["disp_rate"], push_out=push_arg)
        if t["disp_delay"] > 0:
            protocol.delay(seconds=t["disp_delay"])

        if not is_rev:
            if t["blow_out"]:
                pip.flow_rate.blow_out = t["blow_rate"]
                pip.blow_out(dst.top(-2))
            lift_and_drip(pip, dst, t)
        else:
            lift_and_drip(pip, dst, t)
            pip.dispense(t["reverse_ul"], waste.top(-2), flow_rate=t["disp_rate"])
            pip.flow_rate.blow_out = t["blow_rate"]
            pip.blow_out(waste.top(-2))
            pip.drop_tip()
            if do_mix:
                pip.pick_up_tip()

        # mixing in destination well
        if do_mix:
            for _ in range(t["mix_reps"]):
                pip.aspirate(t["mix_vol"], dst.bottom(z=t["mix_asp_z"]), flow_rate=t["mix_rate"])
                if t["mix_delay"] > 0:
                    protocol.delay(seconds=t["mix_delay"])
                pip.dispense(t["mix_vol"], dst.bottom(z=t["mix_disp_z"]), flow_rate=t["mix_rate"])
                if t["mix_delay"] > 0:
                    protocol.delay(seconds=t["mix_delay"])
            lift_and_drip(pip, dst, t)

        if pip.has_tip:
            pip.drop_tip()

    #Run all tests in STAGE1_TESTS and STAGE2_TESTS

    for test in STAGE1_TESTS:
        run_single_test(p1000, test, test["dst"])

    for test in STAGE2_TESTS:
        for dst_well in test["dsts"]:
            run_single_test(p20, test, dst_well)
