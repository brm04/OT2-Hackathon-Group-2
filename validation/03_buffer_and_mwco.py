"""
PART 3 — Top up each sample to the MWCO load volume with storage buffer,
then move it onto its MWCO filter (slot 4, same position as the sample).

Load: storage buffer in slot 6 A1 (15 mL conical); sample tubes in slot 3 from B1;
      REAL Amicon UFC5100 filters in collection tubes in slot 4. Water for liquids.
Check: weigh 2 sample tubes after top-up; tip never touches the membrane;
       nothing left in sample tubes; spin filters to confirm membranes intact.
"""

from opentrons import protocol_api

metadata = {"protocolName": "Part 3 - Buffer top-up & MWCO load", "author": "MRes SSB Group 2"}
requirements = {"robotType": "OT-2", "apiLevel": "2.26"}


def add_parameters(parameters):
    parameters.add_int(variable_name="num_samples", display_name="Number of antibodies",
                       default=4, minimum=1, maximum=16)
    parameters.add_float(variable_name="antibody_ug", display_name="Antibody per tube",
                         default=10.0, minimum=1.0, maximum=20.0, unit="µg")
    parameters.add_float(variable_name="antibody_volume_ul", display_name="Antibody volume per tube",
                         default=10.0, minimum=1.0, maximum=200.0, unit="µL")
    parameters.add_int(variable_name="cleanup_total_ul", display_name="MWCO load volume",
                       default=500, minimum=100, maximum=500, unit="µL")


def run(protocol: protocol_api.ProtocolContext):
    p = protocol.params
    start_vol = p.antibody_volume_ul + p.antibody_ug * 1.0  # antibody + linker
    buffer_vol = p.cleanup_total_ul - start_vol
    if buffer_vol <= 0:
        raise ValueError(f"Antibody + linker ({start_vol} µL) already exceed {p.cleanup_total_ul} µL")

    p1000 = protocol.load_instrument("p1000_single_gen2", "right",
                                     tip_racks=[protocol.load_labware("opentrons_96_tiprack_1000ul", 9)])
    rxn = protocol.load_module("tempdeck", 3).load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")
    # Stand-in labware for the filters — replace with a custom UFC5100 definition once measured
    filters = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 4, "MWCO filters")
    buffer = protocol.load_labware("opentrons_15_tuberack_falcon_15ml_conical", 6)["A1"]

    samples = [w for row in rxn.rows()[1:] for w in row][: p.num_samples]
    buffer_start = buffer_vol * p.num_samples + 1000
    buffer.load_liquid(protocol.define_liquid("Storage buffer", display_color="#90CAF9"), buffer_start)
    conjugate = protocol.define_liquid("Antibody-linker", display_color="#5E35B1")
    for tube in samples:
        tube.load_liquid(conjugate, start_vol)

    # Top up: one tip, dispense high so it stays clean; follow the falling liquid level
    buffer_left = buffer_start
    p1000.pick_up_tip()
    for tube in samples:
        height = buffer_left / (3.14159 * 7.3**2)  # 15 mL Falcon ~14.6 mm inner diameter
        p1000.aspirate(buffer_vol, buffer.bottom(max(3, height - 8)))
        buffer_left -= buffer_vol
        p1000.dispense(buffer_vol, tube.top(-5))
        p1000.blow_out(tube.top(-5))
    p1000.drop_tip()

    # Load filters: fresh tip per sample
    for tube in samples:
        filt = filters[tube.well_name]
        p1000.pick_up_tip()
        p1000.mix(5, 0.6 * p.cleanup_total_ul, tube.bottom(2), rate=0.5)
        p1000.aspirate(p.cleanup_total_ul, tube.bottom(0.5), rate=0.5)
        p1000.dispense(p.cleanup_total_ul, filt.bottom(3), rate=0.5)
        p1000.blow_out(filt.top(-5))
        p1000.drop_tip()
