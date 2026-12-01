from opentrons import protocol_api

metadata = {
    "protocolName": "High-throughput enzyme-antibody probe conjugation",
    "description": "Linker conjugation, antibody crosslinking, MWCO clean-up prep, "
    "Tn5 conjugation and dimerisation, with QC sampling.",
    "author": "Group 2",
}

requirements = {"robotType": "OT-2", "apiLevel": "2.26"}

# Runtime parameters - client can set experiment parameters in the Opentrons App to start a run
# no code edits required.

def add_parameters(parameters: protocol_api.ParameterContext):
    # Samples = antibody
    parameters.add_int(
        variable_name="num_samples",
        display_name="Number of antibodies",
        description="Antibody tubes loaded in slot 3 from B1 onwards (B1-B6, C1-C6, D1-D4).",
        default=4,
        minimum=1,
        maximum=16,
    )
    parameters.add_float(
        variable_name="antibody_ug",
        display_name="Mass of antibody per tube",
        description="Mass of antibody in each tube. 1 µL linker product is added per µg.",
        default=10.0,
        minimum=1.0,
        maximum=20.0,
        unit="µg",
    )
    parameters.add_float(
        variable_name="antibody_volume_ul",
        display_name="Antibody volume per tube",
        description="Starting liquid volume in each antibody tube.",
        default=10.0,
        minimum=1.0,
        maximum=200.0,
        unit="µL",
    )

    # Reagents = enzyme
    parameters.add_float(
        variable_name="tn5_1_volume_ul",
        display_name="Tn5 enzyme 1 per sample",
        description="Volume of Tn5 enzyme 1 added to each sample (varies by batch).",
        default=0.88,
        minimum=0.5,
        maximum=10.0,
        unit="µL",
    )

    # Incubations
    parameters.add_int(
        variable_name="linker_incubation_min",
        display_name="Linker incubation",
        description="Step 1: Linker 1 + Linker 2 incubation time at the temperature below.",
        default=120,
        minimum=1,
        maximum=480,
        unit="min",
    )
    parameters.add_int(
        variable_name="linker_incubation_temp_c",
        display_name="Linker incubation temp",
        description="Step 1 reaction-block temperature.",
        default=37,
        minimum=20,
        maximum=95,
        unit="°C",
    )
    parameters.add_int(
        variable_name="uv_minutes",
        display_name="UV crosslink time (manual)",
        description="Shown in the pause message for the manual UV step.",
        default=120,
        minimum=1,
        maximum=480,
        unit="min",
    )
    parameters.add_int(
        variable_name="tn5_conj_min",
        display_name="Tn5 conjugation time",
        description="Step 4 incubation at room temperature.",
        default=60,
        minimum=1,
        maximum=480,
        unit="min",
    )
    parameters.add_int(
        variable_name="dimer_min",
        display_name="Dimerisation time",
        description="Step 5 incubation at room temperature.",
        default=60,
        minimum=1,
        maximum=480,
        unit="min",
    )

    # Clean-up
    parameters.add_int(
        variable_name="cleanup_total_ul",
        display_name="MWCO load volume",
        description="Step 3: each sample is topped up to this volume with storage buffer.",
        default=500,
        minimum=100,
        maximum=500,
        unit="µL",
    )
    parameters.add_float(
        variable_name="qc_volume_ul",
        display_name="QC sample volume",
        description="Volume taken into cold 0.2 mL tubes at each QC point.",
        default=2.0,
        minimum=1.0,
        maximum=5.0,
        unit="µL",
    )
    parameters.add_float(
        variable_name="overage",
        display_name="Master-mix overage",
        description="Multiplier for shared mixes to cover dead volume (1.15 = 15% extra).",
        default=1.15,
        minimum=1.0,
        maximum=1.5,
    )

    # For dry-runs
    parameters.add_bool(
        variable_name="dry_run",
        display_name="Dry run",
        description="Skip incubation timers (for testing with water). Never use for real samples.",
        default=False,
    )

def run(protocol: protocol_api.ProtocolContext):
    tips = protocol.load_labware("opentrons_96_tiprack_300ul", 1)
    reservoir = protocol.load_labware("4ti0131_12_reservoir_21000ul", 2)
    plate = protocol.load_labware("costar3370flatbottomtransparent_96_wellplate_200ul", 3)
    left_pipette = protocol.load_instrument(
        "p300_multi_gen2", "left", tip_racks=[tips]
    )

    # distribute diluent
    left_pipette.transfer(100, reservoir["A1"], plate.columns()[1:])

    # no loop, 8-channel pipette

    # save the destination row to a variable
    row = plate.rows()[0]

    # transfer stock solution to first well in column
    left_pipette.pick_up_tip()
    left_pipette.transfer(200, reservoir["A4"], row[0], new_tip='never', blow_out=True, blowout_location= 'destination well')
    left_pipette.touch_tip(speed=35)

    # dilute the sample down the row
    left_pipette.transfer(100, row[:10], row[1:11], mix_after=(3, 50), new_tip='never', blow_out=True, blowout_location= 'destination well')
    left_pipette.transfer(100, row[10], reservoir["A3"], new_tip='never')
    left_pipette.drop_tip()

# 1. Conjugate Linker 1 to Linker 2
# Add 1 µL of Linker 2 (330 µM) to 10 µL of Linker 1 (33 µM)
# Gently mix
# Briefly spin down - in the robot's case, we just need to make it accurately at the bottom of tube.
# Incubate for 2 hours at 37°C

# 2. Crosslink Linker 1 to antibody
# Mix 1 µL of Linker 1/2 per 1 µg of antibody in a LoBind 1.5 mL Eppendorf tube
# Mix
# Briefly spin down - in the robot's case, we just need to make it accurately at the bottom of tube.
# MANUAL - Close cap + place sideways on ice under UV for 2 hours

# 3. Clean up with MWCO filter (remove unbound linkers)
# Add 500 µL of Storage Buffer
# Transfer 500 µL to a 100 kDa MWCO filter fitted with collection tube (UFC5100)
# MANUAL - Centrifuge down to 15 µL, separate filter from collection tube, transfer filter in a new tube, centrifuge again -> sample in tube
# Transfer 2 µL to 0.2 mL tube (4°C) for QC (SDS-PAGE)

# 4. Conjugate Linker 2 to Tn5 enzyme
# Add 0.88 µL of Tn5 enzyme to 13 µL cleaned-up antibody-linker product
# Incubate for 1 hour at RT.
# Transfer 2 µL to 0.2 mL tube (4°C) for QC (SDS-PAGE)

# 5. Dimerise Tn5 to form an active enzyme complex
# Add 11.88 µL enzyme complex, 2.23 µL Tn5 enzyme 2 (20 µM), 3.56 µL adapter mix (50 µM), annealing buffer (5.5. µL), glycerol (12.6 µL), nuclease-free water (0.26 µL)
# Incubate for 1 hour at RT