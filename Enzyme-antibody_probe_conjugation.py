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


# Fixed constants
# Linker ratio: 1 µL Linker 2 per 10 µL Linker 1
LINKER1_PARTS = 10
LINKER2_PARTS = 1

# Linker volume per µg of antibody
LINKER_UL_PER_UG_ANTIBODY = 1.0

# Per-sample dimerisation recipe (enzyme complex 11.88 µL already in tube)
DIMER_RECIPE_UL = {  # order = order added to master mix (enzyme last)
    "water": 0.26,
    "annealing_buffer": 5.5,
    "glycerol": 12.6,
    "adapter_mix": 3.56,
    "tn5_2": 2.23,
}

# Temperature definitions
ROOM_TEMP_C = 22
COLD_TEMP_C = 4


def run(protocol: protocol_api.ProtocolContext):

    # Load in parameters selected in the Opentrons App
    params = protocol.params

    # Define parameters
    n = params.num_samples
    SAMPLES = [
        {
        "name": f"Ab{i + 1}",
        "antibody_ug": params.antibody_ug,
        "antibody_volume_ul": params.antibody_volume_ul,
        }
        for i in range(n)
    ]

    OVERAGE = params.overage
    LINKER_INCUBATION_TEMP_C = params.linker_incubation_temp_c
    LINKER_INCUBATION_MIN = params.linker_incubation_min
    UV_MINUTES = params.uv_minutes
    CLEANUP_TOTAL_UL = params.cleanup_total_ul
    QC_VOLUME_UL = params.qc_volume_ul
    TN5_1_VOLUME_UL = params.tn5_1_volume_ul
    TN5_CONJ_MIN = params.tn5_conj_min
    DIMER_MIN = params.dimer_min
    DRY_RUN = params.dry_run

    def incubate(minutes, msg):
        if DRY_RUN:
            protocol.comment(f"DRY RUN — skipping {minutes} min: {msg}")
        else:
            protocol.delay(minutes=minutes, msg=msg)


    # Define labware
    # Tips
    tips20 = [protocol.load_labware("opentrons_96_tiprack_20ul", s) for s in (7, 8)]
    tips1000 = [protocol.load_labware("opentrons_96_tiprack_1000ul", 9)]
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=tips20)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=tips1000)

    # Temperature modules
    cold_mod = protocol.load_module("temperature module", 1)
    cold = cold_mod.load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn_mod = protocol.load_module("temperature module", 3)
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")

    # We have to replace with a custom labware definition for UFC5100 filters in
    # collection tubes once measured; a 1.5 mL rack is used as a stand-in.
    filters = protocol.load_labware(
        "opentrons_24_tuberack_nest_1.5ml_snapcap", 4, "MWCO filters (UFC5100)"
    )
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "RT reagents")
    conicals = protocol.load_labware("opentrons_15_tuberack_falcon_15ml_conical", 6)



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