"""
PART 1 — Linker 1 + Linker 2 (10:1) in slot 3 A1, then incubate at 37 °C.

Load: Linker 1 in slot 5 A1, Linker 2 in slot 5 A2 (water for a dry run).
Check: weigh slot 3 A1 before/after; no splashing when mixing; module reaches 37 °C.
"""

from opentrons import protocol_api

metadata = {"protocolName": "Part 1 - Linker mix", "author": "MRes SSB Group 2"}
requirements = {"robotType": "OT-2", "apiLevel": "2.26"}


def add_parameters(parameters):
    parameters.add_int(variable_name="num_samples", display_name="Number of antibodies",
                       default=4, minimum=1, maximum=16)
    parameters.add_float(variable_name="antibody_ug", display_name="Antibody per tube",
                         default=10.0, minimum=1.0, maximum=20.0, unit="µg")
    parameters.add_int(variable_name="incubation_min", display_name="Incubation time",
                       default=120, minimum=1, maximum=480, unit="min")
    parameters.add_bool(variable_name="dry_run", display_name="Dry run",
                        description="Skip the incubation timer.", default=True)


def run(protocol: protocol_api.ProtocolContext):
    p = protocol.params
    total = p.num_samples * p.antibody_ug * 1.0 * 1.15  # 1 µL per µg, 15% overage
    linker1_vol = round(total * 10 / 11, 2)
    linker2_vol = round(total * 1 / 11, 2)

    p20 = protocol.load_instrument("p20_single_gen2", "left",
                                   tip_racks=[protocol.load_labware("opentrons_96_tiprack_20ul", 7)])
    rxn_mod = protocol.load_module("tempdeck", 3)
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "RT reagents")

    linker1, linker2, linker_mix = reagents["A1"], reagents["A2"], rxn["A1"]
    linker1.load_liquid(protocol.define_liquid("Linker 1", display_color="#4CAF50"), linker1_vol + 5)
    linker2.load_liquid(protocol.define_liquid("Linker 2", display_color="#8BC34A"), linker2_vol + 5)

    protocol.comment(f"Linker mix: {linker1_vol} µL Linker 1 + {linker2_vol} µL Linker 2")
    p20.transfer(linker1_vol, linker1.bottom(1), linker_mix.bottom(1))
    p20.transfer(linker2_vol, linker2.bottom(1), linker_mix.bottom(1),
                 mix_after=(8, min(20, linker1_vol * 0.6)))

    rxn_mod.set_temperature(37)
    if p.dry_run:
        protocol.comment(f"DRY RUN: skipping {p.incubation_min} min incubation")
    else:
        protocol.delay(minutes=p.incubation_min, msg="Linker conjugation at 37 °C")
    rxn_mod.set_temperature(4)
