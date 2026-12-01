from typing import Any, cast

from opentrons import protocol_api

metadata = {
    "protocolName": "High-throughput enzyme-antibody (Tn5) probe conjugation",
    "description": "Linker conjugation, antibody crosslinking, MWCO clean-up prep, "
    "Tn5 conjugation and dimerisation, with QC sampling.",
    "author": "MRes SSB Group 2",
}

requirements = {"robotType": "OT-2", "apiLevel": "2.26"}

# ============================================================================
# RUNTIME PARAMETERS — set in the Opentrons App when starting a run.
# No code edits are needed for a normal experiment.
# ============================================================================
def add_parameters(parameters: protocol_api.ParameterContext):
    # --- Samples ---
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
        display_name="Antibody per tube",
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

    # --- Reagent batch ---
    parameters.add_float(
        variable_name="tn5_1_volume_ul",
        display_name="Tn5 enzyme 1 per sample",
        description="Volume of Tn5 enzyme 1 added to each sample (varies by batch).",
        default=0.88,
        minimum=0.5,
        maximum=10.0,
        unit="µL",
    )

    # --- Incubations ---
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

    # --- Volumes / QC ---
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

    # --- Testing ---
    parameters.add_bool(
        variable_name="dry_run",
        display_name="Dry run",
        description="Skip incubation timers (for testing with water). Never use for real samples.",
        default=False,
    )


# ============================================================================
# FIXED CONSTANTS — from the validated method; change only with a new SOP
# ============================================================================
# Step 1 — linker ratio: 1 µL Linker 2 per 10 µL Linker 1
LINKER1_PARTS = 10
LINKER2_PARTS = 1

# Step 2
LINKER_UL_PER_UG_ANTIBODY = 1.0

# Step 5 — per-sample dimerisation recipe (enzyme complex 11.88 µL already in tube)
DIMER_RECIPE_UL = {  # order = order added to master mix (enzyme last)
    "water": 0.26,
    "annealing_buffer": 5.5,
    "glycerol": 12.6,
    "adapter_mix": 3.56,
    "tn5_2": 2.23,
}

ROOM_TEMP_C = 22
COLD_TEMP_C = 4


def run(protocol: protocol_api.ProtocolContext):
    # ------------------------------------------------------------------ parameters
    params: Any = protocol.params  # RTP attributes are added at runtime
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

    # ------------------------------------------------------------------ labware
    tips20 = [protocol.load_labware("opentrons_96_tiprack_20ul", s) for s in (7, 8)]
    tips1000 = [protocol.load_labware("opentrons_96_tiprack_1000ul", 9)]
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=tips20)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=tips1000)

    cold_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 1))
    cold = cold_mod.load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 3))
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")

    # NOTE: replace with a custom labware definition for UFC5100 filters in
    # collection tubes once measured; a 1.5 mL rack is used as a stand-in.
    filters = protocol.load_labware(
        "opentrons_24_tuberack_nest_1.5ml_snapcap", 4, "MWCO filters (UFC5100)"
    )
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "RT reagents")
    conicals = protocol.load_labware("opentrons_15_tuberack_falcon_15ml_conical", 6)

    # ------------------------------------------------------------------ positions
    tn5_1, tn5_2, adapters = cold["A1"], cold["B1"], cold["C1"]
    qc_wells = cold.wells()[16:]  # columns 3 onwards
    qc_cleanup = qc_wells[:n]
    qc_tn5 = qc_wells[n : 2 * n]

    linker_mix, dimer_mm = rxn["A1"], rxn["A2"]
    # Samples fill by row so positions are intuitive: B1-B6, C1-C6, D1-D4
    sample_tubes = [w for row in rxn.rows()[1:] for w in row][:n]
    filter_tubes = [filters.wells_by_name()[t.well_name] for t in sample_tubes]

    linker1, linker2 = reagents["A1"], reagents["A2"]
    annealing_buffer, glycerol, water = reagents["A3"], reagents["A4"], reagents["A5"]
    storage_buffer = conicals["A1"]

    # ------------------------------------------------------------------ volumes
    linker_per_sample = [s["antibody_ug"] * LINKER_UL_PER_UG_ANTIBODY for s in SAMPLES]
    linker_total = sum(linker_per_sample) * OVERAGE
    linker1_vol = round(linker_total * LINKER1_PARTS / (LINKER1_PARTS + LINKER2_PARTS), 2)
    linker2_vol = round(linker_total * LINKER2_PARTS / (LINKER1_PARTS + LINKER2_PARTS), 2)
    mm_per_sample = sum(DIMER_RECIPE_UL.values())
    mm_vols = {k: round(v * n * OVERAGE, 2) for k, v in DIMER_RECIPE_UL.items()}
    buffer_vols = []
    for s, linker_ul in zip(SAMPLES, linker_per_sample):
        buf = CLEANUP_TOTAL_UL - s["antibody_volume_ul"] - linker_ul
        if buf <= 0:
            raise ValueError(f"{s['name']}: antibody + linker already exceed {CLEANUP_TOTAL_UL} µL")
        buffer_vols.append(buf)
    storage_buffer_start = sum(buffer_vols) + 1000

    # ------------------------------------------------------------------ liquids
    def tag(wells, name, vol, color):
        liquid = protocol.define_liquid(name, display_color=color)
        for w in wells if isinstance(wells, list) else [wells]:
            if vol > w.max_volume:
                raise ValueError(
                    f"{name}: {vol:.0f} µL needed but {w.display_name} holds {w.max_volume:.0f} µL"
                )
            w.load_liquid(liquid, volume=vol)
            protocol.comment(f"Load: {name} >= {vol:.1f} µL -> {w.display_name}")

    tag(linker1, "Linker 1 (33 µM)", linker1_vol + 5, "#4CAF50")
    tag(linker2, "Linker 2 (330 µM)", linker2_vol + 5, "#8BC34A")
    tag(storage_buffer, "Storage buffer", storage_buffer_start, "#90CAF9")
    tag(tn5_1, "Tn5 enzyme 1", TN5_1_VOLUME_UL * n + 3, "#FFC107")
    tag(annealing_buffer, "Annealing buffer", mm_vols["annealing_buffer"] + 10, "#CE93D8")
    tag(glycerol, "Glycerol", mm_vols["glycerol"] + 20, "#E0E0E0")
    tag(water, "Nuclease-free water", mm_vols["water"] + 10, "#B3E5FC")
    tag(tn5_2, "Tn5 enzyme 2 (20 µM)", mm_vols["tn5_2"] + 3, "#FF9800")
    tag(adapters, "Adapter mix (50 µM)", mm_vols["adapter_mix"] + 3, "#F44336")

    # ------------------------------------------------------------------ helpers
    def gentle_mix(pip, well, vol, reps=8):
        pip.mix(reps, vol, well.bottom(1), rate=0.5)
        pip.blow_out(well.bottom(3))  # stand-in for "briefly spin down"
        pip.touch_tip(well, v_offset=-3, speed=20)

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

    def p20_chunked(vol, src, dest, viscous, blow_out_each=False):
        """Move a volume larger than 20 µL in P20 loads, avoiding a tiny last load."""
        rate = 0.3 if viscous else 1.0
        remaining = vol
        while remaining > 0:
            chunk = min(remaining, p20.max_volume)
            if 0 < remaining - chunk < p20.min_volume:
                chunk = remaining / 2
            p20.aspirate(chunk, src.bottom(1), rate=rate)
            if viscous:
                protocol.delay(seconds=3)
            p20.dispense(chunk, dest.bottom(1), rate=rate)
            if blow_out_each:
                p20.blow_out(dest.bottom(3))
            remaining = round(remaining - chunk, 3)

    # Conical liquid-height tracking for the storage buffer
    buffer_left = [storage_buffer_start]

    def buffer_aspirate_location():
        height = buffer_left[0] / (3.14159 * 7.3**2)  # 15 mL Falcon ~14.6 mm ID
        return storage_buffer.bottom(max(3, height - 8))

    # ==========================================================================
    # STEP 1 — Linker 1 + Linker 2, 2 h at 37 °C
    # ==========================================================================
    def step1():
        protocol.comment(
            f"STEP 1: Linker mix ({linker1_vol} µL Linker 1 + {linker2_vol} µL Linker 2) in slot 3 A1"
        )
        p20.transfer(linker1_vol, linker1.bottom(1), linker_mix.bottom(1), new_tip="once")
        p20.transfer(
            linker2_vol,
            linker2.bottom(1),
            linker_mix.bottom(1),
            new_tip="once",
            mix_after=(8, min(20, linker1_vol * 0.6)),
        )
        rxn_mod.set_temperature(LINKER_INCUBATION_TEMP_C)
        incubate(LINKER_INCUBATION_MIN, f"Linker conjugation at {LINKER_INCUBATION_TEMP_C} °C")

    # ==========================================================================
    # STEP 2 — Linker product onto antibodies (1 µL per µg)
    # ==========================================================================
    def step2():
        rxn_mod.set_temperature(COLD_TEMP_C)
        protocol.pause(
            "Load antibody LoBind tubes (caps open) into slot 3 block: "
            + ", ".join(f"{s['name']}->{t.well_name}" for s, t in zip(SAMPLES, sample_tubes))
            + ". Resume when ready."
        )
        protocol.comment("STEP 2: Adding linker product to antibodies")
        for s, tube, vol in zip(SAMPLES, sample_tubes, linker_per_sample):
            p20.pick_up_tip()
            p20_chunked(vol, linker_mix, tube, viscous=False)
            gentle_mix(p20, tube, min(20, 0.8 * (vol + s["antibody_volume_ul"])))
            p20.drop_tip()

    # ==========================================================================
    # STEP 3 — Top up with Storage Buffer, load MWCO filters
    # ==========================================================================
    def step3():
        rxn_mod.set_temperature(COLD_TEMP_C)
        protocol.pause(
            f"MANUAL UV CROSSLINK: cap tubes, place sideways on ice under ~365 nm UV for "
            f"{UV_MINUTES} min. Then return tubes (caps open) to the SAME positions and resume."
        )
        protocol.comment(f"STEP 3: Top up to {CLEANUP_TOTAL_UL} µL with storage buffer")
        p1000.pick_up_tip()
        for tube, vol in zip(sample_tubes, buffer_vols):
            p1000.aspirate(vol, buffer_aspirate_location())
            buffer_left[0] -= vol
            p1000.dispense(vol, tube.top(-5))  # dispense high so the tip stays clean
            p1000.blow_out(tube.top(-5))
        p1000.drop_tip()

        for tube, filt in zip(sample_tubes, filter_tubes):
            p1000.pick_up_tip()
            p1000.mix(5, min(300, 0.6 * CLEANUP_TOTAL_UL), tube.bottom(2), rate=0.5)
            p1000.aspirate(CLEANUP_TOTAL_UL, tube.bottom(0.5), rate=0.5)
            p1000.dispense(CLEANUP_TOTAL_UL, filt.bottom(3), rate=0.5)
            p1000.blow_out(filt.top(-5))
            p1000.drop_tip()

    # ==========================================================================
    # STEP 4 — Post-cleanup QC, then Tn5 enzyme 1 (1 h RT), then QC
    # ==========================================================================
    def step4():
        protocol.pause(
            "MANUAL MWCO CLEAN-UP: cap filters, balance rotor, spin 14,000 g ~18 min "
            "(10-30 min) until ~15 µL remains. Invert each filter into a NEW LoBind tube, "
            "spin 1,000 g 2 min. Place recovered-sample tubes in slot 3 at the SAME positions "
            "as the antibody tubes (caps open). Resume when ready."
        )
        take_qc(sample_tubes, qc_cleanup, "post-cleanup")
        rxn_mod.set_temperature(ROOM_TEMP_C)
        protocol.comment(f"STEP 4: Adding {TN5_1_VOLUME_UL} µL Tn5 enzyme 1 to each sample")
        for tube in sample_tubes:
            add_small(tn5_1, tube, TN5_1_VOLUME_UL, mix_vol=8, viscous=True)
        incubate(TN5_CONJ_MIN, "Tn5 conjugation at room temperature")
        take_qc(sample_tubes, qc_tn5, "post-Tn5 conjugation")

    # ==========================================================================
    # STEP 5 — Dimerisation: master mix of remaining components, 1 h RT
    # ==========================================================================
    def step5():
        rxn_mod.set_temperature(ROOM_TEMP_C)
        protocol.comment(
            f"STEP 5: Building dimerisation master mix ({mm_per_sample:.2f} µL/sample x "
            f"{n} x {OVERAGE}) in slot 3 A2"
        )
        sources = {
            "water": water,
            "annealing_buffer": annealing_buffer,
            "glycerol": glycerol,
            "adapter_mix": adapters,
            "tn5_2": tn5_2,
        }
        viscous_keys = {"annealing_buffer", "glycerol", "tn5_2"}
        for key, vol in mm_vols.items():
            p20.pick_up_tip()
            p20_chunked(vol, sources[key], dimer_mm, key in viscous_keys, blow_out_each=True)
            p20.drop_tip()

        # Mix the glycerol-heavy master mix thoroughly but gently
        mm_total = sum(mm_vols.values())
        if mm_total >= 150:
            p1000.pick_up_tip()
            p1000.mix(10, min(0.6 * mm_total, 800), dimer_mm.bottom(1), rate=0.3)
            p1000.blow_out(dimer_mm.bottom(3))
            p1000.drop_tip()
        else:
            p20.pick_up_tip()
            p20.mix(15, min(20, 0.8 * mm_total), dimer_mm.bottom(1), rate=0.3)
            p20.blow_out(dimer_mm.bottom(3))
            p20.drop_tip()

        protocol.comment(f"Distributing master mix to each enzyme complex (~11.88 µL)")
        for tube in sample_tubes:
            p20.pick_up_tip()
            p20_chunked(mm_per_sample, dimer_mm, tube, viscous=True)
            gentle_mix(p20, tube, 20, reps=10)
            p20.drop_tip()

        incubate(DIMER_MIN, "Tn5 dimerisation at room temperature")

    # ==========================================================================
    # RUN
    # ==========================================================================
    cold_mod.set_temperature(COLD_TEMP_C)
    for step in (step1, step2, step3, step4, step5):
        step()
    rxn_mod.set_temperature(COLD_TEMP_C)

    protocol.comment(
        "DONE. Final probes (~36 µL) in slot 3: "
        + ", ".join(f"{s['name']}={t.well_name}" for s, t in zip(SAMPLES, sample_tubes))
        + f". QC tubes in slot 1: post-cleanup {qc_cleanup[0].well_name}-{qc_cleanup[-1].well_name}, "
        f"post-Tn5 {qc_tn5[0].well_name}-{qc_tn5[-1].well_name}. Both blocks held at "
        f"{COLD_TEMP_C} °C — keep QC tubes protected from light; deactivate modules when collected."
    )
