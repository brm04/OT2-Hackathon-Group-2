from opentrons import protocol_api

metadata = {
    "protocolName": "Standard curve by serial dilution of 3 dyes",
    "author": "Defne",
    "description": "Reagent-block parameter sweep, refined from Stage 0 volume-check results, for 100%_glycerol 252 uL prep/mix (P1000) and ~60%_glycerol mix 16 uL into 8 uL water, 2:1 (P20)",
}
requirements = {
    "robotType": "OT-2",
    "apiLevel": "2.26",
}


def run(protocol: protocol_api.ProtocolContext):
    # Tipracks and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "11")
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
    p20 = protocol.load_instrument(
        "p20_single_gen2",
        "left",
        tip_racks=[tiprack_20_1, tiprack_20_2],
    )
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", "1")
    p1000 = protocol.load_instrument(
        "p1000_single_gen2",
        "right",
        tip_racks=[tiprack_1000],
    )

    # Reagents and labware
    reservoir = protocol.load_labware("nest_12_reservoir_22ml", "2")
    well_plate = protocol.load_labware(
        "nest_96_wellplate_200ul_flat", "3"
    )

    # Explicit well lists preserve the intended A1:C12 coordinates.
    plate_wells = [
        well_plate.rows()[row][column]
        for row in range(3)
        for column in range(12)
    ]
    dilution_rows = [
        well_plate.rows()[0],  # A1:A12
        well_plate.rows()[1],  # B1:B12
        well_plate.rows()[2],  # C1:C12
    ]

    # Add 100 uL PBS to A1:C12.
    p1000.pick_up_tip()
    for well in plate_wells:
        p1000.aspirate(100, reservoir["A1"], rate=10)
        p1000.dispense(100, well, rate=10)
        p1000.touch_tip(well, speed=10)
    p1000.drop_tip()

    # Add stocks A2:A4 to the first well of rows A:C, then serially dilute.
    stock_wells = [reservoir["A2"], reservoir["A3"], reservoir["A4"]]
    final_reservoir_wells = [reservoir["A5"], reservoir["A6"], reservoir["A7"]]

    for row_wells, stock, final_reservoir_well in zip(
        dilution_rows, stock_wells, final_reservoir_wells
    ):
        p1000.pick_up_tip()

        # Stock goes into A1, B1, or C1.
        p1000.aspirate(100, stock, rate=10)
        p1000.dispense(100, row_wells[0], rate=10)
        p1000.mix(3, 100, row_wells[0])
        p1000.blow_out(row_wells[0])
        p1000.touch_tip(row_wells[0], speed=10)

        # Transfer from each well to the next well: 11 serial transfers.
        for source, destination in zip(row_wells[:-1], row_wells[1:]):
            p1000.aspirate(100, source, rate=10)
            p1000.dispense(100, destination, rate=10)
            p1000.mix(3, 100, destination)
            p1000.blow_out(destination)
            p1000.touch_tip(destination, speed=10)

        # Transfer the final dilution to A5, A6, or A7.
        p1000.aspirate(100, row_wells[-1], rate=10)
        p1000.dispense(100, final_reservoir_well, rate=10)
        p1000.drop_tip()

# blank and negative controls
p1000.pick_up_tip()
p1000.transfer(100, reservoir["A1"], well_plate["D1"])
p1000.drop_tip()
p1000.pick_up_tip()
p1000.transfer(100, reservoir["A2"], well_plate["D2"])
p1000.drop_tip()
p1000.pick_up_tip()
p1000.transfer(100, reservoir["A3"], well_plate["D3"])
p1000.drop_tip()
p1000.pick_up_tip()
p1000.transfer(100, reservoir["A4"], well_plate["D4"])
p1000.drop_tip()