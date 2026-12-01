"""
PART 2 — Add linker mix to each antibody tube (1 µL per µg) and mix gently.

Load: linker mix in slot 3 A1; antibody tubes in slot 3 from B1 (B1-B6, C1-C6, D1-D4).
      Water for both in a dry run.
Check: weigh 2 antibody tubes before/after; no droplets left on the walls.
       Try 20 µg too — that moves >20 µL, so the P20 takes two loads.
"""

from opentrons import protocol_api

metadata = {"protocolName": "Part 2 - Linker onto antibodies", "author": "MRes SSB Group 2"}
requirements = {"robotType": "OT-2", "apiLevel": "2.26"}


def add_parameters(parameters):
    parameters.add_int(variable_name="num_samples", display_name="Number of antibodies",
                       default=4, minimum=1, maximum=16)
    parameters.add_float(variable_name="antibody_ug", display_name="Antibody per tube",
                         default=10.0, minimum=1.0, maximum=20.0, unit="µg")
    parameters.add_float(variable_name="antibody_volume_ul", display_name="Antibody volume per tube",
                         default=10.0, minimum=1.0, maximum=200.0, unit="µL")


def run(protocol: protocol_api.ProtocolContext):
    p = protocol.params
    linker_vol = p.antibody_ug * 1.0  # 1 µL linker per µg antibody

    p20 = protocol.load_instrument("p20_single_gen2", "left",
                                   tip_racks=[protocol.load_labware("opentrons_96_tiprack_20ul", 7)])
    rxn_mod = protocol.load_module("tempdeck", 3)
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")

    linker_mix = rxn["A1"]
    samples = [w for row in rxn.rows()[1:] for w in row][: p.num_samples]
    linker_mix.load_liquid(protocol.define_liquid("Linker mix", display_color="#689F38"),
                           p.num_samples * linker_vol * 1.15)
    antibody = protocol.define_liquid("Antibody", display_color="#7E57C2")
    for tube in samples:
        tube.load_liquid(antibody, p.antibody_volume_ul)

    rxn_mod.set_temperature(4)
    mix_vol = min(20, 0.8 * (linker_vol + p.antibody_volume_ul))
    for tube in samples:
        p20.pick_up_tip()
        p20.transfer(linker_vol, linker_mix.bottom(1), tube.bottom(1), new_tip="never")
        p20.mix(8, mix_vol, tube.bottom(1), rate=0.5)
        p20.blow_out(tube.bottom(3))
        p20.touch_tip(tube, v_offset=-3, speed=20)
        p20.drop_tip()
