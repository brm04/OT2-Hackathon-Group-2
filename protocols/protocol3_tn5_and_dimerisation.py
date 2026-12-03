from typing import Any, cast

from opentrons import protocol_api

metadata = {
    "protocolName": "Probe conjugation 3/3 - Tn5 conjugation + dimerisation",
    "description": "Steps 4-5 (after both MWCO centrifugations): QC sampling, Tn5 conjugation "
    "and dimerisation.",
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
        description="Recovered-sample tubes loaded in slot 3 from B1 onwards (B1-B6, C1-C6, D1-D4).",
        default=4,
        minimum=1,
        maximum=16,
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

    # QC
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
    DRY_RUN = params.dry_run


    # Define deck ========================================
    # Tips
    tips20 = [protocol.load_labware("opentrons_96_tiprack_20ul", s) for s in (1, 2)]

    # Pipettes
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=tips20)

    # Temperature modules
    cold_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 6))
    rxn_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 4))

    # Tube racks - on top of temperature modules
    cold = cold_mod.load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")

    # Reagent tube racks
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 8, "RT reagents")


    # Define reagent locations =================================================
    # Quality control wells
    qc_wells   = cold.wells()[16:]
    qc_cleanup = qc_wells[:n]
    qc_tn5     = qc_wells[n : 2 * n]

    # Dimerisation master mix
    dimer_mm   = rxn["A2"]

    # Samples
    sample_tubes = [w for row in rxn.rows()[1:] for w in row][:n]

    # 4°C reagents
    tn5_1    = cold["A1"]
    tn5_2    = cold["B1"]
    adapters = cold["C1"]

    # RT reagents
    annealing_buffer = reagents["A3"]
    glycerol         = reagents["A4"]
    water            = reagents["A5"]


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
    tag(sample_tubes, "Recovered sample (from Protocol 2 MWCO clean-up)", RECOVERED_SAMPLE_UL, "#3949AB")

    cold_mod.set_temperature(COLD_TEMP_C)  # Set temperature module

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
