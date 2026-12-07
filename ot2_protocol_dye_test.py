from opentrons import protocol_api
from opentrons import types
import csv

metadata = {
    "protocolName": "Enzyme-antibody conjugation - DYE TEST MODE",
    "description": "Same liquid handling as the production protocol, with dyes standing in for "
    "reagents, short incubations, selectable modules and extra QC wells for plate-reader readout.",
    "author": "Group 2",
}

requirements = {"robotType": "OT-2", "apiLevel": "2.26"}

# TEST SETTINGS =============================================================
# TEST_MODE = True: temperature modules are never set, incubation pauses become
# short delays, extra QC aliquots are taken for plate-reader readout, and pause
# messages say what to preload.
# TEST_MODE = False: behaves like the production protocol.
TEST_MODE = True

# Which modules to run, in order. Run one module at a time for clean numbers,
# e.g. ["0"], ["1", "2"], ["4"], ["5"]. If a module runs without the one
# before it, the robot pauses and tells you what to preload.
#   "0" antibody working solutions      "1" linker mix
#   "2" linker -> antibody              "3" top-up + transfer + QC row G
#   "4" Tn5-1 (0.88 uL) + QC row H      "5" dimerisation master mix
RUN_STEPS = ["0", "1", "2", "3", "4", "5"]

# Incubation length in test mode (minutes). 0 = skip. Set to the real time
# (120 for step 1, 60 for steps 4 and 5) to measure evaporation.
TEST_INCUBATION_MIN = 0

# Dye stand-ins: fluorescence only (fluorescein, rhodamine B, coumarin 30).
# Fluorescein carries every single-dye test; rhodamine B is the second channel
# wherever two liquids must be told apart; coumarin 30 is optional (glycerol).
# Read everything in a black plate, diluted in the buffer your fluorescein
# standard curve was made in (fluorescein signal depends strongly on pH).
DYE = {
    "antibody": "Fluorescein (ex485/em520)",
    "linker1": "Fluorescein (ex485/em520)",
    "linker2": "Rhodamine B (ex550/em580)",
    "tn5_1": "Fluorescein (ex485/em520)",
    "annealing_buffer": "No dye (checked by mass)",
    "glycerol": "Glycerol + optional trace coumarin 30 (ex405/em485)",
    "adapter_mix": "Rhodamine B (ex550/em580)",
    "tn5_2": "Fluorescein (ex485/em520)",
    "water": "Water (no dye)",
}
# Step 5 can only tag up to 3 of its 5 components per run. To test another
# component with fluorescein, swap the labels above, preload accordingly and
# set the matching component in the sheet's Step 5 tab.

# Extra QC wells used in TEST_MODE (Bio-Rad PCR plate on slot 7)
#   B1-B3  master mix triplicate (step 5)      C1-C12 tubes after step 5
#   D1-D3  linker mix triplicate (step 1)      E1-E12 working solutions (step 0)
#   F1-F12 tubes after linker added (step 2)   G / H  production QC (steps 3, 4)

# One row per antibody, in sample order (Ab1, Ab2, ...). `source_tube` is the
# stock tube position (rows A-B) in the slot 1 cold block; its working solution
# is made two rows down in the same column (A1 -> C1, B6 -> D6).
# DYE TEST: fill every stock tube with the SAME fluorescein solution and
# leave these concentrations as they are. Each working tube should then hold
# (Ab_vol / 7) of the stock dye concentration - see the run log / analysis sheet.
ANTIBODY_STOCKS_CSV = """
source_tube,concentration_mg_per_mL
A1,1.0
A2,1.1
A3,1.2
A4,1.3
A5,1.4
A6,1.5
B1,1.6
B2,1.7
B3,1.8
B4,1.9
B5,2.0
B6,2.1
"""

# Fixed constants
HOT_TEMP_C = 37
ROOM_TEMP_C = 22
COLD_TEMP_C = 4

LINKER1_RATIO = 10
LINKER2_RATIO = 1
LINKER_UL_PER_UG_ANTIBODY = 1.0
LINKER_OVERAGE = 1.1

DIMER_RECIPE_UL = {
    "water": 0.26,
    "annealing_buffer": 5.5,
    "glycerol": 12.6,
    "adapter_mix": 3.56,
    "tn5_2": 2.23,
}
ENZYME_COMPLEX_UL = 11.88

ANTIBODY_WORKING_UG = 3
ANTIBODY_WORKING_UL = 7
ANTIBODY_WORKING_MG_PER_ML = ANTIBODY_WORKING_UG / ANTIBODY_WORKING_UL
NUM_ANTIBODIES = 12

SAMPLE_VOL_UL = 10.0
TOPUP_TOTAL_UL = 500.0
TOPUP_ADD_UL = TOPUP_TOTAL_UL - SAMPLE_VOL_UL
QC_ALIQUOT_UL = 2.0
TN5_VOL_UL = 0.88
INCUBATION_MINUTES = 60

TOPUP_ASP_UL_S = 200.0
TOPUP_DISP_UL_S = 200.0
BLOWOUT_UL_S = 75.0
TOPUP_DELAY_SEC = 2.0
TOPUP_MIX_REPS = 5
TOPUP_MIX_VOL_UL = 200.0
TOPUP_MIX_RATE = 1.0

# Glycerol liquid-handling settings per pipette and glycerol %
#   asp/disp = flow rate (µL/s), asp_delay/disp_delay = s,
#   withdraw = tip withdrawal speed (mm/s), blowout = µL/s. Touch tip: No.
GLYCEROL_SETTINGS = {
    "p20": {
        10: dict(asp=6.804, asp_delay=2,  withdraw=5, disp=6.804, disp_delay=2,  blowout=0.5),
        90: dict(asp=5.292, asp_delay=7,  withdraw=2, disp=5.292, disp_delay=7,  blowout=0.5),
        99: dict(asp=3.78,  asp_delay=10, withdraw=2, disp=3.78,  disp_delay=10, blowout=0.5),
    },
    "p1000": {
        10: dict(asp=247.05, asp_delay=2,  withdraw=30, disp=247.05, disp_delay=2,  blowout=75),
        50: dict(asp=247.05, asp_delay=3,  withdraw=30, disp=247.05, disp_delay=3,  blowout=75),
        90: dict(asp=164.7,  asp_delay=10, withdraw=3,  disp=109.8,  disp_delay=10, blowout=15),
        99: dict(asp=41.175, asp_delay=20, withdraw=1,  disp=19.215, disp_delay=20, blowout=5),
    },
}


def glycerol_mix(protocol, pipette, s, reps, vol, well, z=2.0):
    """Mix in place using one GLYCEROL_SETTINGS profile (tip stays in liquid)."""
    for _ in range(reps):
        pipette.aspirate(vol, well.bottom(z), flow_rate=s["asp"])
        protocol.delay(seconds=s["asp_delay"])
        pipette.dispense(vol, well.bottom(z), flow_rate=s["disp"])
        protocol.delay(seconds=s["disp_delay"])


def glycerol_transfer(protocol, pipette, s, vol, src, dest, src_z=2.0, dest_z=2.0, mix_after=None):
    """Viscous transfer using one GLYCEROL_SETTINGS profile.
    mix_after = (reps, vol, settings) to mix in dest before withdrawing. No touch tip."""
    pipette.aspirate(vol, src.bottom(src_z), flow_rate=s["asp"])
    protocol.delay(seconds=s["asp_delay"])
    pipette.move_to(src.top(2), speed=s["withdraw"])
    pipette.dispense(vol, dest.bottom(dest_z), flow_rate=s["disp"])
    protocol.delay(seconds=s["disp_delay"])
    withdraw = s["withdraw"]
    if mix_after:
        reps, mix_vol, mix_s = mix_after
        glycerol_mix(protocol, pipette, mix_s, reps, mix_vol, dest, dest_z)
        withdraw = mix_s["withdraw"]
    pipette.move_to(dest.top(2), speed=withdraw)
    old_blowout = pipette.flow_rate.blow_out
    pipette.flow_rate.blow_out = (mix_after[2] if mix_after else s)["blowout"]
    pipette.blow_out(dest.top(-2))
    pipette.flow_rate.blow_out = old_blowout


BOTTOM_MM = 2.0
BOTTOM_SMALL_MM = 0.5
# Extra height (mm) added to every work_block (slot 3) tip position: the tubes
# there sit higher than the rack definition, so the tip was hitting the bottom.
# Increase if the tip still touches; decrease if it fails to reach low volumes.
WORK_BLOCK_Z_OFFSET_MM = 2.0
P20_SLOW = 4.0
MIX_REPS = 5
MIX_VOL_UL = 8.0


def run(protocol: protocol_api.ProtocolContext):
    for s in RUN_STEPS:
        if s not in ("0", "1", "2", "3", "4", "5"):
            raise ValueError(f"Unknown step '{s}' in RUN_STEPS")

    def runs(step):
        return step in RUN_STEPS

    def standalone(step):
        """True when this step runs but the one before it does not (needs preloading)."""
        prev = str(int(step) - 1)
        return runs(step) and step != "0" and not runs(prev)

    def set_temp(module, celsius):
        """Set a temperature module, except in TEST_MODE (dyes don't need it, and it saves waiting)."""
        if TEST_MODE:
            protocol.comment(f"TEST: skipping temperature set ({celsius} °C)")
        else:
            module.set_temperature(celsius)

    def incubate(production_msg):
        if not TEST_MODE:
            protocol.pause(production_msg)
        elif TEST_INCUBATION_MIN > 0:
            protocol.comment(f"TEST: incubating {TEST_INCUBATION_MIN} min instead of a manual pause")
            protocol.delay(minutes=TEST_INCUBATION_MIN)
        else:
            protocol.comment("TEST: incubation skipped")

    def qc_aliquot(src, dest, mix_first=True, z_offset=0.0):
        """2 uL from src to a PCR-plate well (fresh tip). Pass z_offset=WORK_BLOCK_Z_OFFSET_MM
        when src is on the work block (slot 3)."""
        p20.pick_up_tip()
        if mix_first:
            p20.mix(3, 5.0, src.bottom(BOTTOM_SMALL_MM + z_offset), rate=1.0)
        p20.aspirate(QC_ALIQUOT_UL, src.bottom(BOTTOM_SMALL_MM + z_offset))
        p20.dispense(QC_ALIQUOT_UL, dest.bottom(1))
        p20.blow_out(dest.bottom(1))
        p20.drop_tip()

    # Labware =================================================================
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", 10)
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", 11)
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", 9)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", 6)
    heat_plus_cold_block = protocol.load_module("temperature module", 7)
    pcr_block = heat_plus_cold_block.load_labware(
        "opentrons_96_aluminumblock_biorad_wellplate_200ul", "linker mix + QC samples")
    cold_block = protocol.load_module("temperature module", 1)
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", "1.5mL Block")
    work_block = protocol.load_labware(
        "opentrons_24_tuberack_eppendorf_1.5ml_safelock_snapcap", 3, "Filter / recovered tubes, enzymes")

    # Reagent locations =======================================================
    linker1 = reagent_block["A5"]
    linker2 = reagent_block["A6"]
    linker_mix = pcr_block["A1"]
    diluent = reagent_block["A1"]
    water = reagent_block["A1"]
    storage_buffer = reagent_block.rows_by_name()["B"][0:6]
    annealing_buffer = reagent_block["C5"]
    glycerol = reagent_block["C6"]
    mastermix = reagent_block["C1"]
    tn5_1 = work_block["A1"]
    tn5_2 = work_block["A2"]
    adapter_mix = work_block["A3"]

    rows = pcr_block.rows_by_name()
    qc_mm = rows["B"][0:3]
    qc_step5 = rows["C"][0:12]
    qc_linker = rows["D"][0:3]
    qc_step0 = rows["E"][0:12]
    qc_step2 = rows["F"][0:12]
    qc1 = rows["G"][0:12]
    qc2 = rows["H"][0:12]

    filtered_tubes = [work_block[f"{r}{c + 1}"] for r in ("C", "D") for c in range(6)]

    # Antibody volumes from CSV ===============================================
    ab_rows = list(csv.DictReader(ANTIBODY_STOCKS_CSV.splitlines()[1:]))
    if len(ab_rows) != NUM_ANTIBODIES:
        raise ValueError(f"ANTIBODY_STOCKS_CSV has {len(ab_rows)} rows but NUM_ANTIBODIES = {NUM_ANTIBODIES}")
    tube_coordinates = [r["source_tube"] for r in ab_rows]
    stock_tubes = [antibody_block[c] for c in tube_coordinates]
    working_tubes = [antibody_block[chr(ord(c[0]) + 2) + c[1:]] for c in tube_coordinates]
    sample_tubes = working_tubes

    Ab_volumes, diluent_volumes = [], []
    for r in ab_rows:
        stock_conc = float(r["concentration_mg_per_mL"])
        ab_vol = ANTIBODY_WORKING_MG_PER_ML * ANTIBODY_WORKING_UL / stock_conc
        if ab_vol > ANTIBODY_WORKING_UL:
            raise ValueError(f"Stock {r['source_tube']} ({stock_conc} mg/mL) is more dilute than the target")
        if ab_vol < p20.min_volume:
            protocol.comment(f"WARNING: stock {r['source_tube']} needs {ab_vol:.2f} uL, below the P20 minimum")
        Ab_volumes.append(ab_vol)
        diluent_volumes.append(ANTIBODY_WORKING_UL - ab_vol)

    # Liquids (deck map) ======================================================
    def liq(name, desc, colour):
        return protocol.define_liquid(name, desc, colour)

    if runs("0"):
        antibody_block.load_liquid(stock_tubes, 50, liq("Antibody stock", DYE["antibody"], "#3A86FF"))
        antibody_block.load_empty(working_tubes)
    if runs("0") or runs("5"):
        reagent_block.load_liquid([diluent], 100, liq("Water / Diluent", DYE["water"], "#A8DADC"))
    if runs("1"):
        reagent_block.load_liquid([linker1], 50, liq("Linker 1", DYE["linker1"], "#FB8500"))
        reagent_block.load_liquid([linker2], 10, liq("Linker 2", DYE["linker2"], "#FF006E"))
        pcr_block.load_empty([linker_mix])
    if runs("3"):
        reagent_block.load_liquid(storage_buffer, 1500, liq("Storage buffer", DYE["water"], "#F6AE2D"))
        work_block.load_empty(filtered_tubes)
    if runs("5"):
        reagent_block.load_liquid([annealing_buffer], 120, liq("Annealing buffer", DYE["annealing_buffer"], "#1D3557"))
        reagent_block.load_liquid([glycerol], 260, liq("Glycerol", DYE["glycerol"], "#FFE066"))
        work_block.load_liquid([adapter_mix], 80, liq("Adapter mix", DYE["adapter_mix"], "#F4845F"))
        reagent_block.load_empty([mastermix])

    if TEST_MODE:
        protocol.comment("TEST MODE: running steps " + ", ".join(RUN_STEPS))
        for k, v in DYE.items():
            protocol.comment(f"  {k}: {v}")

    set_temp(cold_block, COLD_TEMP_C)

    # 0. Antibody working solutions ===========================================
    if runs("0"):
        protocol.comment("STEP 0: antibody working solutions")
        p20.pick_up_tip()
        for i in range(NUM_ANTIBODIES):
            if diluent_volumes[i] <= 0:
                continue
            p20.aspirate(diluent_volumes[i], diluent)
            p20.dispense(diluent_volumes[i], working_tubes[i])
            p20.blow_out()
            p20.touch_tip(speed=35)
        p20.drop_tip()

        for i in range(NUM_ANTIBODIES):
            p20.pick_up_tip()
            p20.aspirate(Ab_volumes[i], stock_tubes[i])
            p20.dispense(Ab_volumes[i], working_tubes[i])
            p20.blow_out()
            p20.touch_tip(speed=35)
            p20.mix(10, min(5, ANTIBODY_WORKING_UL * 0.7), working_tubes[i])
            p20.drop_tip()

        if TEST_MODE:
            for i, coord in enumerate(tube_coordinates):
                protocol.comment(
                    f"TEST expected {working_tubes[i].well_name}: {Ab_volumes[i]:.3f} uL stock + "
                    f"{diluent_volumes[i]:.3f} uL water = {Ab_volumes[i] / ANTIBODY_WORKING_UL:.4f} x stock dye")
            if not runs("2"):  # sampling would change the volumes step 2 relies on
                protocol.comment("TEST: 2 uL from each working solution to plate row E")
                for tube, dest in zip(working_tubes, qc_step0):
                    qc_aliquot(tube, dest)

    # 1. Linker mix ===========================================================
    linker_ul_per_sample = ANTIBODY_WORKING_UG * LINKER_UL_PER_UG_ANTIBODY
    if runs("1"):
        linker_total = linker_ul_per_sample * NUM_ANTIBODIES * LINKER_OVERAGE
        linker1_vol = round(linker_total * LINKER1_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)
        linker2_vol = round(linker_total * LINKER2_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)
        protocol.comment(f"STEP 1: linker mix ({linker1_vol} uL Linker 1 + {linker2_vol} uL Linker 2) in PCR A1")

        n_chunks_l1 = int(-(-linker1_vol // p20.max_volume))
        chunk_l1 = round(linker1_vol / n_chunks_l1, 2)
        p20.pick_up_tip()
        for _ in range(n_chunks_l1):
            p20.aspirate(chunk_l1, linker1)
            p20.dispense(chunk_l1, linker_mix.bottom(z=1.0).move(types.Point(x=1.0, y=0, z=0)))
            p20.blow_out()
            p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
            p20.move_to(linker_mix.top(z=2), speed=50)
        p20.drop_tip()

        if linker2_vol > p20.max_volume:
            raise ValueError(f"Linker 2 volume {linker2_vol} uL exceeds the P20 max")
        p20.pick_up_tip()
        p20.aspirate(linker2_vol, linker2)
        p20.dispense(linker2_vol, linker_mix)
        p20.mix(5, 5, rate=1, location=linker_mix)
        p20.blow_out()
        p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
        p20.move_to(linker_mix.top(z=2), speed=50)
        p20.drop_tip()

        set_temp(heat_plus_cold_block, HOT_TEMP_C)
        incubate("INCUBATION: linker conjugation for 2 hr at 37°C on the slot 7 block. "
                 "Start your own timer now, and press RESUME when the 2 hr are up.")

        if TEST_MODE and not runs("2"):  # the 3.6 uL overage can't spare 6 uL if step 2 follows
            protocol.comment("TEST: linker mix triplicate (top, middle, bottom of well) to plate D1-D3")
            for dest, z in zip(qc_linker, (3.0, 1.5, 0.5)):
                p20.pick_up_tip()
                p20.aspirate(QC_ALIQUOT_UL, linker_mix.bottom(z))  # no pre-mix: tests homogeneity
                p20.dispense(QC_ALIQUOT_UL, dest.bottom(1))
                p20.blow_out(dest.bottom(1))
                p20.drop_tip()

    # 2. Linker -> antibody ===================================================
    if runs("2"):
        set_temp(heat_plus_cold_block, COLD_TEMP_C)
        if standalone("2"):
            protocol.pause(
                "PRELOAD for step 2: 40 uL linker mix (fluorescein stock 10 : 1 rhodamine B stock, "
                "made by hand) in PCR plate A1, and 7 uL WATER in antibody block C1-C6, D1-D6.")
        protocol.comment("STEP 2: adding linker mix to antibodies")
        if linker_ul_per_sample > p20.max_volume:
            raise ValueError("Linker per sample exceeds the P20 max - lower ANTIBODY_WORKING_UG")
        mix_ul = round(min(p20.max_volume, 0.7 * (ANTIBODY_WORKING_UL + linker_ul_per_sample)), 1)

        for ab_tube in sample_tubes:
            p20.pick_up_tip()
            p20.aspirate(linker_ul_per_sample, linker_mix.bottom(z=1.0))
            p20.dispense(linker_ul_per_sample, ab_tube.bottom(z=1.0).move(types.Point(x=1.0, y=0, z=0)))
            p20.mix(8, mix_ul, ab_tube.bottom(z=0.5), rate=0.5)
            protocol.delay(seconds=2)
            p20.blow_out(ab_tube.bottom(z=1.0))
            p20.move_to(ab_tube.bottom(z=4.0).move(types.Point(x=1.3, y=0, z=0)), speed=10)
            p20.move_to(ab_tube.bottom(z=0.5).move(types.Point(x=1.3, y=0, z=0)), speed=5)
            p20.move_to(ab_tube.top(z=2), speed=20)
            p20.drop_tip()

        if not TEST_MODE:
            protocol.pause("MANUAL UV CROSSLINK: cap tubes, place sideways on ice under ~365 nm UV for "
                           "120 min. Then return tubes (caps open) to the SAME positions and resume.")
        elif not runs("3"):
            protocol.comment("TEST: 2 uL from each antibody tube to plate row F")
            for tube, dest in zip(sample_tubes, qc_step2):
                qc_aliquot(tube, dest)

    # 3. Top-up and transfer to filter tubes ==================================
    if runs("3"):
        set_temp(heat_plus_cold_block, COLD_TEMP_C)
        if standalone("3"):
            protocol.pause(
                "PRELOAD for step 3: 10 uL fluorescein stock in antibody block C1-C6, D1-D6; "
                "1.5 mL water in reagent block B1-B6; EMPTY, pre-weighed tubes in work block C1-C6, D1-D6.")
        protocol.comment("STEP 3: top up to 500 uL and transfer to the work block")
        p1000.flow_rate.aspirate = TOPUP_ASP_UL_S
        p1000.flow_rate.dispense = TOPUP_DISP_UL_S
        p1000.flow_rate.blow_out = BLOWOUT_UL_S
        for index, tube in enumerate(sample_tubes):
            source = storage_buffer[index // 2]
            target = filtered_tubes[index]
            p1000.pick_up_tip()
            p1000.aspirate(TOPUP_ADD_UL, source.bottom(BOTTOM_MM))
            protocol.delay(seconds=TOPUP_DELAY_SEC)
            p1000.dispense(TOPUP_ADD_UL, tube.bottom(BOTTOM_MM))
            p1000.blow_out(tube.bottom(BOTTOM_MM))
            p1000.mix(TOPUP_MIX_REPS, TOPUP_MIX_VOL_UL, tube.bottom(BOTTOM_MM), rate=TOPUP_MIX_RATE)
            p1000.aspirate(TOPUP_TOTAL_UL, tube.bottom(BOTTOM_SMALL_MM))
            protocol.delay(seconds=TOPUP_DELAY_SEC)
            p1000.dispense(TOPUP_TOTAL_UL, target.bottom(BOTTOM_MM + WORK_BLOCK_Z_OFFSET_MM))
            p1000.blow_out(target.bottom(BOTTOM_MM + WORK_BLOCK_Z_OFFSET_MM))
            p1000.drop_tip()
        set_temp(cold_block, COLD_TEMP_C)

        if TEST_MODE:
            protocol.pause(
                "TEST - instead of the spin:\n"
                "[] Weigh the 12 work-block tubes (C1-D6) and record net mass in the sheet (Step 3 tab).\n"
                "[] Weigh the 12 antibody-block tubes to get the residual left behind.\n"
                "[] Mix, then pipette 2 uL from each work-block tube into 98 uL buffer in a black plate.\n"
                "[] Empty the work-block tubes and put exactly 15 uL of your 'recovered sample' "
                "fluorescein standard in each (hand pipette). Resume for QC row G.")
        else:
            protocol.pause(
                "SPIN. The robot has transferred {} uL into each filter tube (work block C1-C6, D1-D6).\n"
                "[] Spin at 14,000 g for 10-30 min until about 15 uL is left.\n"
                "[] Invert the filter into a clean tube, spin 1,000 g for 2 min.\n"
                "[] Put the 12 recovered tubes back in C1-C6, D1-D6 and resume.".format(int(TOPUP_TOTAL_UL)))

        work_block.load_empty(filtered_tubes)
        work_block.load_liquid(filtered_tubes, 15, liq("Recovered sample", "~15 uL", "#80ED99"))

        protocol.comment("STEP 3 QC: 2 uL from each recovered tube to plate row G")
        p20.flow_rate.aspirate = P20_SLOW
        p20.flow_rate.dispense = P20_SLOW
        for tube, dest in zip(filtered_tubes, qc1):
            p20.pick_up_tip()
            p20.mix(3, 5.0, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM), rate=1.0)
            p20.aspirate(QC_ALIQUOT_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
            p20.dispense(QC_ALIQUOT_UL, dest.bottom(1))
            p20.drop_tip()

    # 4. Tn5-1 (0.88 uL) ======================================================
    if runs("4"):
        set_temp(heat_plus_cold_block, ROOM_TEMP_C)
        p20.flow_rate.aspirate = P20_SLOW
        p20.flow_rate.dispense = P20_SLOW
        preload = ""
        if standalone("4"):
            preload = (f"PRELOAD for step 4: 13 uL water in work block C1-C6, D1-D6 (use tubes you "
                       "have weighed if you want a gravimetric check). ")
            work_block.load_liquid(filtered_tubes, 13, liq("Recovered sample", "13 uL water", "#80ED99"))
        protocol.pause(preload + f"Place the Tn5-1 stand-in ({DYE['tn5_1']}, >=20 uL) in work block A1. "
                       f"{TN5_VOL_UL} uL is below the P20 minimum - this is the transfer to watch.")
        work_block.load_liquid([tn5_1], 20, liq("Tn5-1", DYE["tn5_1"], "#2DC653"))

        protocol.comment(f"STEP 4: adding {TN5_VOL_UL} uL Tn5-1 to each sample")
        for tube in filtered_tubes:
            p20.pick_up_tip()
            p20.aspirate(TN5_VOL_UL, tn5_1.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
            p20.dispense(TN5_VOL_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
            p20.mix(MIX_REPS, MIX_VOL_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM), rate=1.0)
            p20.drop_tip()

        incubate("INCUBATION: {} min at room temperature, protected from light. "
                 "Press RESUME to continue.".format(INCUBATION_MINUTES))

        protocol.comment("STEP 4 QC: 2 uL from each tube to plate row H")
        for tube, dest in zip(filtered_tubes, qc2):
            p20.pick_up_tip()
            p20.aspirate(QC_ALIQUOT_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
            p20.dispense(QC_ALIQUOT_UL, dest.bottom(1))
            p20.drop_tip()

    # 5. Dimerisation master mix ==============================================
    if runs("5"):
        protocol.home()
        preload = ""
        if standalone("5"):
            preload = ("PRELOAD for step 5: 11.88 uL water in work block C1-C6, D1-D6. "
                       "Tip: weigh the empty C1 tube in reagent block slot 6 first. ")
            work_block.load_liquid(filtered_tubes, ENZYME_COMPLEX_UL,
                                   liq("Enzyme complex", "11.88 uL water", "#80ED99"))
        protocol.pause(preload + f"Put the Tn5-2 stand-in ({DYE['tn5_2']}, >=50 uL) in work block A2.")
        work_block.load_liquid([tn5_2], 50, liq("Tn5-2", DYE["tn5_2"], "#457B9D"))

        set_temp(cold_block, COLD_TEMP_C)
        set_temp(heat_plus_cold_block, ROOM_TEMP_C)
        protocol.comment("STEP 5: building 20x dimerisation master mix (483.0 uL) in C1 (slot 6)")

        p20.pick_up_tip()
        p20.aspirate(5.2, water.bottom(1.0))
        p20.dispense(5.2, mastermix.bottom(2.0))
        p20.blow_out(mastermix.top(-2))
        p20.touch_tip(mastermix, v_offset=-2, speed=20)
        p20.drop_tip()

        p1000.pick_up_tip()
        p1000.aspirate(110.0, annealing_buffer.bottom(2.0), flow_rate=30.0)
        protocol.delay(seconds=3.0)
        p1000.move_to(annealing_buffer.top(2), speed=15.0)
        p1000.dispense(110.0, mastermix.bottom(2.0), flow_rate=25.0, push_out=15.0)
        protocol.delay(seconds=3.0)
        p1000.move_to(mastermix.top(2), speed=15.0)
        p1000.touch_tip(mastermix, v_offset=-2, speed=20)
        p1000.drop_tip()

        # 252 uL glycerol (P1000, 99% settings), then mix (~69% glycerol -> 90% settings)
        p1000.pick_up_tip()
        glycerol_transfer(protocol, p1000, GLYCEROL_SETTINGS["p1000"][99], 252.0, glycerol, mastermix,
                          mix_after=(5, 220.0, GLYCEROL_SETTINGS["p1000"][90]))
        p1000.drop_tip()

        for _ in range(4):
            p20.pick_up_tip()
            p20.aspirate(17.8, adapter_mix.bottom(1.0 + WORK_BLOCK_Z_OFFSET_MM))
            p20.dispense(17.8, mastermix.bottom(2.0))
            p20.blow_out(mastermix.top(-2))
            p20.touch_tip(mastermix, v_offset=-2, speed=20)
            p20.drop_tip()

        for vol in (14.87, 14.87, 14.86):
            p20.pick_up_tip()
            p20.aspirate(vol, tn5_2.bottom(1.0 + WORK_BLOCK_Z_OFFSET_MM), flow_rate=3.0)
            protocol.delay(seconds=1.0)
            p20.dispense(vol, mastermix.bottom(2.0), flow_rate=3.0, push_out=1.0)
            protocol.delay(seconds=1.0)
            p20.touch_tip(mastermix, v_offset=-2, speed=20)
            p20.drop_tip()

        # mix 483 uL master mix (300 uL x 10); ~52% glycerol -> 50% settings
        p1000.pick_up_tip()
        mm_s = GLYCEROL_SETTINGS["p1000"][50]
        glycerol_mix(protocol, p1000, mm_s, 10, 300.0, mastermix)
        p1000.move_to(mastermix.top(2), speed=mm_s["withdraw"])
        old_bo = p1000.flow_rate.blow_out
        p1000.flow_rate.blow_out = mm_s["blowout"]
        p1000.blow_out(mastermix.top(-2))
        p1000.flow_rate.blow_out = old_bo
        p1000.drop_tip()

        if TEST_MODE:
            protocol.comment("TEST: master mix triplicate to plate B1-B3")
            for dest in qc_mm:
                qc_aliquot(mastermix, dest, mix_first=False)

        protocol.comment(f"Distributing 24.15 uL master mix to each enzyme complex (~{ENZYME_COMPLEX_UL} uL)")
        # Master mix ~52% glycerol -> P20 90% settings; final mix in tube (~36%) -> P20 10% settings
        for ab_tube in filtered_tubes:
            for idx, vol in enumerate((12.08, 12.07)):
                p20.pick_up_tip()
                glycerol_transfer(protocol, p20, GLYCEROL_SETTINGS["p20"][90], vol, mastermix, ab_tube,
                                  dest_z=2.0 + WORK_BLOCK_Z_OFFSET_MM,
                                  mix_after=(8, 15.0, GLYCEROL_SETTINGS["p20"][10]) if idx == 1 else None)
                p20.drop_tip()

        incubate("INCUBATION: Tn5 dimerisation for 1 hr at room temperature. "
                 "Start your own timer now, and press RESUME when the hour is up.")

        if TEST_MODE:
            protocol.comment("TEST: 2 uL from each tube after master mix to plate row C")
            p20.flow_rate.aspirate = P20_SLOW
            p20.flow_rate.dispense = P20_SLOW
            for tube, dest in zip(filtered_tubes, qc_step5):
                qc_aliquot(tube, dest, z_offset=WORK_BLOCK_Z_OFFSET_MM)

    protocol.home()
    set_temp(cold_block, COLD_TEMP_C)
    if TEST_MODE:
        protocol.comment(
            "TEST DONE. Add 98 uL of your fluorescein-curve buffer to each used QC well (rows B-H, 50x), "
            "mix, move 80 uL to a black flat-bottom plate, read, and paste into the sheet. Keep plates "
            "covered: fluorescein bleaches in light.")
