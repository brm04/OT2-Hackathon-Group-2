"""
STEP 4 — (after manual MWCO clean-up) post-cleanup QC sample, add Tn5 enzyme 1,
1 h at room temperature, post-Tn5 QC sample.

Standalone part of conjugation_protocol_from-doc.py. Deck layout is identical in
every steps/ file (see README). To combine: keep one copy of the SHARED blocks,
then paste each file's STEP block in order.

Inputs:  recovered samples (~15 µL) in slot 3 from B1 — placed at the pause;
         Tn5 enzyme 1 in slot 1 A1; empty 0.2 mL QC tubes in slot 1 from column 3.
Output:  enzyme complexes in slot 3; QC tubes in slot 1 (post-cleanup, then post-Tn5).
"""

from typing import Any, cast

from opentrons import protocol_api

metadata = {
    "protocolName": "Step 4 - QC + Tn5 enzyme 1",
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
        variable_name="tn5_1_volume_ul",
        display_name="Tn5 enzyme 1 per sample",
        description="Volume of Tn5 enzyme 1 added to each sample (varies by batch).",
        default=0.88,
        minimum=0.5,
        maximum=10.0,
        unit="µL",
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
    parameters.add_float(
        variable_name="qc_volume_ul",
        display_name="QC sample volume",
        description="Volume taken into cold 0.2 mL tubes at each QC point.",
        default=2.0,
        minimum=1.0,
        maximum=5.0,
        unit="µL",
    )
    parameters.add_bool(
        variable_name="dry_run",
        display_name="Dry run",
        description="Skip incubation timers (for testing with water). Never use for real samples.",
        default=False,
    )


# FIXED CONSTANTS — from the validated method
RECOVERED_SAMPLE_UL = 15  # approx. volume left after MWCO clean-up
ROOM_TEMP_C = 22
COLD_TEMP_C = 4


def run(protocol: protocol_api.ProtocolContext):
    params: Any = protocol.params  # RTP attributes are added at runtime
    n = params.num_samples
    QC_VOLUME_UL = params.qc_volume_ul
    TN5_1_VOLUME_UL = params.tn5_1_volume_ul
    TN5_CONJ_MIN = params.tn5_conj_min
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
    # ---------------- STEP 4: helpers ----------------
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

    # ---------------- STEP 4: liquids ----------------
    tag(tn5_1, "Tn5 enzyme 1", TN5_1_VOLUME_UL * n + 3, "#FFC107")
    tag(sample_tubes, "Recovered sample (from step 3)", RECOVERED_SAMPLE_UL, "#3949AB")

    # ---------------- STEP 4 ----------------
    cold_mod.set_temperature(COLD_TEMP_C)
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
