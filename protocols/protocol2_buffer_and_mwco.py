from typing import Any, cast

from opentrons import protocol_api

metadata = {
    "protocolName": "Probe conjugation 2/3 - Buffer top-up + MWCO load",
    "description": "Step 3 (after manual UV crosslink): top up with storage buffer and load "
    "MWCO filters. Ends before the first centrifugation. Next: Protocol 3.",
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


# Fixed constants
# Temperature definitions
COLD_TEMP_C = 4

# Linker volume per µg of antibody
LINKER_UL_PER_UG_ANTIBODY = 1.0


def run(protocol: protocol_api.ProtocolContext):

    # Load in parameters selected in the Opentrons App
    params: Any = protocol.params  # RTP attributes are added at runtime

    n = params.num_samples


    # Define deck ========================================
    # Tips
    tips1000 = [protocol.load_labware("opentrons_96_tiprack_1000ul", 3)]

    # Pipettes
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=tips1000)

    # Temperature modules
    rxn_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 4))

    # Tube racks - on top of temperature modules
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")

    # Filter with tube
    filters = protocol.load_labware(
        "opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "MWCO filters (UFC5100)"
    )

    # Reagent tube racks
    conicals = protocol.load_labware("opentrons_15_tuberack_falcon_15ml_conical", 9)


    # Define reagent locations =================================================
    # Samples
    sample_tubes = [w for row in rxn.rows()[1:] for w in row][:n]

    # Filtered samples
    filter_tubes = [filters.wells_by_name()[t.well_name] for t in sample_tubes]

    # RT reagents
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


    # 3. Clean up with MWCO filter (remove unbound linkers) =====================
    # Load in parameters selected in the Opentrons App
    SAMPLES = [
        {
            "name": f"Ab{i + 1}",
            "antibody_ug": params.antibody_ug,
            "antibody_volume_ul": params.antibody_volume_ul,
        }
        for i in range(n)
    ]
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
        "Antibody + linker (UV crosslinked, from Protocol 1)",
        params.antibody_volume_ul + params.antibody_ug * LINKER_UL_PER_UG_ANTIBODY,
        "#5E35B1",
    )

    rxn_mod.set_temperature(COLD_TEMP_C)  # Set temperature module

    # Show current step
    protocol.comment(f"STEP 3: Top up to {CLEANUP_TOTAL_UL} µL with storage buffer")

    # Add 500 µL of Storage Buffer

    # Transfer 500 µL to a 100 kDa MWCO filter fitted with collection tube (UFC5100)


    # End of Protocol 2 ===================================================
    # MANUAL - Centrifuge down to 15 µL, separate filter from collection tube,
    # transfer filter in a new tube, centrifuge again -> sample in tube. Then run Protocol 3.
    protocol.comment(
        "PROTOCOL 2 DONE. MANUAL MWCO CLEAN-UP: cap filters, balance rotor, spin 14,000 g ~18 min "
        "(10-30 min) until ~15 µL remains. Invert each filter into a NEW LoBind tube, "
        "spin 1,000 g 2 min. Place recovered-sample tubes in slot 3 at the SAME positions "
        "as the antibody tubes (caps open), then start Protocol 3."
    )
