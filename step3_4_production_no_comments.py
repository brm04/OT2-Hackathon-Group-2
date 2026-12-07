from opentrons import protocol_api

metadata = {
    "apiLevel": "2.26",
    "protocolName": "Step 3-4 production (12 tubes)",
    "description": "Top-up, two QCs, Tn5 addition.",
}

NUM_ANTIBODIES = 12
SAMPLE_VOL_UL = 10.0
TOPUP_TOTAL_UL = 500.0
TOPUP_ADD_UL = TOPUP_TOTAL_UL - SAMPLE_VOL_UL
QC_ALIQUOT_UL = 2.0
TN5_VOL_UL = 0.88
INCUBATION_MINUTES = 60

TOPUP_ASP_UL_S = 200.0
TOPUP_DISP_UL_S = 200.0
BLOWOUT_UL_S = 75.0
TOPUP_DELAY_SEC = 2.0
TOPUP_MIX_REPS = 5
TOPUP_MIX_VOL_UL = 200.0
TOPUP_MIX_RATE = 1.0

BOTTOM_MM = 2.0
BOTTOM_SMALL_MM = 0.5
P20_SLOW = 4.0
MIX_REPS = 5
MIX_VOL_UL = 8.0


def run(protocol: protocol_api.ProtocolContext):
    # Labware definitions ======================================================================
    # Tips and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", 10)
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", 11)
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", 9)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    # Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", 6)

    # Heat + cold block
    heat_plus_cold_block = protocol.load_module("temperature module", 7)
    pcr_block = heat_plus_cold_block.load_labware("opentrons_96_aluminumblock_biorad_wellplate_200ul", "linker mix + SDS-PAGE samples")

    # Cold block
    cold_block = protocol.load_module("temperature module", 1)
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "1.5mL Block")

    # Work block
    work_block = protocol.load_labware("opentrons_24_tuberack_eppendorf_1.5ml_safelock_snapcap", 3, "Filtered samples, enzymes and adapter mix (temporary)")


    # Define reagent locations =======================================================================
    # Antibody working solutions
    ab1 = antibody_block["C1"]
    ab2 = antibody_block["C2"]
    ab3 = antibody_block["C3"]
    ab4 = antibody_block["C4"]
    ab5 = antibody_block["C5"]
    ab6 = antibody_block["C6"]
    ab7 = antibody_block["D1"]
    ab8 = antibody_block["D2"]
    ab9 = antibody_block["D3"]
    ab10 = antibody_block["D4"]
    ab11 = antibody_block["D5"]
    ab12 = antibody_block["D6"]
    sample_tubes = [ab1, ab2, ab3, ab4, ab5, ab6, ab7, ab8, ab9, ab10, ab11, ab12]

    # Storage buffer
    storage_buffer = reagent_block.rows_by_name()["B"][0:6]

    # Tn5 1 enzyme
    tn5_1 = work_block["A1"]

    # Filtered sample tubes on the work block
    filtered_tubes = [
        work_block["{}{}".format(row, col + 1)]
        for row in ("C", "D") for col in range(6)
    ]

    # Quality control wells
    qc1 = pcr_block.rows_by_name()["G"][0:12]
    qc2 = pcr_block.rows_by_name()["H"][0:12]

    p1000.flow_rate.aspirate = TOPUP_ASP_UL_S
    p1000.flow_rate.dispense = TOPUP_DISP_UL_S
    p1000.flow_rate.blow_out = BLOWOUT_UL_S
    for index, tube in enumerate(sample_tubes):
        source = storage_buffer[index // 2]
        target = filtered_tubes[index]
        p1000.pick_up_tip()
        p1000.aspirate(TOPUP_ADD_UL, source.bottom(BOTTOM_MM))
        protocol.delay(seconds=TOPUP_DELAY_SEC)
        p1000.dispense(TOPUP_ADD_UL, tube.bottom(BOTTOM_MM))
        p1000.blow_out(tube.bottom(BOTTOM_MM))
        p1000.mix(
            TOPUP_MIX_REPS, TOPUP_MIX_VOL_UL, tube.bottom(BOTTOM_MM),
            rate=TOPUP_MIX_RATE,
        )
        p1000.aspirate(TOPUP_TOTAL_UL, tube.bottom(BOTTOM_SMALL_MM))
        protocol.delay(seconds=TOPUP_DELAY_SEC)
        p1000.dispense(TOPUP_TOTAL_UL, target.bottom(BOTTOM_MM))
        p1000.blow_out(target.bottom(BOTTOM_MM))
        p1000.drop_tip()

    protocol.pause(
        "SPIN. The robot has topped up the 12 antibody tubes on the cold "
        "block and transferred {} uL from each into the filter tube at the "
        "same position on the work block (C1-C6, D1-D6).\n"
        "[] Cap and balance the rotor, then spin at 14,000 g for 10-30 min "
        "until about 15 uL is left.\n"
        "[] Separate the filter, place it upside down in a new clean tube, "
        "and spin at 1,000 g for 2 min to collect the sample.\n"
        "[] Put the 12 recovered tubes back in the work block C1-C6, D1-D6 "
        "and resume; the robot will take the first QC samples.".format(
            int(TOPUP_TOTAL_UL))
    )

    p20.flow_rate.aspirate = P20_SLOW
    p20.flow_rate.dispense = P20_SLOW
    for tube, target in zip(filtered_tubes, qc1):
        p20.pick_up_tip()
        p20.mix(3, 5.0, tube.bottom(BOTTOM_SMALL_MM), rate=1.0)
        p20.aspirate(QC_ALIQUOT_UL, tube.bottom(BOTTOM_SMALL_MM))
        p20.dispense(QC_ALIQUOT_UL, target.bottom(1))
        p20.drop_tip()

    protocol.comment("first QC in row G, 13 uL left per tube")

    protocol.pause(
        "STAGE 4. Place the Tn5-1 tube in work block A1 now (keep it on ice "
        "until this point). Every tube holds 13 uL. Confirm the batch "
        "concentration: {} uL is below the P20 minimum, so the robot keeps "
        "the tip in the liquid and mixes immediately.".format(TN5_VOL_UL)
    )

    for tube in filtered_tubes:
        p20.pick_up_tip()
        p20.aspirate(TN5_VOL_UL, tn5_1.bottom(BOTTOM_SMALL_MM))
        p20.dispense(TN5_VOL_UL, tube.bottom(BOTTOM_SMALL_MM))
        p20.mix(MIX_REPS, MIX_VOL_UL, tube.bottom(BOTTOM_SMALL_MM), rate=1.0)
        p20.drop_tip()

    protocol.pause(
        "INCUBATION: {} min at room temperature, protected from light. "
        "You can now take the Tn5-1 tube out of work block A1. "
        "Press RESUME to continue.".format(INCUBATION_MINUTES)
    )

    for tube, target in zip(filtered_tubes, qc2):
        p20.pick_up_tip()
        p20.aspirate(QC_ALIQUOT_UL, tube.bottom(BOTTOM_SMALL_MM))
        p20.dispense(QC_ALIQUOT_UL, target.bottom(1))
        p20.drop_tip()

    protocol.home()
    protocol.pause(
        "DONE. First QC in row G, second QC in row H of the 96-well plate. "
        "Take the 96-well plate out of the Opentrons and run both QCs on "
        "SDS-PAGE to check the band shift. "
        "Put the Tn5-2 tube in reagent block A2 for the next stage."
    )
