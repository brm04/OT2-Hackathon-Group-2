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

# USER INPUT REQUIRED =======================================================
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


def run(protocol: protocol_api.ProtocolContext):
    # Labware definitions ======================================================================
    # Tips and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", 10)
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", 11)
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", 9)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    # Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", 6)

    # Heat + cold block
    heat_plus_cold_block = protocol.load_module("temperature module", 7)
    pcr_block = heat_plus_cold_block.load_labware("biorad_96_wellplate_200ul_pcr", "linker mix + SDS-PAGE samples")    

    # Cold block
    cold_block = protocol.load_module("temperature module", 1)
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "1.5mL Block")

    # Work block
    work_block = protocol.load_labware("opentrons_24_tuberack_eppendorf_1.5ml_safelock_snapcap", 3, "Filtered samples, enzymes and adapter mix (temporary)")


    # Define reagent locations =======================================================================
    # ADD LIQUID DEFINITIONS
    # Linkers
    linker1 = reagent_block["A5"]
    linker2 = reagent_block["A6"]
    linker_mix = pcr_block["A1"]

    # Antibody stock solutions
    ab1_stock = antibody_block["A1"]
    ab2_stock = antibody_block["A2"]
    ab3_stock = antibody_block["A3"]
    ab4_stock = antibody_block["A4"]
    ab5_stock = antibody_block["A5"]
    ab6_stock = antibody_block["A6"]
    ab7_stock = antibody_block["B1"]
    ab8_stock = antibody_block["B2"]
    ab9_stock = antibody_block["B3"]
    ab10_stock = antibody_block["B4"]
    ab11_stock = antibody_block["B5"]
    ab12_stock = antibody_block["B6"]
    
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
    tn5_2 = reagent_block["A2"]

    # Dimerisation master mix
    mastermix = reagent_block["C1"]

    # Quality control wells
    qc1 = pcr_block.rows_by_name()["G"][0:12]
    qc2 = pcr_block.rows_by_name()["H"][0:12]

    # Liquid definitions + starting volumes =====================================================
    # Starting volume = what the run consumes x overage + dead volume left in the tube
    DEAD_VOLUME_UL = 10
    REAGENT_OVERAGE = 1.2

    def start_vol(ul_needed):
        return round(ul_needed * REAGENT_OVERAGE + DEAD_VOLUME_UL, 1)

    linker_needed = ANTIBODY_WORKING_UG * LINKER_UL_PER_UG_ANTIBODY * NUM_ANTIBODIES * LINKER_OVERAGE

    liquid_water_diluent = protocol.define_liquid(
        name="Water / diluent",
        description="Nuclease-free water: antibody diluent and dimerisation master mix water",
        display_color="#4FC3F7",
    )
    liquid_linker1 = protocol.define_liquid(
        name="Linker 1", description="Linker 1 (10 parts of linker mix)", display_color="#FF7043"
    )
    liquid_linker2 = protocol.define_liquid(
        name="Linker 2", description="Linker 2 (1 part of linker mix)", display_color="#FFCA28"
    )
    liquid_storage_buffer = protocol.define_liquid(
        name="Storage buffer", description="Storage buffer for 500 µL top-up before MWCO", display_color="#9CCC65"
    )
    liquid_tn5_1 = protocol.define_liquid(
        name="Tn5 enzyme 1", description="Tn5 enzyme for Linker 2 conjugation (0.88 µL/sample)", display_color="#AB47BC"
    )
    liquid_tn5_2 = protocol.define_liquid(
        name="Tn5 enzyme 2", description="Tn5 for dimerisation master mix", display_color="#7E57C2"
    )
    liquid_annealing_buffer = protocol.define_liquid(
        name="Annealing buffer", description="Annealing buffer for dimerisation master mix", display_color="#26A69A"
    )
    liquid_glycerol = protocol.define_liquid(
        name="Glycerol", description="Glycerol for dimerisation master mix (viscous)", display_color="#BDBDBD"
    )
    liquid_adapter_mix = protocol.define_liquid(
        name="Adapter mix", description="Adapter mix for dimerisation master mix", display_color="#EC407A"
    )

    # Water/diluent share reagent_block A1
    diluent.load_liquid(liquid=liquid_water_diluent, volume=1000)
    linker1.load_liquid(liquid=liquid_linker1, volume=start_vol(linker_needed * LINKER1_RATIO / (LINKER1_RATIO + LINKER2_RATIO)))
    linker2.load_liquid(liquid=liquid_linker2, volume=start_vol(linker_needed * LINKER2_RATIO / (LINKER1_RATIO + LINKER2_RATIO)))
    # 500 µL per sample split across the 6 storage buffer tubes
    for tube in storage_buffer:
        tube.load_liquid(liquid=liquid_storage_buffer, volume=start_vol(500 * NUM_ANTIBODIES / len(storage_buffer)))
    tn5_1.load_liquid(liquid=liquid_tn5_1, volume=start_vol(0.88 * NUM_ANTIBODIES))
    tn5_2.load_liquid(liquid=liquid_tn5_2, volume=start_vol(DIMER_RECIPE_UL["tn5_2"] * NUM_ANTIBODIES))
    annealing_buffer.load_liquid(liquid=liquid_annealing_buffer, volume=start_vol(DIMER_RECIPE_UL["annealing_buffer"] * NUM_ANTIBODIES))
    glycerol.load_liquid(liquid=liquid_glycerol, volume=start_vol(DIMER_RECIPE_UL["glycerol"] * NUM_ANTIBODIES))
    adapter_mix.load_liquid(liquid=liquid_adapter_mix, volume=start_vol(DIMER_RECIPE_UL["adapter_mix"] * NUM_ANTIBODIES))

    # Antibody stocks: one liquid per antibody, in the CSV's source tubes
    AB_COLORS = ["#E53935", "#D81B60", "#8E24AA", "#5E35B1", "#3949AB", "#1E88E5",
                 "#00ACC1", "#00897B", "#43A047", "#C0CA33", "#FB8C00", "#6D4C41"]
    for i, row in enumerate(csv.DictReader(ANTIBODY_STOCKS_CSV.splitlines()[1:]), start=1):
        liquid_ab = protocol.define_liquid(
            name=f"Antibody {i} stock",
            description=f"Ab{i} stock, {row['concentration_mg_per_mL']} mg/mL",
            display_color=AB_COLORS[(i - 1) % len(AB_COLORS)],
        )
        antibody_block[row["source_tube"]].load_liquid(liquid=liquid_ab, volume=20)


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
        f"STEP 1: Linker mix ({linker1_vol} µL Linker 1 + {linker2_vol} µL Linker 2) in PCR plate {linker_mix.well_name}, slot 9"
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
    protocol.delay(minutes=120, msg="Linker conjugation: incubating for 2 hr at 37°C")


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

    # Add 500 µL of Storage Buffer    - YUWEN
    # Transfer 500 µL to a 100 kDa MWCO filter fitted with collection tube (UFC5100)

    # 4. Conjugate Linker 2 to Tn5 enzyme ===================================
    # Define helper function for quality control + small volume pipettint
    def add_small(src, dest, vol, mix_vol, viscous=False):
        """Fresh tip, dispense into the liquid at the bottom, then mix in."""
        if vol < p20.min_volume:
            protocol.comment(
                f"WARNING: {vol} µL is below the P20 minimum ({p20.min_volume} µL); "
                "accuracy is reduced — consider pre-diluting this reagent."
            )
        p20.pick_up_tip()
        rate = 0.3 if viscous else 1.0
        p20.aspirate(vol, src.bottom(1), rate=rate)
        if viscous:
            protocol.delay(seconds=3)
        p20.touch_tip(src, v_offset=-2, speed=20)
        p20.dispense(vol, dest.bottom(1), rate=rate)
        if mix_vol:
            p20.mix(6, mix_vol, dest.bottom(1), rate=0.5)
        p20.blow_out(dest.bottom(3))
        p20.touch_tip(dest, v_offset=-3, speed=20)
        p20.drop_tip()
    
    def take_qc(sources, dests, label):
        protocol.comment(f"QC sampling ({label}): 2 µL -> cold 0.2 mL tubes")
        for src, dst in zip(sources, dests):
            add_small(src, dst, 2, mix_vol=0)

    cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module

    # MANUAL - Centrifuge down to 15 µL, separate filter from collection tube, transfer filter in a new tube, centrifuge again -> sample in tube
    # Pause robot while client does MWCO clean up
    protocol.pause(
        "MANUAL MWCO CLEAN-UP: cap filters, balance rotor, spin 14,000 g ~18 min "
        "(10-30 min) until ~15 µL remains. Invert each filter into a NEW LoBind tube, "
        "spin 1,000 g 2 min. Place recovered-sample tubes in slot 3 at the SAME positions "
        "as the antibody tubes (caps open). Resume when ready."
    )

    # Transfer 2 µL to 0.2 mL tube (4°C) for QC (SDS-PAGE)
    take_qc(sample_tubes, qc1, "post-cleanup")

    heat_plus_cold_block.set_temperature(ROOM_TEMP_C)  # Set temperature module

    # Show current step
    protocol.comment(f"STEP 4: Adding 0.88 µL Tn5 enzyme 1 to each sample")

    # Add 0.88 µL of Tn5 enzyme to 13 µL cleaned-up antibody-linker product

    # Incubate for 1 hour at RT.
    protocol.delay(minutes=60, msg="Tn5 1 enzyme conjugation at room temperature")
    
    # Transfer 2 µL to 0.2 mL tube (4°C) for QC (SDS-PAGE)
    take_qc(sample_tubes, qc2, "post-Tn5 conjugation")


    # 5. Dimerise Tn5 to form an active enzyme complex =====================================
    # Calculate volumes required
    mm_per_sample = sum(DIMER_RECIPE_UL.values())
    mm_vols = {k: round(v * 12, 2) for k, v in DIMER_RECIPE_UL.items()}

    cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module
    heat_plus_cold_block.set_temperature(ROOM_TEMP_C)  # Set temperature module

    # Make master mix
    # Show current step
    protocol.comment(
        f"STEP 5: Building dimerisation master mix ({mm_per_sample:.2f} µL/sample x "
        f"12) in slot 8 C1"
    )


    # Distribute master mix to each enzyme complex
    # Show current step
    protocol.comment(f"Distributing master mix to each enzyme complex (~{ENZYME_COMPLEX_UL} µL)")

    # Incubate for 1 hour at RT
    protocol.delay(minutes=60, msg="Tn5 dimerisation at room temperature")


    # End of run =========================================================
    cold_block.set_temperature(COLD_TEMP_C)  # Set temperature module

    # Show final comment
    protocol.comment("a"
    )