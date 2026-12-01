"""
STEP 2 — Add linker product to each antibody (1 µL per µg) and mix gently.

Standalone part of conjugation_protocol_from-doc.py. Deck layout is identical in
every steps/ file (see README). To combine: keep one copy of the SHARED blocks,
then paste each file's STEP block in order.

Inputs:  linker mix in slot 3 A1 (from step 1); antibody LoBind tubes in slot 3
         from B1 (B1-B6, C1-C6, D1-D4) — loaded at the pause.
Output:  antibody + linker in each sample tube, block at 4 °C, ready for manual UV.
"""

from typing import Any, cast

from opentrons import protocol_api

metadata = {
    "protocolName": "Step 2 - Linker onto antibodies",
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
    OVERAGE = params.overage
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
    # ---------------- STEP 2: helpers ----------------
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

    # ---------------- STEP 2: volumes + liquids ----------------
    linker_per_sample = [s["antibody_ug"] * LINKER_UL_PER_UG_ANTIBODY for s in SAMPLES]
    tag(linker_mix, "Linker mix (from step 1)", sum(linker_per_sample) * OVERAGE, "#689F38")
    tag(sample_tubes, "Antibody", params.antibody_volume_ul, "#7E57C2")

    # ---------------- STEP 2 ----------------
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
