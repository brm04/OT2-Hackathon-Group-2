"""
PART 0 — Deck & position check (no liquid).

Each pipette picks up one tip, visits every well the full protocol uses
(2 mm above the rim), then pauses at a few depth checks. Tips are returned.
Deck layout is identical to conjugation_protocol_from-doc.py.
"""

from typing import Any

from opentrons import protocol_api

metadata = {"protocolName": "Part 0 - Deck & position check", "author": "MRes SSB Group 2"}
requirements = {"robotType": "OT-2", "apiLevel": "2.26"}


def add_parameters(parameters):
    parameters.add_int(
        variable_name="num_samples", display_name="Number of antibodies",
        description="Use 16 to check every possible position.",
        default=16, minimum=1, maximum=16,
    )


def run(protocol: protocol_api.ProtocolContext):
    params: Any = protocol.params  # RTP attributes are added at runtime
    n = params.num_samples

    p20 = protocol.load_instrument("p20_single_gen2", "left",
                                   tip_racks=[protocol.load_labware("opentrons_96_tiprack_20ul", 7)])
    p1000 = protocol.load_instrument("p1000_single_gen2", "right",
                                     tip_racks=[protocol.load_labware("opentrons_96_tiprack_1000ul", 9)])
    cold = protocol.load_module("tempdeck", 1).load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn = protocol.load_module("tempdeck", 3).load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")
    filters = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 4, "MWCO filters")
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "RT reagents")
    conicals = protocol.load_labware("opentrons_15_tuberack_falcon_15ml_conical", 6)

    samples = [w for row in rxn.rows()[1:] for w in row][:n]
    filter_tubes = [filters[s.well_name] for s in samples]  # same positions as samples
    qc_tubes = cold.wells()[16 : 16 + 2 * n]

    def visit(pip, wells, depth_checks):
        pip.pick_up_tip()
        for w in wells:
            pip.move_to(w.top(2))
        for well, height, msg in depth_checks:
            pip.move_to(well.top(5))
            pip.move_to(well.bottom(height), speed=20)
            protocol.pause(f"CHECK: {msg}. Resume to continue.")
            pip.move_to(well.top(5))
        pip.return_tip()

    visit(
        p20,
        reagents.wells()[:5] + cold.wells()[:3] + rxn.wells()[:2] + samples + qc_tubes,
        [
            (cold["A1"], 1, "P20 tip ~1 mm above the bottom of the 0.2 mL tube (slot 1 A1)"),
            (samples[0], 1, "P20 tip ~1 mm above the bottom of the sample tube (slot 3)"),
            (reagents["A1"], 1, "P20 tip ~1 mm above the bottom of the reagent tube (slot 5 A1)"),
        ],
    )
    visit(
        p1000,
        [conicals["A1"], rxn["A2"]] + samples + filter_tubes,
        [
            (conicals["A1"], 3, "P1000 tip ~3 mm above the bottom of the 15 mL conical"),
            (filter_tubes[0], 3, "P1000 tip ABOVE the MWCO membrane, not touching it"),
        ],
    )
