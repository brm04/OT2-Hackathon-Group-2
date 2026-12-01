"""
STEP 3 — (after manual UV crosslink) top up each sample with storage buffer to the
MWCO load volume, then move it onto its MWCO filter.

Standalone part of conjugation_protocol_from-doc.py. Deck layout is identical in
every steps/ file (see README). To combine: keep one copy of the SHARED blocks,
then paste each file's STEP block in order.

Inputs:  antibody + linker tubes in slot 3 from B1 (from step 2, after UV);
         storage buffer in slot 6 A1 (15 mL conical); MWCO filters in slot 4,
         same positions as the sample tubes.
Output:  each sample loaded on its filter, ready for manual centrifugation.
"""

from typing import Any, cast

from opentrons import protocol_api

metadata = {
    "protocolName": "Step 3 - Buffer top-up & MWCO load",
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
    parameters.add_float(
        variable_name="antibody_volume_ul",
        display_name="Antibody volume per tube",
        description="Starting liquid volume in each antibody tube.",
        default=10.0,
        minimum=1.0,
        maximum=200.0,
        unit="µL",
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
        variable_name="cleanup_total_ul",
        display_name="MWCO load volume",
        description="Step 3: each sample is topped up to this volume with storage buffer.",
        default=500,
        minimum=100,
        maximum=500,
        unit="µL",
    )
    parameters.add_bool(
        variable_name="dry_run",
        display_name="Dry run",
        description="Skip incubation timers (for testing with water). Never use for real samples.",
        default=False,
    )


# FIXED CONSTANTS — from the validated method
LINKER_UL_PER_UG_ANTIBODY = 1.0
ROOM_TEMP_C = 22
COLD_TEMP_C = 4


def run(protocol: protocol_api.ProtocolContext):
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
    UV_MINUTES = params.uv_minutes
    CLEANUP_TOTAL_UL = params.cleanup_total_ul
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
    # ---------------- STEP 3: volumes + liquids ----------------
    linker_per_sample = [s["antibody_ug"] * LINKER_UL_PER_UG_ANTIBODY for s in SAMPLES]
    buffer_vols = []
    for s, linker_ul in zip(SAMPLES, linker_per_sample):
        buf = CLEANUP_TOTAL_UL - s["antibody_volume_ul"] - linker_ul
        if buf <= 0:
            raise ValueError(f"{s['name']}: antibody + linker already exceed {CLEANUP_TOTAL_UL} µL")
        buffer_vols.append(buf)
    storage_buffer_start = sum(buffer_vols) + 1000

    tag(storage_buffer, "Storage buffer", storage_buffer_start, "#90CAF9")
    tag(
        sample_tubes,
        "Antibody + linker (from step 2)",
        params.antibody_volume_ul + params.antibody_ug * LINKER_UL_PER_UG_ANTIBODY,
        "#5E35B1",
    )

    # Conical liquid-height tracking for the storage buffer
    buffer_left = [storage_buffer_start]

    def buffer_aspirate_location():
        height = buffer_left[0] / (3.14159 * 7.3**2)  # 15 mL Falcon ~14.6 mm ID
        return storage_buffer.bottom(max(3, height - 8))

    # ---------------- STEP 3 ----------------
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
