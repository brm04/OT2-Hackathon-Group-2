"""
STEP 5 — Dimerisation: build a master mix of the remaining components in slot 3 A2,
add it to each enzyme complex, 1 h at room temperature, then hold at 4 °C.

Standalone part of conjugation_protocol_from-doc.py. Deck layout is identical in
every steps/ file (see README). To combine: keep one copy of the SHARED blocks,
then paste each file's STEP block in order.

Inputs:  enzyme complexes (~11.88 µL) in slot 3 from B1 (from step 4);
         slot 5 A3 annealing buffer, A4 glycerol, A5 water;
         slot 1 B1 Tn5 enzyme 2, C1 adapter mix; slot 3 A2 empty LoBind tube.
Output:  final probes (~36 µL) in slot 3, held at 4 °C.
"""

from typing import Any, cast

from opentrons import protocol_api

metadata = {
    "protocolName": "Step 5 - Dimerisation",
    "author": "MRes SSB Group 2",
}
requirements = {"robotType": "OT-2", "apiLevel": "2.26"}


def add_parameters(parameters: protocol_api.ParameterContext):
    parameters.add_int(
        variable_name="num_samples",
        display_name="Number of antibodies",
        description="Antibody tubes loaded in slot 3 from B1 onwards (B1-B6, C1-C6, D1-D4).",
        default=4,
        minimum=1,
        maximum=16,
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
    parameters.add_float(
        variable_name="overage",
        display_name="Master-mix overage",
        description="Multiplier for shared mixes to cover dead volume (1.15 = 15% extra).",
        default=1.15,
        minimum=1.0,
        maximum=1.5,
    )
    parameters.add_bool(
        variable_name="dry_run",
        display_name="Dry run",
        description="Skip incubation timers (for testing with water). Never use for real samples.",
        default=False,
    )


# FIXED CONSTANTS — from the validated method
# Per-sample dimerisation recipe (enzyme complex 11.88 µL already in tube)
DIMER_RECIPE_UL = {  # order = order added to master mix (enzyme last)
    "water": 0.26,
    "annealing_buffer": 5.5,
    "glycerol": 12.6,
    "adapter_mix": 3.56,
    "tn5_2": 2.23,
}
ENZYME_COMPLEX_UL = 11.88
ROOM_TEMP_C = 22
COLD_TEMP_C = 4


def run(protocol: protocol_api.ProtocolContext):
    params: Any = protocol.params  # RTP attributes are added at runtime
    n = params.num_samples
    OVERAGE = params.overage
    DIMER_MIN = params.dimer_min
    DRY_RUN = params.dry_run

    # ======================= SHARED: deck (identical in every step file) =======================
    tips20 = [protocol.load_labware("opentrons_96_tiprack_20ul", s) for s in (7, 8)]
    tips1000 = [protocol.load_labware("opentrons_96_tiprack_1000ul", 9)]
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=tips20)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=tips1000)

    cold_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 1))
    cold = cold_mod.load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 3))
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")
    filters = protocol.load_labware(
        "opentrons_24_tuberack_nest_1.5ml_snapcap", 4, "MWCO filters (UFC5100)"
    )
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "RT reagents")
    conicals = protocol.load_labware("opentrons_15_tuberack_falcon_15ml_conical", 6)

    tn5_1, tn5_2, adapters = cold["A1"], cold["B1"], cold["C1"]
    qc_wells = cold.wells()[16:]
    qc_cleanup = qc_wells[:n]
    qc_tn5 = qc_wells[n : 2 * n]
    linker_mix, dimer_mm = rxn["A1"], rxn["A2"]
    sample_tubes = [w for row in rxn.rows()[1:] for w in row][:n]
    filter_tubes = [filters.wells_by_name()[t.well_name] for t in sample_tubes]
    linker1, linker2 = reagents["A1"], reagents["A2"]
    annealing_buffer, glycerol, water = reagents["A3"], reagents["A4"], reagents["A5"]
    storage_buffer = conicals["A1"]

    def tag(wells, name, vol, color):
        liquid = protocol.define_liquid(name, display_color=color)
        for w in wells if isinstance(wells, list) else [wells]:
            if vol > w.max_volume:
                raise ValueError(
                    f"{name}: {vol:.0f} µL needed but {w.display_name} holds {w.max_volume:.0f} µL"
                )
            w.load_liquid(liquid, volume=vol)
            protocol.comment(f"Load: {name} >= {vol:.1f} µL -> {w.display_name}")

    def incubate(minutes, msg):
        if DRY_RUN:
            protocol.comment(f"DRY RUN — skipping {minutes} min: {msg}")
        else:
            protocol.delay(minutes=minutes, msg=msg)
    # ===================================== END SHARED =====================================
    # ---------------- STEP 5: helpers ----------------
    def gentle_mix(pip, well, vol, reps=8):
        pip.mix(reps, vol, well.bottom(1), rate=0.5)
        pip.blow_out(well.bottom(3))  # stand-in for "briefly spin down"
        pip.touch_tip(well, v_offset=-3, speed=20)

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

    # ---------------- STEP 5: volumes + liquids ----------------
    mm_per_sample = sum(DIMER_RECIPE_UL.values())
    mm_vols = {k: round(v * n * OVERAGE, 2) for k, v in DIMER_RECIPE_UL.items()}

    tag(annealing_buffer, "Annealing buffer", mm_vols["annealing_buffer"] + 10, "#CE93D8")
    tag(glycerol, "Glycerol", mm_vols["glycerol"] + 20, "#E0E0E0")
    tag(water, "Nuclease-free water", mm_vols["water"] + 10, "#B3E5FC")
    tag(tn5_2, "Tn5 enzyme 2 (20 µM)", mm_vols["tn5_2"] + 3, "#FF9800")
    tag(adapters, "Adapter mix (50 µM)", mm_vols["adapter_mix"] + 3, "#F44336")
    tag(sample_tubes, "Enzyme complex (from step 4)", ENZYME_COMPLEX_UL, "#1E88E5")

    # ---------------- STEP 5 ----------------
    cold_mod.set_temperature(COLD_TEMP_C)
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

    protocol.comment(f"Distributing master mix to each enzyme complex (~{ENZYME_COMPLEX_UL} µL)")
    for tube in sample_tubes:
        p20.pick_up_tip()
        p20_chunked(mm_per_sample, dimer_mm, tube, viscous=True)
        gentle_mix(p20, tube, 20, reps=10)
        p20.drop_tip()

    incubate(DIMER_MIN, "Tn5 dimerisation at room temperature")

    # ---------------- END OF RUN ----------------
    rxn_mod.set_temperature(COLD_TEMP_C)
    protocol.comment(
        f"DONE. Final probes (~36 µL) in slot 3: "
        + ", ".join(f"Ab{i + 1}={t.well_name}" for i, t in enumerate(sample_tubes))
        + f". QC tubes in slot 1: post-cleanup {qc_cleanup[0].well_name}-{qc_cleanup[-1].well_name}, "
        f"post-Tn5 {qc_tn5[0].well_name}-{qc_tn5[-1].well_name}. Both blocks held at "
        f"{COLD_TEMP_C} °C — keep QC tubes protected from light; deactivate modules when collected."
    )
