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

# One row per antibody, in sample order (Ab1, Ab2, ...). `source_tube` is the
# stock tube position (rows A-B) in the slot 1 cold block; its working solution
# is made two rows down in the same column (A1 -> C1, B6 -> D6). Each stock is
# diluted to ANTIBODY_WORKING_UG / ANTIBODY_WORKING_UL (mg/mL == µg/µL) in a
# final volume of ANTIBODY_WORKING_UL. Row count must equal NUM_ANTIBODIES.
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
# Temperature definitions
HOT_TEMP_C = 37
ROOM_TEMP_C = 22
COLD_TEMP_C = 4

# Linker ratio: 1 µL Linker 2 per 10 µL Linker 1
LINKER1_RATIO = 10
LINKER2_RATIO = 1

# Linker volume per µg of antibody
LINKER_UL_PER_UG_ANTIBODY = 1.0
# Extra linker mix made so the last tubes aren't short (dead volume)
LINKER_OVERAGE = 1.1

# Per-sample dimerisation recipe (enzyme complex 11.88 µL already in tube)
DIMER_RECIPE_UL = {  # order = order added to master mix (enzyme last)
    "water": 0.26,
    "annealing_buffer": 5.5,
    "glycerol": 12.6,
    "adapter_mix": 3.56,
    "tn5_2": 2.23,
}
ENZYME_COMPLEX_UL = 11.88

# Antibody working solutions: ANTIBODY_WORKING_UG of antibody in ANTIBODY_WORKING_UL
ANTIBODY_WORKING_UG = 3
ANTIBODY_WORKING_UL = 7
ANTIBODY_WORKING_MG_PER_ML = ANTIBODY_WORKING_UG / ANTIBODY_WORKING_UL  # µg/µL == mg/mL
NUM_ANTIBODIES = 12

# Step 3-4 constants (from step3_4_production_no_comments.py)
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
    # Labware definitions ======================================================================
    # Tips and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", 10)
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", 11)
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", 9)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    # Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", 6)

    # Heat + cold block
    heat_plus_cold_block = protocol.load_module("temperature module", 7)
    pcr_block = heat_plus_cold_block.load_labware("opentrons_96_aluminumblock_biorad_wellplate_200ul", "linker mix + SDS-PAGE samples")

    # Cold block
    cold_block = protocol.load_module("temperature module", 1)
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", "1.5mL Block")

    # Work block
    work_block = protocol.load_labware("opentrons_24_tuberack_eppendorf_1.5ml_safelock_snapcap", 3, "Filtered samples, enzymes and adapter mix (temporary)")


    # Define reagent locations =======================================================================
    # Linkers
    linker1 = reagent_block["A5"]
    linker2 = reagent_block["A6"]
    linker_mix = pcr_block["A1"]

    # Antibody working solutions
    ab1 = antibody_block["C1"]
    ab2 = antibody_block["C2"]
    ab3 = antibody_block["C3"]
    ab4 = antibody_block["C4"]
    ab5 = antibody_block["C5"]
    ab6 = antibody_block["C6"]
    ab7 = antibody_block["D1"]
    ab8 = antibody_block["D2"]
    ab9 = antibody_block["D3"]
    ab10 = antibody_block["D4"]
    ab11 = antibody_block["D5"]
    ab12 = antibody_block["D6"]
    sample_tubes = [ab1, ab2, ab3, ab4, ab5, ab6, ab7, ab8, ab9, ab10, ab11, ab12]

    # Large volume reagents
    diluent = reagent_block["A1"]
    storage_buffer = reagent_block.rows_by_name()["B"][0:6]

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

    # Filtered sample tubes on the work block
    filtered_tubes = [
        work_block["{}{}".format(row, col + 1)]
        for row in ("C", "D") for col in range(6)
    ]


    # Calculate antibody volumes from user input ===============================================
    # read the csv data into a list 
    ab_data = ANTIBODY_STOCKS_CSV.splitlines()[1:] # Discard the blank first line.
    ab_reader = csv.DictReader(ab_data) 
    ab_rows = list(ab_reader)

    # create empty lists for which volumes to pipette of each stock solution and diluent
    Ab_volumes = []
    diluent_volumes = []

    # store tube coordinates
    # stock solutions sit in antibody_block A1-B6; each working solution goes two rows
    # down in the same column (A1 -> C1, ..., B6 -> D6)
    if len(ab_rows) != NUM_ANTIBODIES:
        raise ValueError(
            f"ANTIBODY_STOCKS_CSV has {len(ab_rows)} rows but NUM_ANTIBODIES = {NUM_ANTIBODIES}"
        )
    tube_coordinates = [row['source_tube'] for row in ab_rows]
    stock_tubes = [antibody_block[coord] for coord in tube_coordinates]
    working_tubes = [antibody_block[chr(ord(coord[0]) + 2) + coord[1:]] for coord in tube_coordinates]
    
    # downstream steps act on the working solutions, so keep them in sync with the CSV
    sample_tubes = working_tubes

    # working solutions: ANTIBODY_WORKING_UG in ANTIBODY_WORKING_UL (set at top of file)
    working_concentration = ANTIBODY_WORKING_MG_PER_ML
    working_volume_uL = ANTIBODY_WORKING_UL

    # associate each tube coordinate with its concentration
    for row in ab_rows:
        source_tube = row['source_tube']
        stock_concentration = float(row['concentration_mg_per_mL'])

        # calculate the volumes of antibody and diluent needed to achieve the final concentration (c1v1 = c2v2)
        Ab_vol = working_concentration * working_volume_uL / stock_concentration
        diluent_vol = working_volume_uL - Ab_vol

        # ensure that the stock solution is more concentrated than the target concentration
        if Ab_vol > working_volume_uL:
            raise ValueError(
                f"Stock {source_tube} ({stock_concentration} mg/mL) is more dilute "
                f"than the target concentration ({working_concentration} mg/mL) "
                f"Lower the target concentration."
            )
        # warn if the stock volume is too small for the P20 to pipette accurately
        if Ab_vol < p20.min_volume:
            protocol.comment(
                f"WARNING: stock {source_tube} ({stock_concentration} mg/mL) needs only "
                f"{Ab_vol:.2f} µL, below the P20 minimum ({p20.min_volume} µL); accuracy "
                "is reduced — consider pre-diluting this stock."
            )

        # append the calculated volumes to the respective lists
        Ab_volumes.append(Ab_vol)
        diluent_volumes.append(diluent_vol)

    # Visualize liquids ======================================================================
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

    # chill the antibody block before preparing working solutions
    cold_block.set_temperature(COLD_TEMP_C)

    # prepare equimolar antibody solutions
    p20.pick_up_tip()

    for i, source_tube in enumerate(tube_coordinates):
   
        # transfer the calculated volumes of diluent to the working solution tubes
        if diluent_volumes[i] <= 0:  # stock already at working concentration
            continue
        p20.aspirate(diluent_volumes[i], diluent)
        p20.dispense(diluent_volumes[i], working_tubes[i])
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    for i, source_tube in enumerate(tube_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], stock_tubes[i])
        p20.dispense(Ab_volumes[i], working_tubes[i])

        # mix the solution in the working solution tube
        p20.blow_out()
        p20.touch_tip(speed=35)
        # mix volume must stay below the 7 µL in the tube or the tip pulls air
        p20.mix(10, min(5, working_volume_uL * 0.7), working_tubes[i])
        p20.drop_tip()


    # 1. Linker conjugation ============================================================================
    # Calculate volumes required
    linker_per_sample = [ANTIBODY_WORKING_UG * LINKER_UL_PER_UG_ANTIBODY] * NUM_ANTIBODIES
    linker_total = sum(linker_per_sample) * LINKER_OVERAGE  # extra so the last tubes aren't short
    linker1_vol = round(linker_total * LINKER1_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)
    linker2_vol = round(linker_total * LINKER2_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)

    # Show current step
    cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module
    protocol.comment(
        f"STEP 1: Linker mix ({linker1_vol} µL Linker 1 + {linker2_vol} µL Linker 2) in PCR plate {linker_mix.well_name}, slot 7"
    )

    # Add Linker 2 and Linker 1 at 1:10 ratio
    # configure flow rates
    # p20.flow_rate.aspirate = 0.25
    # p20.flow_rate.dispense = 0.5
    # p20.flow_rate.blow_out = 5

    # Linker 1 volume can exceed the P20's 20 µL, so move it in equal chunks with one tip
    n_chunks_l1 = -(-linker1_vol // p20.max_volume)  # ceiling division
    chunk_l1 = round(linker1_vol / n_chunks_l1, 2)

    p20.pick_up_tip()
    for _ in range(int(n_chunks_l1)):
        p20.aspirate(chunk_l1, linker1)  # aspirate from linker 1 tube
        dispense_loc = linker_mix.bottom(z=1.0).move(types.Point(x=1.0, y=0, z=0))
        p20.dispense(chunk_l1, dispense_loc)  # dispense into linker mix tube

        # blow out and smearing to ensure complete transfer
        p20.blow_out()
        p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
        p20.move_to(linker_mix.top(z=2), speed=50)

    p20.drop_tip()

    # adding linker 2 (must stay <= 20 µL for a single P20 transfer)
    if linker2_vol > p20.max_volume:
        raise ValueError(f"Linker 2 volume {linker2_vol} µL exceeds the P20 max ({p20.max_volume} µL)")

    p20.pick_up_tip()
    p20.aspirate(linker2_vol, linker2)  # aspirate from linker 2 tube
    p20.dispense(linker2_vol, linker_mix)  # dispense into linker mix tube

    # gently mix the solution by pipetting up and down
    p20.mix(5, 5, rate=1, location=linker_mix)

    # blow out and smearing to ensure complete transfer
    p20.blow_out()  
    p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
    p20.move_to(linker_mix.top(z=2), speed=50)

    p20.drop_tip()
    
    # Incubate for 2 hours at 37°C
    heat_plus_cold_block.set_temperature(HOT_TEMP_C)  # Turn on temperature module
    protocol.pause(
        "INCUBATION: linker conjugation for 2 hr at 37°C on the slot 7 block. "
        "Start your own timer now, and press RESUME when the 2 hr are up."
    )


    # 2. Crosslink Linker 1 to antibody =========================================================
    # Calculate volumes required
    linker_per_sample = [ANTIBODY_WORKING_UG * LINKER_UL_PER_UG_ANTIBODY] * NUM_ANTIBODIES

    heat_plus_cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module

    # Show current step
    protocol.comment("STEP 2: Adding linker product to antibodies")

    # Mix 1 µL of Linker 1/2 per 1 µg of antibody in a LoBind 1.5 mL Eppendorf tube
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

        # Mix - gently pipette up and down with the same tip (no new tip needed).
        # Keep mix volume below the liquid volume so the tip doesn't pull air / foam.
        p20.mix(8, mix_ul, ab_tube.bottom(z=0.5), rate=0.5)

        # Briefly spin down - the robot can't centrifuge, so instead make sure all the
        # liquid ends up at the bottom of the tube:
        # 1) slow final dispense + blow out right at the bottom
        protocol.delay(seconds=2)  # let liquid drain from the tip
        p20.blow_out(ab_tube.bottom(z=1.0))
        # 2) drag the tip slowly down the wall to sweep droplets into the pool
        p20.move_to(ab_tube.bottom(z=4.0).move(types.Point(x=1.3, y=0, z=0)), speed=10)
        p20.move_to(ab_tube.bottom(z=0.5).move(types.Point(x=1.3, y=0, z=0)), speed=5)
        # 3) leave slowly so no droplet is carried out on the tip
        p20.move_to(ab_tube.top(z=2), speed=20)
        p20.drop_tip()

    # MANUAL - Close cap + place sideways on ice under UV for 2 hours
    # Pause robot while client does UV crosslinking
    protocol.pause(
        f"MANUAL UV CROSSLINK: cap tubes, place sideways on ice under ~365 nm UV for "
        f"120 min. Then return tubes (caps open) to the SAME positions and resume."
    )




    # 3. Clean up with MWCO filter (remove unbound linkers) =====================

    heat_plus_cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module

    # Show current step
    protocol.comment(f"STEP 3: Top up to 500 µL with storage buffer")

    # Show current step
    protocol.comment(
        "Top up each antibody tube to 500 µL, then transfer 500 µL into the "
        "filter tube on the work block"
    )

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
        p1000.mix(
            TOPUP_MIX_REPS, TOPUP_MIX_VOL_UL, tube.bottom(BOTTOM_MM),
            rate=TOPUP_MIX_RATE,
        )
        p1000.aspirate(TOPUP_TOTAL_UL, tube.bottom(BOTTOM_SMALL_MM))
        protocol.delay(seconds=TOPUP_DELAY_SEC)
        p1000.dispense(TOPUP_TOTAL_UL, target.bottom(BOTTOM_MM + WORK_BLOCK_Z_OFFSET_MM))
        p1000.blow_out(target.bottom(BOTTOM_MM + WORK_BLOCK_Z_OFFSET_MM))
        p1000.drop_tip()

    cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module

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

    # re-sync the ledger: the user spun the tubes down to ~15 uL
    recovered_liq = protocol.define_liquid(
        "Recovered Sample", "~15 uL after spin", "#80ED99")
    work_block.load_empty(filtered_tubes)
    work_block.load_liquid(filtered_tubes, 15, recovered_liq)

    # Show current step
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

    # 4. Conjugate Linker 2 to Tn5 enzyme ===================================
    heat_plus_cold_block.set_temperature(ROOM_TEMP_C)  # Set temperature module

    # Show current step
    protocol.comment(f"STEP 4: Adding 0.88 µL Tn5 enzyme 1 to each sample")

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

    protocol.pause(
        "INCUBATION: {} min at room temperature, protected from light. "
        "You can now take the Tn5-1 tube out of work block A1. "
        "Press RESUME to continue.".format(INCUBATION_MINUTES)
    )

    # Show current step
    protocol.comment("STEP 4 QC: 2 µL from each tube to plate row H")

    for tube, target in zip(filtered_tubes, qc2):
        p20.pick_up_tip()
        p20.aspirate(QC_ALIQUOT_UL, tube.bottom(BOTTOM_SMALL_MM + WORK_BLOCK_Z_OFFSET_MM))
        p20.dispense(QC_ALIQUOT_UL, target.bottom(1))
        p20.drop_tip()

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


    # 5. Dimerise Tn5 to form an active enzyme complex =====================================
    cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module
    heat_plus_cold_block.set_temperature(ROOM_TEMP_C)  # Set temperature module

    # 20x Master Mix (483.0 µL in total) to mastermix (reagent_block C1)
    protocol.comment(f"STEP 5: Building 20x dimerisation master mix (483.0 µL) in C1 (slot 6)")

    # 1) Water: 5.2 µL (P20)
    p20.pick_up_tip()
    p20.aspirate(5.2, water.bottom(1.0))
    p20.dispense(5.2, mastermix.bottom(2.0))
    p20.blow_out(mastermix.top(-2))
    p20.touch_tip(mastermix, v_offset=-2, speed=20)
    p20.drop_tip()

    # 2) Annealing buffer: 110 µL
    p1000.pick_up_tip()
    p1000.aspirate(110.0, annealing_buffer.bottom(2.0), flow_rate=30.0)
    protocol.delay(seconds=3.0)
    p1000.move_to(annealing_buffer.top(2), speed=15.0)
    p1000.dispense(110.0, mastermix.bottom(2.0), flow_rate=25.0, push_out=15.0)
    protocol.delay(seconds=3.0)
    p1000.move_to(mastermix.top(2), speed=15.0)
    p1000.touch_tip(mastermix, v_offset=-2, speed=20)
    p1000.drop_tip()

    # 3) 100% Glycerol: 252 µL (P1000, 99% glycerol settings);
    #    then mix the partial master mix (~69% glycerol -> 90% settings)
    p1000.pick_up_tip()
    glycerol_transfer(protocol, p1000, GLYCEROL_SETTINGS["p1000"][99], 252.0, glycerol, mastermix,
                      mix_after=(5, 220.0, GLYCEROL_SETTINGS["p1000"][90]))
    p1000.drop_tip()

    # 4) Adapter mix: 71.2 µL -> 4 x 17.8 µL
    for i in range(4):
        p20.pick_up_tip()
        p20.aspirate(17.8, adapter_mix.bottom(1.0 + WORK_BLOCK_Z_OFFSET_MM))
        p20.dispense(17.8, mastermix.bottom(2.0))
        p20.blow_out(mastermix.top(-2))
        p20.touch_tip(mastermix, v_offset=-2, speed=20)
        p20.drop_tip()

    # 5) Tn5_2: 44.6 µL -> 14.87 + 14.87 + 14.86 µL
    for vol in (14.87, 14.87, 14.86):
        p20.pick_up_tip()
        p20.aspirate(vol, tn5_2.bottom(1.0 + WORK_BLOCK_Z_OFFSET_MM), flow_rate=3.0)
        protocol.delay(seconds=1.0)
        p20.dispense(vol, mastermix.bottom(2.0), flow_rate=3.0, push_out=1.0)
        protocol.delay(seconds=1.0)
        p20.touch_tip(mastermix, v_offset=-2, speed=20)
        p20.drop_tip()

    # 6) mix 483 µL Master Mix uniformly (300 µL x 10); ~52% glycerol -> 50% settings
    p1000.pick_up_tip()
    mm_s = GLYCEROL_SETTINGS["p1000"][50]
    glycerol_mix(protocol, p1000, mm_s, 10, 300.0, mastermix)
    p1000.move_to(mastermix.top(2), speed=mm_s["withdraw"])
    old_bo = p1000.flow_rate.blow_out
    p1000.flow_rate.blow_out = mm_s["blowout"]
    p1000.blow_out(mastermix.top(-2))
    p1000.flow_rate.blow_out = old_bo
    p1000.drop_tip()

    # 7) 24.15 µL (12.08 + 12.07 µL) to the 12 recovered sample tubes
    protocol.comment(f"Distributing 24.15 µL master mix to each enzyme complex (~{ENZYME_COMPLEX_UL} µL)")
    # Master mix is ~52% glycerol -> P20 90% settings; the final mix in the
    # sample tube (~36% glycerol after both additions) -> P20 10% settings
    for ab_tube in filtered_tubes:
        for idx, vol in enumerate((12.08, 12.07)):
            p20.pick_up_tip()
            glycerol_transfer(protocol, p20, GLYCEROL_SETTINGS["p20"][90], vol, mastermix, ab_tube,
                              dest_z=2.0 + WORK_BLOCK_Z_OFFSET_MM,
                              mix_after=(8, 15.0, GLYCEROL_SETTINGS["p20"][10]) if idx == 1 else None)
            p20.drop_tip()

    # Incubate for 1 hour at RT
    protocol.pause(
        "INCUBATION: Tn5 dimerisation for 1 hr at room temperature. "
        "Start your own timer now, and press RESUME when the hour is up."
    )


    # End of run =========================================================
    cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module
