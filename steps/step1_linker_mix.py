"""
STEP 1 — Conjugate Linker 1 to Linker 2 (10:1), 2 h at 37 °C.

Standalone part of conjugation_protocol_from-doc.py. Deck layout is identical in
every steps/ file (see README). To combine: keep one copy of the SHARED blocks,
then paste each file's STEP block in order.

Inputs:  slot 5 A1 Linker 1, A2 Linker 2; slot 3 A1 empty LoBind tube.
Output:  linker mix in slot 3 A1, held at the incubation temperature.
"""

from typing import Any, cast

from opentrons import protocol_api

metadata = {
    "protocolName": "Step 1 - Linker 1 + Linker 2 mix",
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
    parameters.add_float(
        variable_name="antibody_ug",
        display_name="Antibody per tube",
        description="Mass of antibody in each tube. 1 µL linker product is added per µg.",
        default=10.0,
        minimum=1.0,
        maximum=20.0,
        unit="µg",
    )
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
LINKER1_PARTS = 10
LINKER2_PARTS = 1
LINKER_UL_PER_UG_ANTIBODY = 1.0
ROOM_TEMP_C = 22
COLD_TEMP_C = 4


def run(protocol: protocol_api.ProtocolContext):
    params: Any = protocol.params  # RTP attributes are added at runtime
    n = params.num_samples
    OVERAGE = params.overage
    LINKER_INCUBATION_TEMP_C = params.linker_incubation_temp_c
    LINKER_INCUBATION_MIN = params.linker_incubation_min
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

    # ---------------- STEP 1: volumes + liquids ----------------
    linker_per_sample = [params.antibody_ug * LINKER_UL_PER_UG_ANTIBODY] * n
    linker_total = sum(linker_per_sample) * OVERAGE
    linker1_vol = round(linker_total * LINKER1_PARTS / (LINKER1_PARTS + LINKER2_PARTS), 2)
    linker2_vol = round(linker_total * LINKER2_PARTS / (LINKER1_PARTS + LINKER2_PARTS), 2)

    tag(linker1, "Linker 1 (33 µM)", linker1_vol + 5, "#4CAF50")
    tag(linker2, "Linker 2 (330 µM)", linker2_vol + 5, "#8BC34A")

    # ---------------- STEP 1 ----------------
    cold_mod.set_temperature(COLD_TEMP_C)  # start of run: cold block on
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
