"""
PART 4 — Post-cleanup QC sample, add Tn5 enzyme 1, incubate at RT, post-Tn5 QC sample.
This is the highest-risk part: Tn5 enzyme 1 (0.88 µL) is below the P20's 1 µL minimum.

Load: recovered samples (~15 µL) in slot 3 from B1; Tn5 enzyme 1 in slot 1 A1;
      empty 0.2 mL QC tubes in slot 1 from column 3. Water for samples, 50% glycerol for Tn5.
Check: weigh 4 sample tubes before/after the Tn5 addition on a 0.01 mg balance
       (target ±10%, CV <5%); weigh QC tubes (target 2 µL ±10%).
"""

from opentrons import protocol_api

metadata = {"protocolName": "Part 4 - QC + Tn5 enzyme 1", "author": "MRes SSB Group 2"}
requirements = {"robotType": "OT-2", "apiLevel": "2.26"}


def add_parameters(parameters):
    parameters.add_int(variable_name="num_samples", display_name="Number of antibodies",
                       default=4, minimum=1, maximum=16)
    parameters.add_float(variable_name="tn5_1_volume_ul", display_name="Tn5 enzyme 1 per sample",
                         default=0.88, minimum=0.5, maximum=10.0, unit="µL")
    parameters.add_float(variable_name="qc_volume_ul", display_name="QC sample volume",
                         default=2.0, minimum=1.0, maximum=5.0, unit="µL")
    parameters.add_int(variable_name="incubation_min", display_name="Incubation time",
                       default=60, minimum=1, maximum=480, unit="min")
    parameters.add_bool(variable_name="dry_run", display_name="Dry run",
                        description="Skip the incubation timer.", default=True)


def run(protocol: protocol_api.ProtocolContext):
    p = protocol.params
    n = p.num_samples

    p20 = protocol.load_instrument("p20_single_gen2", "left",
                                   tip_racks=[protocol.load_labware("opentrons_96_tiprack_20ul", 7)])
    cold_mod = protocol.load_module("tempdeck", 1)
    cold = cold_mod.load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn_mod = protocol.load_module("tempdeck", 3)
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")

    tn5_1 = cold["A1"]
    samples = [w for row in rxn.rows()[1:] for w in row][:n]
    qc_cleanup = cold.wells()[16 : 16 + n]
    qc_tn5 = cold.wells()[16 + n : 16 + 2 * n]

    tn5_1.load_liquid(protocol.define_liquid("Tn5 enzyme 1", display_color="#FFC107"),
                      p.tn5_1_volume_ul * n + 3)
    recovered = protocol.define_liquid("Recovered sample", display_color="#3949AB")
    for tube in samples:
        tube.load_liquid(recovered, 15)

    def add(src, dest, vol, mix_vol=0, viscous=False):
        rate = 0.3 if viscous else 1.0
        p20.pick_up_tip()
        p20.aspirate(vol, src.bottom(1), rate=rate)
        if viscous:
            protocol.delay(seconds=3)  # let glycerol finish entering the tip
        p20.touch_tip(src, v_offset=-2, speed=20)
        p20.dispense(vol, dest.bottom(1), rate=rate)
        if mix_vol:
            p20.mix(6, mix_vol, dest.bottom(1), rate=0.5)
        p20.blow_out(dest.bottom(3))
        p20.touch_tip(dest, v_offset=-3, speed=20)
        p20.drop_tip()

    cold_mod.set_temperature(4)

    protocol.comment("QC: post-cleanup")
    for tube, qc in zip(samples, qc_cleanup):
        add(tube, qc, p.qc_volume_ul)

    rxn_mod.set_temperature(22)
    protocol.comment(f"Adding {p.tn5_1_volume_ul} µL Tn5 enzyme 1 to each sample")
    for tube in samples:
        add(tn5_1, tube, p.tn5_1_volume_ul, mix_vol=8, viscous=True)

    if p.dry_run:
        protocol.comment(f"DRY RUN: skipping {p.incubation_min} min incubation")
    else:
        protocol.delay(minutes=p.incubation_min, msg="Tn5 conjugation at room temperature")

    protocol.comment("QC: post-Tn5 conjugation")
    for tube, qc in zip(samples, qc_tn5):
        add(tube, qc, p.qc_volume_ul)
