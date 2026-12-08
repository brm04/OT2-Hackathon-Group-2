"""High-throughput enzyme-antibody probe conjugation (Opentrons OT-2).

Steps run by this protocol:
    0. Antibody working solutions: dilute each stock to ANTIBODY_WORKING_UG in
       ANTIBODY_WORKING_UL (C1V1 = C2V2), on the 4 °C cold block.
    1. Linker conjugation: mix Linker 1 and Linker 2 at 10:1 (manual 2 h, 37 °C).
    2. Crosslink linker to antibody: 1 µL linker per µg antibody (manual UV step).
    3. MWCO clean-up: top up to 500 µL and transfer to filter tubes (manual spin),
       then take QC 1 (plate row G).
    4. Tn5-1 conjugation: add Tn5-1 and mix (manual incubation),
       then take QC 2 (plate row H).
    5. Tn5 dimerisation: build a 20x master mix and add it to each sample.

Deck layout:
    Slot 1  - Temperature module (cold): antibody stocks (A1-B6) and working
              solutions (C1-D6), 24-well aluminium block
    Slot 3  - Work block: Tn5-1 (A1), Tn5-2 (A2), adapter mix (A3),
              filtered samples (C1-D6)
    Slot 6  - Reagent block: water/diluent (A1), storage buffer (B1-B6),
              linker 1 (A5), linker 2 (A6), master mix (C1),
              annealing buffer (C5), glycerol (C6)
    Slot 7  - Temperature module (heat/cold): 96-well PCR plate - linker mix (A1),
              QC 1 (row G), QC 2 (row H)
    Slot 9  - 1000 µL tips (P1000, right mount)
    Slot 10, 11 - 20 µL tips (P20, left mount)
"""
from opentrons import protocol_api
from opentrons import types
import csv

metadata = {
    "protocolName": "High-throughput enzyme-antibody probe conjugation",
    "description": "Linker conjugation, antibody crosslinking, MWCO clean-up prep, "
    "Tn5 conjugation and dimerisation, with QC sampling.",
    "author": "Group 2",
}

requirements = {"robotType": "OT-2", "apiLevel": "2.26"}

# ===========================================================================
# User input: antibody stocks
# ===========================================================================
# One row per antibody, in sample order (Ab1, Ab2, ...). `source_tube` is the
# stock tube position (rows A-B) in the slot 1 cold block; its working solution
# is made two rows down in the same column (A1 -> C1, B6 -> D6). Each stock is
# diluted to ANTIBODY_WORKING_UG / ANTIBODY_WORKING_UL (mg/mL == µg/µL) in a
# final volume of ANTIBODY_WORKING_UL. Row count must equal NUM_ANTIBODIES.
# (The protocol setup GUI, ot2_protocol_setup-gui.html, replaces this block with an uploaded CSV.)
ANTIBODY_STOCKS_CSV = """
source_tube,concentration_mg_per_mL
A1,1.0
A2,0.5
A3,2.0
A4,1.0
A5,0.75
A6,1.25
B1,0.5
B2,1.5
B3,2.5
B4,1.0
B5,0.6
B6,2.8
"""

# ===========================================================================
# Fixed constants
# ===========================================================================
# Temperatures (°C)
HOT_TEMP_C = 37
ROOM_TEMP_C = 22
COLD_TEMP_C = 4

# Antibody working solutions: ANTIBODY_WORKING_UG of antibody in ANTIBODY_WORKING_UL
ANTIBODY_WORKING_UG = 3
ANTIBODY_WORKING_UL = 7
ANTIBODY_WORKING_MG_PER_ML = ANTIBODY_WORKING_UG / ANTIBODY_WORKING_UL  # µg/µL == mg/mL
NUM_ANTIBODIES = 12

# Step 1-2: linker mix. Ratio is 1 µL Linker 2 per 10 µL Linker 1.
LINKER1_RATIO = 10
LINKER2_RATIO = 1
# Linker volume per µg of antibody
LINKER_UL_PER_UG_ANTIBODY = 1.0
# Extra linker mix made so the last tubes aren't short (dead volume)
LINKER_OVERAGE = 1.1

# Step 3: top-up, MWCO transfer and QC
# antibody + linker in each tube (7 + 3 = 10 µL by default)
SAMPLE_VOL_UL = ANTIBODY_WORKING_UL + ANTIBODY_WORKING_UG * LINKER_UL_PER_UG_ANTIBODY
TOPUP_TOTAL_UL = 500.0                        # volume loaded onto each filter
TOPUP_ADD_UL = TOPUP_TOTAL_UL - SAMPLE_VOL_UL  # storage buffer added per tube
QC_ALIQUOT_UL = 2.0                           # QC sample taken after steps 3 and 4

TOPUP_ASP_UL_S = 200.0    # P1000 aspirate flow rate (µL/s)
TOPUP_DISP_UL_S = 200.0   # P1000 dispense flow rate (µL/s)
BLOWOUT_UL_S = 75.0       # P1000 blow-out flow rate (µL/s)
TOPUP_DELAY_SEC = 2.0     # pause after each aspirate (s)
TOPUP_MIX_REPS = 5
TOPUP_MIX_VOL_UL = 200.0
TOPUP_MIX_RATE = 1.0

# Step 4: Tn5-1 conjugation
TN5_VOL_UL = 0.88
INCUBATION_MINUTES = 60

# Step 5: per-sample dimerisation recipe, in the order added to the master
# mix (enzyme last). The enzyme complex (ENZYME_COMPLEX_UL) is already in the
# sample tube. Step 5 builds 20x this recipe (483 µL; 24.15 µL per sample).
DIMER_RECIPE_UL = {
    "water": 0.26,
    "annealing_buffer": 5.5,
    "glycerol": 12.6,
    "adapter_mix": 3.56,
    "tn5_2": 2.23,
}
ENZYME_COMPLEX_UL = 11.88

# Tip heights above the well bottom (mm)
BOTTOM_MM = 2.0
BOTTOM_SMALL_MM = 0.5
# Extra height (mm) added to every work_block (slot 3) tip position: the tubes
# there sit higher than the rack definition, so the tip was hitting the bottom.
# Increase if the tip still touches; decrease if it fails to reach low volumes.
WORK_BLOCK_Z_OFFSET_MM = 2.0

# P20 settings for small-volume work in steps 3-4
P20_SLOW = 4.0      # aspirate/dispense flow rate (µL/s)
MIX_REPS = 5
MIX_VOL_UL = 8.0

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


# ===========================================================================
# Helper functions
# ===========================================================================
def glycerol_mix(protocol, pipette, s, reps, vol, well, z=2.0):
    """Mix in place using one GLYCEROL_SETTINGS profile (tip stays in liquid).

    s: one GLYCEROL_SETTINGS entry; z: tip height above the well bottom (mm).
    """
    for _ in range(reps):
        pipette.aspirate(vol, well.bottom(z), flow_rate=s["asp"])
        protocol.delay(seconds=s["asp_delay"])
        pipette.dispense(vol, well.bottom(z), flow_rate=s["disp"])
        protocol.delay(seconds=s["disp_delay"])


def glycerol_transfer(protocol, pipette, s, vol, src, dest, src_z=2.0, dest_z=2.0, mix_after=None):
    """Viscous transfer using one GLYCEROL_SETTINGS profile. No touch tip.

    s: settings for the liquid being moved.
    mix_after: optional (reps, vol, settings) to mix in dest before withdrawing;
    its settings are then used for the final withdrawal and blow-out.
    """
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
    # blow out at the profile's rate, then restore the pipette default
    old_blowout = pipette.flow_rate.blow_out
    pipette.flow_rate.blow_out = (mix_after[2] if mix_after else s)["blowout"]
    pipette.blow_out(dest.top(-2))
    pipette.flow_rate.blow_out = old_blowout


# ===========================================================================
# Protocol
# ===========================================================================
def run(protocol: protocol_api.ProtocolContext):
    # Labware and pipettes ====================================================
    # Tips and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", 10)
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", 11)
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", 9)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    # Reagent block (slot 6)
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", 6)

    # Heat + cold block (slot 7): linker mix and QC samples
    heat_plus_cold_block: protocol_api.TemperatureModuleContext = protocol.load_module("temperature module", 7)
    pcr_block = heat_plus_cold_block.load_labware("opentrons_96_aluminumblock_biorad_wellplate_200ul", "linker mix + SDS-PAGE samples")

    # Cold block (slot 1): antibody stocks and working solutions
    cold_block: protocol_api.TemperatureModuleContext = protocol.load_module("temperature module", 1)
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", "1.5mL Block")

    # Work block (slot 3): filtered samples, Tn5 enzymes and adapter mix
    work_block = protocol.load_labware("opentrons_24_tuberack_eppendorf_1.5ml_safelock_snapcap", 3, "Filtered samples, enzymes and adapter mix (temporary)")

    # Reagent locations =======================================================
    # Linkers
    linker1 = reagent_block["A5"]
    linker2 = reagent_block["A6"]
    linker_mix = pcr_block["A1"]

    # Large volume reagents. Diluent and water are the same tube (A1).
    diluent = reagent_block["A1"]
    storage_buffer = reagent_block.rows_by_name()["B"][0:6]  # one tube per 2 samples

    # Tn5 1 enzyme
    tn5_1 = work_block["A1"]

    # Dimerisation master mix reagents
    water = reagent_block["A1"]
    annealing_buffer = reagent_block["C5"]
    glycerol = reagent_block["C6"]
    adapter_mix = work_block["A3"]
    tn5_2 = work_block["A2"]

    # Dimerisation master mix
    mastermix = reagent_block["C1"]

    # Quality control wells
    qc1 = pcr_block.rows_by_name()["G"][0:12]
    qc2 = pcr_block.rows_by_name()["H"][0:12]

    # Filtered sample tubes on the work block (C1-C6, D1-D6)
    filtered_tubes = [
        work_block["{}{}".format(row, col + 1)]
        for row in ("C", "D") for col in range(6)
    ]

    # Antibody volumes from user input ========================================
    ab_data = ANTIBODY_STOCKS_CSV.splitlines()[1:]  # discard the blank first line
    ab_rows = list(csv.DictReader(ab_data))

    if len(ab_rows) != NUM_ANTIBODIES:
        raise ValueError(
            f"ANTIBODY_STOCKS_CSV has {len(ab_rows)} rows but NUM_ANTIBODIES = {NUM_ANTIBODIES}"
        )

    # Stock solutions sit in antibody_block A1-B6; each working solution goes
    # two rows down in the same column (A1 -> C1, ..., B6 -> D6).
    tube_coordinates = [row["source_tube"] for row in ab_rows]
    stock_tubes = [antibody_block[coord] for coord in tube_coordinates]
    working_tubes = [antibody_block[chr(ord(coord[0]) + 2) + coord[1:]] for coord in tube_coordinates]

    # Downstream steps act on the working solutions, in CSV order
    sample_tubes = working_tubes

    working_concentration = ANTIBODY_WORKING_MG_PER_ML
    working_volume_uL = ANTIBODY_WORKING_UL

    # Volumes of stock and diluent per working solution (C1V1 = C2V2)
    ab_volumes = []
    diluent_volumes = []
    for row in ab_rows:
        source_tube = row["source_tube"]
        stock_concentration = float(row["concentration_mg_per_mL"])

        ab_vol = working_concentration * working_volume_uL / stock_concentration
        diluent_vol = working_volume_uL - ab_vol

        # the stock must be more concentrated than the target concentration
        if ab_vol > working_volume_uL:
            raise ValueError(
                f"Stock {source_tube} ({stock_concentration} mg/mL) is more dilute "
                f"than the target concentration ({working_concentration} mg/mL). "
                f"Lower the target concentration."
            )
        # warn if the stock volume is too small for the P20 to pipette accurately
        if ab_vol < p20.min_volume:
            protocol.comment(
                f"WARNING: stock {source_tube} ({stock_concentration} mg/mL) needs only "
                f"{ab_vol:.2f} µL, below the P20 minimum ({p20.min_volume} µL); accuracy "
                "is reduced — consider pre-diluting this stock."
            )

        ab_volumes.append(ab_vol)
        diluent_volumes.append(diluent_vol)

    # Starting liquids (for the Opentrons App deck view) ======================
    stock_liq = protocol.define_liquid("Antibody Stock", "", "#B388EB")
    # water and diluent are the same liquid in well A1: one shared volume
    diluent_liq = protocol.define_liquid("Water / Diluent", "shared volume in A1", "#A8DADC")
    storage_buffer_liq = protocol.define_liquid("Storage Buffer", "1.5 mL per tube", "#F6AE2D")
    linker1_liq = protocol.define_liquid("Linker 1", "", "#8338EC")
    linker2_liq = protocol.define_liquid("Linker 2", "", "#FF70A6")
    anneal_liq = protocol.define_liquid("Annealing Buffer", "", "#80ED99")
    glycerol_liq = protocol.define_liquid("Glycerol", "", "#FFE066")
    adapter_liq = protocol.define_liquid("Adapter Mix", "", "#F4845F")

    antibody_block.load_liquid(stock_tubes, 50, stock_liq)
    reagent_block.load_liquid([diluent], 100, diluent_liq)
    reagent_block.load_liquid(storage_buffer, 1500, storage_buffer_liq)
    reagent_block.load_liquid([linker1], 50, linker1_liq)
    reagent_block.load_liquid([linker2], 10, linker2_liq)
    reagent_block.load_liquid([annealing_buffer], 120, anneal_liq)
    reagent_block.load_liquid([glycerol], 260, glycerol_liq)
    work_block.load_liquid([adapter_mix], 80, adapter_liq)

    # wells that start empty and are filled by the robot
    antibody_block.load_empty(working_tubes)
    work_block.load_empty(filtered_tubes)
    pcr_block.load_empty([linker_mix])
    pcr_block.load_empty(qc1 + qc2)
    reagent_block.load_empty([mastermix])

    # 0. Antibody working solutions ===========================================
    # chill the antibody block before preparing working solutions
    cold_block.set_temperature(COLD_TEMP_C)

    # Diluent first, all with one tip (the tip never touches antibody)
    p20.pick_up_tip()
    for i in range(len(tube_coordinates)):
        if diluent_volumes[i] <= 0:  # stock already at working concentration
            continue
        p20.aspirate(diluent_volumes[i], diluent, rate=7)
        p20.dispense(diluent_volumes[i], working_tubes[i], rate=1)
        p20.blow_out()
        p20.touch_tip(speed=35)
    p20.drop_tip()

    # Then the antibody stock, with a fresh tip per antibody
    for i in range(len(tube_coordinates)):
        p20.pick_up_tip()
        p20.aspirate(ab_volumes[i], stock_tubes[i], rate=7)
        p20.dispense(ab_volumes[i], working_tubes[i], rate=1)
        p20.blow_out()
        p20.touch_tip(speed=35)
        # mix volume must stay below the 7 µL in the tube or the tip pulls air
        p20.mix(10, min(5, working_volume_uL * 0.7), working_tubes[i])
        p20.drop_tip()

    # 1. Linker conjugation ===================================================
    # Linker mix for all samples, split 10:1 between Linker 1 and Linker 2
    linker_per_sample = [ANTIBODY_WORKING_UG * LINKER_UL_PER_UG_ANTIBODY] * NUM_ANTIBODIES
    linker_total = sum(linker_per_sample) * LINKER_OVERAGE  # extra so the last tubes aren't short
    linker1_vol = round(linker_total * LINKER1_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)
    linker2_vol = round(linker_total * LINKER2_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)

    cold_block.set_temperature(COLD_TEMP_C)
    protocol.comment(
        f"STEP 1: Linker mix ({linker1_vol} µL Linker 1 + {linker2_vol} µL Linker 2) in PCR plate {linker_mix.well_name}, slot 7"
    )

    # Linker 1 volume can exceed the P20's 20 µL, so move it in equal chunks with one tip
    n_chunks_l1 = -(-linker1_vol // p20.max_volume)  # ceiling division
    chunk_l1 = round(linker1_vol / n_chunks_l1, 2)

    p20.pick_up_tip()
    for _ in range(int(n_chunks_l1)):
        
        p20.aspirate(chunk_l1, linker1)
        # dispense against the well wall, just off-centre
        dispense_loc = linker_mix.bottom(z=1.0).move(types.Point(x=1.0, y=0, z=0))
        p20.dispense(chunk_l1, dispense_loc)

        # blow out and drag the tip along the wall to ensure complete transfer
        p20.blow_out()
        p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
        p20.move_to(linker_mix.top(z=2), speed=50)
    p20.drop_tip()

    # Linker 2 (must stay <= 20 µL for a single P20 transfer)
    if linker2_vol > p20.max_volume:
        raise ValueError(f"Linker 2 volume {linker2_vol} µL exceeds the P20 max ({p20.max_volume} µL)")

    p20.pick_up_tip()
    p20.aspirate(linker2_vol, linker2)
    p20.dispense(linker2_vol, linker_mix)

    # gently mix the solution by pipetting up and down
    p20.mix(5, 5, rate=1, location=linker_mix)

    # blow out and drag the tip along the wall to ensure complete transfer
    p20.blow_out()
    p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
    p20.move_to(linker_mix.top(z=2), speed=50)
    p20.drop_tip()

    # MANUAL: incubate for 2 hours at 37 °C
    heat_plus_cold_block.set_temperature(HOT_TEMP_C)
    protocol.pause(
        "INCUBATION: linker conjugation for 2 hr at 37°C on the slot 7 block. "
        "Start your own timer now, and press RESUME when the 2 hr are up."
    )

    # 2. Crosslink linker to antibody =========================================
    heat_plus_cold_block.set_temperature(COLD_TEMP_C)
    protocol.comment("STEP 2: Adding linker product to antibodies")

    # 1 µL of linker mix per 1 µg of antibody
    linker_ul_per_sample = ANTIBODY_WORKING_UG * LINKER_UL_PER_UG_ANTIBODY
    # working volumes keep this under 20 µL, so one P20 transfer per tube
    if linker_ul_per_sample > p20.max_volume:
        raise ValueError(
            f"Linker per sample ({linker_ul_per_sample} µL) exceeds the P20 max "
            f"({p20.max_volume} µL) - lower ANTIBODY_WORKING_UG"
        )

    # mix volume: ~70% of antibody + linker in the tube, capped at the P20 max
    mix_ul = round(min(p20.max_volume, 0.7 * (ANTIBODY_WORKING_UL + linker_ul_per_sample)), 1)

    for ab_tube in sample_tubes[:NUM_ANTIBODIES]:
        p20.pick_up_tip()  # fresh tip per antibody to avoid cross-contamination
        p20.aspirate(linker_ul_per_sample, linker_mix.bottom(z=1.0))
        # dispense against the tube wall just above the antibody solution
        p20.dispense(linker_ul_per_sample, ab_tube.bottom(z=1.0).move(types.Point(x=1.0, y=0, z=0)))

        # Gently pipette up and down with the same tip. Keep the mix volume
        # below the liquid volume so the tip doesn't pull air / foam.
        p20.mix(8, mix_ul, ab_tube.bottom(z=0.5), rate=0.5)

        # In place of a brief spin-down (the robot can't centrifuge), make sure
        # all the liquid ends up at the bottom of the tube:
        # 1) let liquid drain from the tip, then blow out right at the bottom
        protocol.delay(seconds=2)
        p20.blow_out(ab_tube.bottom(z=1.0))
        # 2) drag the tip slowly down the wall to sweep droplets into the pool
        p20.move_to(ab_tube.bottom(z=4.0).move(types.Point(x=1.3, y=0, z=0)), speed=10)
        p20.move_to(ab_tube.bottom(z=0.5).move(types.Point(x=1.3, y=0, z=0)), speed=5)
        # 3) leave slowly so no droplet is carried out on the tip
        p20.move_to(ab_tube.top(z=2), speed=20)
        p20.drop_tip()

    # MANUAL: cap tubes and UV crosslink on ice for 2 hours
    protocol.pause(
        "MANUAL UV CROSSLINK: cap tubes, place sideways on ice under ~365 nm UV for "
        "120 min. Then return tubes (caps open) to the SAME positions and resume."
    )

    # 3. Clean-up with MWCO filter (remove unbound linkers) ===================
    heat_plus_cold_block.set_temperature(COLD_TEMP_C)
    protocol.comment("STEP 3: Top up to 500 µL with storage buffer")
    protocol.comment(
        "Top up each antibody tube to 500 µL, then transfer 500 µL into the "
        "filter tube on the work block"
    )

    p1000.flow_rate.aspirate = TOPUP_ASP_UL_S
    p1000.flow_rate.dispense = TOPUP_DISP_UL_S
    p1000.flow_rate.blow_out = BLOWOUT_UL_S
    for index, tube in enumerate(sample_tubes):
        source = storage_buffer[index // 2]  # each buffer tube serves 2 samples
        target = filtered_tubes[index]
        p1000.pick_up_tip()
        # top up with storage buffer and mix
        p1000.aspirate(TOPUP_ADD_UL, source.bottom(BOTTOM_MM))
        protocol.delay(seconds=TOPUP_DELAY_SEC)
        p1000.dispense(TOPUP_ADD_UL, tube.bottom(BOTTOM_MM))
        p1000.blow_out(tube.bottom(BOTTOM_MM))
        p1000.mix(
            TOPUP_MIX_REPS, TOPUP_MIX_VOL_UL, tube.bottom(BOTTOM_MM),
            rate=TOPUP_MIX_RATE,
        )
        # move the whole volume into the filter tube on the work block
        p1000.aspirate(TOPUP_TOTAL_UL, tube.bottom(BOTTOM_SMALL_MM))
        protocol.delay(seconds=TOPUP_DELAY_SEC)
        p1000.dispense(TOPUP_TOTAL_UL, target.bottom(BOTTOM_MM + WORK_BLOCK_Z_OFFSET_MM))
        p1000.blow_out(target.bottom(BOTTOM_MM + WORK_BLOCK_Z_OFFSET_MM))
        p1000.drop_tip()

    cold_block.set_temperature(COLD_TEMP_C)

    # MANUAL: spin the filters down and recover the samples
    protocol.pause(
        "SPIN. The robot has topped up the 12 antibody tubes on the cold "
        "block and transferred {} uL from each into the filter tube at the "
        "same position on the work block (C1-C6, D1-D6).\n"
        "[] Cap and balance the rotor, then spin at 14,000 g for 10-30 min "
        "until about 15 uL is left.\n"
        "[] Separate the filter, place it upside down in a new clean tube, "
        "and spin at 1,000 g for 2 min to collect the sample.\n"
        "[] Put the 12 recovered tubes back in the work block C1-C6, D1-D6 "
        "and resume; the robot will take the first QC samples.".format(
            int(TOPUP_TOTAL_UL))
    )

    # re-sync the liquid tracking: the user spun the tubes down to ~15 uL
    recovered_liq = protocol.define_liquid(
        "Recovered Sample", "~15 uL after spin", "#80ED99")
    work_block.load_empty(filtered_tubes)
    work_block.load_liquid(filtered_tubes, 15, recovered_liq)

    # QC 1: 2 µL from each recovered tube to plate row G
    protocol.comment("STEP 3 QC: 2 µL from each recovered tube to plate row G")

    p20.flow_rate.aspirate = P20_SLOW
    p20.flow_rate.dispense = P20_SLOW
    for tube, target in zip(filtered_tubes, qc1):
        p20.pick_up_tip()
        p20.mix(3, 5.0, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM), rate=1.0)
        p20.aspirate(QC_ALIQUOT_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
        p20.dispense(QC_ALIQUOT_UL, target.bottom(1))
        p20.drop_tip()

    protocol.comment("first QC in row G, 13 uL left per tube")

    # 4. Conjugate Linker 2 to Tn5 enzyme =====================================
    heat_plus_cold_block.set_temperature(ROOM_TEMP_C)
    protocol.comment(f"STEP 4: Adding {TN5_VOL_UL} µL Tn5 enzyme 1 to each sample")

    # MANUAL: load the Tn5-1 tube
    protocol.pause(
        "STAGE 4. Place the Tn5-1 tube in work block A1 now (keep it on ice "
        "until this point). Every tube holds 13 uL. Confirm the batch "
        "concentration: {} uL is below the P20 minimum, so the robot keeps "
        "the tip in the liquid and mixes immediately.".format(TN5_VOL_UL)
    )

    # the user has placed the Tn5-1 tube in work block A1
    tn5_1_liq = protocol.define_liquid(
        "Tn5-1 Enzyme", "keep on ice until Stage 4", "#118AB2")
    work_block.load_liquid([tn5_1], 20, tn5_1_liq)

    for tube in filtered_tubes:
        p20.pick_up_tip()
        p20.aspirate(TN5_VOL_UL, tn5_1.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
        p20.dispense(TN5_VOL_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
        p20.mix(MIX_REPS, MIX_VOL_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM), rate=1.0)
        p20.drop_tip()

    # MANUAL: incubate at room temperature
    protocol.pause(
        "INCUBATION: {} min at room temperature, protected from light. "
        "You can now take the Tn5-1 tube out of work block A1. "
        "Press RESUME to continue.".format(INCUBATION_MINUTES)
    )

    # QC 2: 2 µL from each tube to plate row H
    protocol.comment("STEP 4 QC: 2 µL from each tube to plate row H")

    for tube, target in zip(filtered_tubes, qc2):
        p20.pick_up_tip()
        p20.aspirate(QC_ALIQUOT_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
        p20.dispense(QC_ALIQUOT_UL, target.bottom(1))
        p20.drop_tip()

    # MANUAL: run SDS-PAGE on the QC samples and load the Tn5-2 tube
    protocol.home()
    protocol.pause(
        "STEP 4 COMPLETE. First QC in row G, second QC in row H of the 96-well plate. "
        "Take the 96-well plate out of the Opentrons and run both QCs on "
        "SDS-PAGE to check the band shift. "
        "Put the Tn5-2 tube in work block A2 now (keep it on ice until this point)."
    )

    # the user has placed the Tn5-2 tube in work block A2 (needed for Step 5)
    tn5_2_liq = protocol.define_liquid("Tn5-2 Enzyme", "keep on ice until Stage 5", "#457B9D")
    work_block.load_liquid([tn5_2], 50, tn5_2_liq)

    # 5. Dimerise Tn5 to form an active enzyme complex ========================
    cold_block.set_temperature(COLD_TEMP_C)
    heat_plus_cold_block.set_temperature(ROOM_TEMP_C)

    # 20x master mix (20 x DIMER_RECIPE_UL = 483.0 µL in total) in mastermix (reagent_block C1)
    protocol.comment("STEP 5: Building 20x dimerisation master mix (483.0 µL) in C1 (slot 6)")

    # 5.1) Water: 5.2 µL (P20)
    p20.pick_up_tip()
    p20.aspirate(5.2, water.bottom(1.0))
    p20.dispense(5.2, mastermix.bottom(2.0))
    p20.blow_out(mastermix.top(-2))
    p20.touch_tip(mastermix, v_offset=-2, speed=20)
    p20.drop_tip()

    # 5.2) Annealing buffer: 110 µL (P1000, slow, with delays for viscosity)
    p1000.pick_up_tip()
    p1000.aspirate(110.0, annealing_buffer.bottom(2.0), flow_rate=30.0)
    protocol.delay(seconds=3.0)
    p1000.move_to(annealing_buffer.top(2), speed=15.0)
    p1000.dispense(110.0, mastermix.bottom(2.0), flow_rate=25.0, push_out=15.0)
    protocol.delay(seconds=3.0)
    p1000.move_to(mastermix.top(2), speed=15.0)
    p1000.touch_tip(mastermix, v_offset=-2, speed=20)
    p1000.drop_tip()

    # 5.3) 100% glycerol: 252 µL (P1000, 99% glycerol settings),
    #      then mix the partial master mix (~69% glycerol -> 90% settings)
    p1000.pick_up_tip()
    glycerol_transfer(protocol, p1000, GLYCEROL_SETTINGS["p1000"][99], 252.0, glycerol, mastermix,
                      mix_after=(5, 220.0, GLYCEROL_SETTINGS["p1000"][90]))
    p1000.drop_tip()

    # 5.4) Adapter mix: 71.2 µL -> 4 x 17.8 µL (P20, fresh tip each)
    for _ in range(4):
        p20.pick_up_tip()
        p20.aspirate(17.8, adapter_mix.bottom(1.0 + WORK_BLOCK_Z_OFFSET_MM))
        p20.dispense(17.8, mastermix.bottom(2.0))
        p20.blow_out(mastermix.top(-2))
        p20.touch_tip(mastermix, v_offset=-2, speed=20)
        p20.drop_tip()

    # 5.5) Tn5-2: 44.6 µL -> 14.87 + 14.87 + 14.86 µL (P20, slow, fresh tip each)
    for vol in (14.87, 14.87, 14.86):
        p20.pick_up_tip()
        p20.aspirate(vol, tn5_2.bottom(1.0 + WORK_BLOCK_Z_OFFSET_MM), flow_rate=3.0)
        protocol.delay(seconds=1.0)
        p20.dispense(vol, mastermix.bottom(2.0), flow_rate=3.0, push_out=1.0)
        protocol.delay(seconds=1.0)
        p20.touch_tip(mastermix, v_offset=-2, speed=20)
        p20.drop_tip()

    # 5.6) Mix the 483 µL master mix uniformly (300 µL x 10);
    #      ~52% glycerol -> P1000 50% settings
    p1000.pick_up_tip()
    mm_s = GLYCEROL_SETTINGS["p1000"][50]
    glycerol_mix(protocol, p1000, mm_s, 10, 300.0, mastermix)
    p1000.move_to(mastermix.top(2), speed=mm_s["withdraw"])
    old_bo = p1000.flow_rate.blow_out
    p1000.flow_rate.blow_out = mm_s["blowout"]
    p1000.blow_out(mastermix.top(-2))
    p1000.flow_rate.blow_out = old_bo
    p1000.drop_tip()

    # 5.7) 24.15 µL (12.08 + 12.07 µL) master mix to each of the 12 recovered sample tubes.
    #      Master mix is ~52% glycerol -> P20 90% settings; the final mix in the
    #      sample tube (~36% glycerol after both additions) -> P20 10% settings.
    protocol.comment(f"Distributing 24.15 µL master mix to each enzyme complex (~{ENZYME_COMPLEX_UL} µL)")
    for ab_tube in filtered_tubes:
        for idx, vol in enumerate((12.08, 12.07)):
            p20.pick_up_tip()
            glycerol_transfer(protocol, p20, GLYCEROL_SETTINGS["p20"][90], vol, mastermix, ab_tube,
                              dest_z=2.0 + WORK_BLOCK_Z_OFFSET_MM,
                              mix_after=(8, 15.0, GLYCEROL_SETTINGS["p20"][10]) if idx == 1 else None)
            p20.drop_tip()

    # MANUAL: incubate for 1 hour at room temperature
    protocol.pause(
        "INCUBATION: Tn5 dimerisation for 1 hr at room temperature. "
        "Start your own timer now, and press RESUME when the hour is up."
    )

    # End of run: hold the samples cold =======================================
    cold_block.set_temperature(COLD_TEMP_C)
