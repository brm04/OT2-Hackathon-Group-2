"""
PART 5 — Build the dimerisation master mix in slot 3 A2, mix, and add 24.15 µL
to each enzyme complex (~11.88 µL), then incubate at RT.

Load: slot 5 A3 annealing buffer, A4 glycerol, A5 water; slot 1 B1 Tn5 enzyme 2,
      C1 adapter mix; enzyme complexes in slot 3 from B1.
      Water / 50% glycerol (add a little dye to see mixing) for a dry run.
Check: master mix looks uniform; weigh 2 sample tubes (+~24 µL each).
       Try 16 samples too — that switches to P1000 mixing.
"""

from opentrons import protocol_api

metadata = {"protocolName": "Part 5 - Dimerisation", "author": "MRes SSB Group 2"}
requirements = {"robotType": "OT-2", "apiLevel": "2.26"}

# Per-sample recipe (µL), in the order added — enzyme last
RECIPE = {"water": 0.26, "annealing_buffer": 5.5, "glycerol": 12.6, "adapter_mix": 3.56, "tn5_2": 2.23}


def add_parameters(parameters):
    parameters.add_int(variable_name="num_samples", display_name="Number of antibodies",
                       default=4, minimum=1, maximum=16)
    parameters.add_float(variable_name="overage", display_name="Master-mix overage",
                         default=1.15, minimum=1.0, maximum=1.5)
    parameters.add_int(variable_name="incubation_min", display_name="Incubation time",
                       default=60, minimum=1, maximum=480, unit="min")
    parameters.add_bool(variable_name="dry_run", display_name="Dry run",
                        description="Skip the incubation timer.", default=True)


def run(protocol: protocol_api.ProtocolContext):
    p = protocol.params
    n = p.num_samples
    mm_vols = {k: round(v * n * p.overage, 2) for k, v in RECIPE.items()}
    per_sample = sum(RECIPE.values())
    mm_total = sum(mm_vols.values())

    p20 = protocol.load_instrument("p20_single_gen2", "left",
                                   tip_racks=[protocol.load_labware("opentrons_96_tiprack_20ul", 7)])
    p1000 = protocol.load_instrument("p1000_single_gen2", "right",
                                     tip_racks=[protocol.load_labware("opentrons_96_tiprack_1000ul", 9)])
    cold_mod = protocol.load_module("tempdeck", 1)
    cold = cold_mod.load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn_mod = protocol.load_module("tempdeck", 3)
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "RT reagents")

    sources = {"water": reagents["A5"], "annealing_buffer": reagents["A3"],
               "glycerol": reagents["A4"], "adapter_mix": cold["C1"], "tn5_2": cold["B1"]}
    colors = {"water": "#B3E5FC", "annealing_buffer": "#CE93D8", "glycerol": "#E0E0E0",
              "adapter_mix": "#F44336", "tn5_2": "#FF9800"}
    for key, well in sources.items():
        well.load_liquid(protocol.define_liquid(key, display_color=colors[key]), mm_vols[key] + 10)
    master_mix = rxn["A2"]
    samples = [w for row in rxn.rows()[1:] for w in row][:n]
    complex_liquid = protocol.define_liquid("Enzyme complex", display_color="#1E88E5")
    for tube in samples:
        tube.load_liquid(complex_liquid, 11.88)

    cold_mod.set_temperature(4)
    rxn_mod.set_temperature(22)

    def slow(pip, on):
        """Slow flow rates for viscous (glycerol-containing) liquids."""
        factor = 0.3 if on else 1 / 0.3
        pip.flow_rate.aspirate *= factor
        pip.flow_rate.dispense *= factor

    # Build master mix — p20.transfer splits volumes over 20 µL automatically
    protocol.comment(f"Master mix: {per_sample:.2f} µL/sample x {n} x {p.overage}")
    for key, vol in mm_vols.items():
        viscous = key in ("annealing_buffer", "glycerol", "tn5_2")
        if viscous:
            slow(p20, True)
        p20.transfer(vol, sources[key].bottom(1), master_mix.bottom(1), blow_out=True,
                     blowout_location="destination well")
        if viscous:
            slow(p20, False)

    # Mix gently: P1000 for large volumes, P20 for small
    pip = p1000 if mm_total >= 150 else p20
    pip.pick_up_tip()
    pip.mix(10, min(0.6 * mm_total, pip.max_volume), master_mix.bottom(1), rate=0.3)
    pip.blow_out(master_mix.bottom(3))
    pip.drop_tip()

    # Distribute to each enzyme complex
    slow(p20, True)
    for tube in samples:
        p20.pick_up_tip()
        p20.transfer(per_sample, master_mix.bottom(1), tube.bottom(1), new_tip="never")
        p20.mix(10, 20, tube.bottom(1))
        p20.blow_out(tube.bottom(3))
        p20.touch_tip(tube, v_offset=-3, speed=20)
        p20.drop_tip()
    slow(p20, False)

    if p.dry_run:
        protocol.comment(f"DRY RUN: skipping {p.incubation_min} min incubation")
    else:
        protocol.delay(minutes=p.incubation_min, msg="Tn5 dimerisation at room temperature")
    rxn_mod.set_temperature(4)
