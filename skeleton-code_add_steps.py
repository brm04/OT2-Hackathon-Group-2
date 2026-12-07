from typing import Any, cast

from opentrons import protocol_api
from opentrons import types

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
# Temperature definitions
ROOM_TEMP_C = 22
COLD_TEMP_C = 4

# Linker ratio: 1 µL Linker 2 per 10 µL Linker 1
LINKER1_RATIO = 10
LINKER2_RATIO = 1

# Linker volume per µg of antibody
LINKER_UL_PER_UG_ANTIBODY = 1.0

# Approx. volume left after MWCO clean-up
RECOVERED_SAMPLE_UL = 15

# Per-sample dimerisation recipe (enzyme complex 11.88 µL already in tube)
DIMER_RECIPE_UL = {  # order = order added to master mix (enzyme last)
    "water": 0.26,
    "annealing_buffer": 5.5,
    "glycerol": 12.6,
    "adapter_mix": 3.56,
    "tn5_2": 2.23,
}
ENZYME_COMPLEX_UL = 11.88


def run(protocol: protocol_api.ProtocolContext):

    # Load in parameters selected in the Opentrons App
    params: Any = protocol.params  # RTP attributes are added at runtime

    n = params.num_samples
    OVERAGE = params.overage
    LINKER_INCUBATION_TEMP_C = params.linker_incubation_temp_c
    LINKER_INCUBATION_MIN = params.linker_incubation_min
    DRY_RUN = params.dry_run
    

    # Define deck ========================================
    # Tips
    tips20 = [protocol.load_labware("opentrons_96_tiprack_20ul", s) for s in (1, 2)]
    tips1000 = [protocol.load_labware("opentrons_96_tiprack_1000ul", 3)]

    # Pipettes
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=tips20)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=tips1000)

    # Temperature modules
    cold_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 6))
    rxn_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 4))

    # Tube racks - on top of temperature modules
    cold = cold_mod.load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")

    # Filter with tube
    filters = protocol.load_labware(
        "opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "MWCO filters (UFC5100)"
    )

    # Reagent tube racks
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 8, "RT reagents")
    conicals = protocol.load_labware("opentrons_15_tuberack_falcon_15ml_conical", 9)


    # Define reagent locations =================================================
    # Quality control wells
    qc_wells   = cold.wells()[16:]
    qc_cleanup = qc_wells[:n]
    qc_tn5     = qc_wells[n : 2 * n]

    # Linker mix
    linker_mix = rxn["A1"]

    # Dimerisation master mix
    dimer_mm   = rxn["A2"]

    # Samples
    sample_tubes = [w for row in rxn.rows()[1:] for w in row][:n]

    # Filtered samples
    filter_tubes = [filters.wells_by_name()[t.well_name] for t in sample_tubes]

    # 4°C reagents
    tn5_1    = cold["A1"]
    tn5_2    = cold["B1"]
    adapters = cold["C1"]

    # RT reagents
    linker1          = reagents["A1"]
    linker2          = reagents["A2"]
    annealing_buffer = reagents["A3"]
    glycerol         = reagents["A4"]
    water            = reagents["A5"]
    storage_buffer   = conicals["A1"]


    # Define global helpers
    # Define liquid tags ================================================
    def tag(wells, name, vol, color):
        liquid = protocol.define_liquid(name, display_color=color)
        for w in wells if isinstance(wells, list) else [wells]:
            if vol > w.max_volume:
                raise ValueError(
                        f"{name}: {vol:.0f} µL needed but {w.display_name} holds {w.max_volume:.0f} µL"
                )
            w.load_liquid(liquid, volume=vol)
            protocol.comment(f"Load: {name} >= {vol:.1f} µL -> {w.display_name}")

    # Define incubation ================================================
    def incubate(minutes, msg):
        if DRY_RUN:
            protocol.comment(f"DRY RUN — skipping {minutes} min: {msg}")
        else:
            protocol.delay(minutes=minutes, msg=msg)
    

    # 1. Conjugate Linker 1 to Linker 2 =======================================
    
    # Calculate volumes required
    linker_per_sample = [params.antibody_ug * LINKER_UL_PER_UG_ANTIBODY] * n
    linker_total = sum(linker_per_sample) * OVERAGE
    linker1_vol = round(linker_total * LINKER1_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)
    linker2_vol = round(linker_total * LINKER2_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)

    # Define specific helpers


    # Tag
    tag(linker1, "Linker 1 (33 µM)", linker1_vol + 5, "#4CAF50")
    tag(linker2, "Linker 2 (330 µM)", linker2_vol + 5, "#8BC34A")

    # Show current step
    cold_mod.set_temperature(COLD_TEMP_C)  # Set temperature module
    protocol.comment(
        f"STEP 1: Linker mix ({linker1_vol} µL Linker 1 + {linker2_vol} µL Linker 2) in slot 3 A1"
    )

    # Add Linker 2 (330 µM) and Linker 1 (33 µM) at 1:10 ratio
    # distributing 10 uL of linker 1
    p20.configure_for_volume(linker1_vol)  # configure pipette for calculated linker 1 volume

    # configure flow rates
    # p20.flow_rate.aspirate = 0.25
    # p20.flow_rate.dispense = 0.5
    # p20.flow_rate.blow_out = 5

    p20.pick_up_tip()
    p20.aspirate(linker1_vol, linker1)  # aspirate from linker 1 tube
    dispense_loc = linker_mix.bottom(z=1.0).move(types.Point(x=1.0, y=0, z=0))
    p20.dispense(linker1_vol, dispense_loc)  # dispense into linker mix tube

    # blow out and smearing to ensure complete transfer
    p20.blow_out()  
    p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
    p20.move_to(linker_mix.top(z=2), speed=50)

    p20.drop_tip()

    # adding linker 2
    p20.configure_for_volume(linker2_vol)  # configure pipette for calculated linker 2 volume

    # configure flow rates?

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
    # measure how long it takes to run antibody prepper, substract that time from 2 hours
    rxn_mod.set_temperature(LINKER_INCUBATION_TEMP_C)  # Turn on temperature module
    incubate(LINKER_INCUBATION_MIN, f"Linker conjugation at {LINKER_INCUBATION_TEMP_C} °C")

    # add antibody_prepper.py here

    # 2. Crosslink Linker 1 to antibody ========================================
    # Load in parameters selected in the Opentrons App
    SAMPLES = [
        {
            "name": f"Ab{i + 1}",
            "antibody_ug": params.antibody_ug,
            "antibody_volume_ul": params.antibody_volume_ul,
        }
        for i in range(n)
    ]

    # Define specific helpers


    # Calculate volumes required
    linker_per_sample = [s["antibody_ug"] * LINKER_UL_PER_UG_ANTIBODY for s in SAMPLES]
    
    # Tag
    tag(linker_mix, "Linker mix (from step 1)", sum(linker_per_sample) * OVERAGE, "#689F38")
    tag(sample_tubes, "Antibody", params.antibody_volume_ul, "#7E57C2")

    rxn_mod.set_temperature(COLD_TEMP_C)  # Set temperature module

    # Pause robot while client loads antibody tubes
    protocol.pause(
        "Load antibody LoBind tubes (caps open) into slot 3 block: "
        + ", ".join(f"{s['name']}->{t.well_name}" for s, t in zip(SAMPLES, sample_tubes))
        + ". Resume when ready."
    )
    
    # Show current step
    protocol.comment("STEP 2: Adding linker product to antibodies")

    # Mix 1 µL of Linker 1/2 per 1 µg of antibody in a LoBind 1.5 mL Eppendorf tube
    # Mix
    # Briefly spin down - in the robot's case, we just need to make it accurately at the bottom of tube.
    # MANUAL - Close cap + place sideways on ice under UV for 2 hours


    # 3. Clean up with MWCO filter (remove unbound linkers) =====================
    # Load in parameters selected in the Opentrons App
    UV_MINUTES = params.uv_minutes
    CLEANUP_TOTAL_UL = params.cleanup_total_ul

    # Define specific helpers


    # Calculate volumes required
    linker_per_sample = [s["antibody_ug"] * LINKER_UL_PER_UG_ANTIBODY for s in SAMPLES]
    buffer_vols = []
    for s, linker_ul in zip(SAMPLES, linker_per_sample):
        buf = CLEANUP_TOTAL_UL - s["antibody_volume_ul"] - linker_ul
        if buf <= 0:
            raise ValueError(f"{s['name']}: antibody + linker already exceed {CLEANUP_TOTAL_UL} µL")
        buffer_vols.append(buf)
    storage_buffer_start = sum(buffer_vols) + 1000

    # Tag
    tag(storage_buffer, "Storage buffer", storage_buffer_start, "#90CAF9")
    tag(
        sample_tubes,
        "Antibody + linker (from step 2)",
        params.antibody_volume_ul + params.antibody_ug * LINKER_UL_PER_UG_ANTIBODY,
        "#5E35B1",
    )

    rxn_mod.set_temperature(COLD_TEMP_C)  # Set temperature module
    
    # Pause robot while client does UV crosslinking
    protocol.pause(
        f"MANUAL UV CROSSLINK: cap tubes, place sideways on ice under ~365 nm UV for "
        f"{UV_MINUTES} min. Then return tubes (caps open) to the SAME positions and resume."
    )

    # Show current step
    protocol.comment(f"STEP 3: Top up to {CLEANUP_TOTAL_UL} µL with storage buffer")
    
    # Add 500 µL of Storage Buffer

    # Transfer 500 µL to a 100 kDa MWCO filter fitted with collection tube (UFC5100)


    # 4. Conjugate Linker 2 to Tn5 enzyme ===================================
    # Load in parameters selected in the Opentrons App
    QC_VOLUME_UL = params.qc_volume_ul
    TN5_1_VOLUME_UL = params.tn5_1_volume_ul
    TN5_CONJ_MIN = params.tn5_conj_min

    # Define specific helpers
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
        protocol.comment(f"QC sampling ({label}): {QC_VOLUME_UL} µL -> cold 0.2 mL tubes")
        for src, dst in zip(sources, dests):
            add_small(src, dst, QC_VOLUME_UL, mix_vol=0)

    # Tag liquids
    tag(tn5_1, "Tn5 enzyme 1", TN5_1_VOLUME_UL * n + 3, "#FFC107")
    tag(sample_tubes, "Recovered sample (from step 3)", RECOVERED_SAMPLE_UL, "#3949AB")
    
    cold_mod.set_temperature(COLD_TEMP_C)  # Set temperature module

    # MANUAL - Centrifuge down to 15 µL, separate filter from collection tube, transfer filter in a new tube, centrifuge again -> sample in tube
    # Pause robot while client does MWCO clean up
    protocol.pause(
        "MANUAL MWCO CLEAN-UP: cap filters, balance rotor, spin 14,000 g ~18 min "
        "(10-30 min) until ~15 µL remains. Invert each filter into a NEW LoBind tube, "
        "spin 1,000 g 2 min. Place recovered-sample tubes in slot 3 at the SAME positions "
        "as the antibody tubes (caps open). Resume when ready."
    )
    
    # Transfer 2 µL to 0.2 mL tube (4°C) for QC (SDS-PAGE)
    take_qc(sample_tubes, qc_cleanup, "post-cleanup")

    rxn_mod.set_temperature(ROOM_TEMP_C)  # Set temperature module

    # Show current step
    protocol.comment(f"STEP 4: Adding {TN5_1_VOLUME_UL} µL Tn5 enzyme 1 to each sample")

    # Add 0.88 µL of Tn5 enzyme to 13 µL cleaned-up antibody-linker product
    
    
    # Incubate for 1 hour at RT.
    incubate(TN5_CONJ_MIN, "Tn5 conjugation at room temperature")
    
    # Transfer 2 µL to 0.2 mL tube (4°C) for QC (SDS-PAGE)
    take_qc(sample_tubes, qc_tn5, "post-Tn5 conjugation")


    # 5. Dimerise Tn5 to form an active enzyme complex
    # Load in parameters selected in the Opentrons App
    DIMER_MIN = params.dimer_min

    # Specific helpers


    # Calculate volumes required
    mm_per_sample = sum(DIMER_RECIPE_UL.values())
    mm_vols = {k: round(v * n * OVERAGE, 2) for k, v in DIMER_RECIPE_UL.items()}

    # Tag
    tag(annealing_buffer, "Annealing buffer", mm_vols["annealing_buffer"] + 10, "#CE93D8")
    tag(glycerol, "Glycerol", mm_vols["glycerol"] + 20, "#E0E0E0")
    tag(water, "Nuclease-free water", mm_vols["water"] + 10, "#B3E5FC")
    tag(tn5_2, "Tn5 enzyme 2 (20 µM)", mm_vols["tn5_2"] + 3, "#FF9800")
    tag(adapters, "Adapter mix (50 µM)", mm_vols["adapter_mix"] + 3, "#F44336")
    tag(sample_tubes, "Enzyme complex (from step 4)", ENZYME_COMPLEX_UL, "#1E88E5")

    cold_mod.set_temperature(COLD_TEMP_C)  # Set temperature module
    rxn_mod.set_temperature(ROOM_TEMP_C)  # Set temperature module

    # Make master mix
    # Show current step
    protocol.comment(
        f"STEP 5: Building dimerisation master mix ({mm_per_sample:.2f} µL/sample x "
        f"{n} x {OVERAGE}) in slot 3 A2"
    )


    # Distribute master mix to each enzyme complex
    # Show current step
    protocol.comment(f"Distributing master mix to each enzyme complex (~{ENZYME_COMPLEX_UL} µL)")

    # Incubate for 1 hour at RT
    incubate(DIMER_MIN, "Tn5 dimerisation at room temperature")


    # End of run =========================================================
    rxn_mod.set_temperature(COLD_TEMP_C)  # Set temperature module

    # Show current step
    protocol.comment(
        f"DONE. Final probes (~36 µL) in slot 3: "
        + ", ".join(f"Ab{i + 1}={t.well_name}" for i, t in enumerate(sample_tubes))
        + f". QC tubes in slot 1: post-cleanup {qc_cleanup[0].well_name}-{qc_cleanup[-1].well_name}, "
        f"post-Tn5 {qc_tn5[0].well_name}-{qc_tn5[-1].well_name}. Both blocks held at "
        f"{COLD_TEMP_C} °C — keep QC tubes protected from light; deactivate modules when collected."
    )