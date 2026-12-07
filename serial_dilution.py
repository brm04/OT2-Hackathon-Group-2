from opentrons import protocol_api

metadata = {
    "apiLevel": "2.26",
    "protocolName": "Serial Dilution of Fluoroscein",
    "description": """ This protocol takes a fluoroscein solution and progressively dilutes it in PBS by transferring it stepwise down a plate.""",
    "author": "MRes SSB Group 2"
}


def run(protocol: protocol_api.ProtocolContext):
    tips = protocol.load_labware("opentrons_96_tiprack_1000ul", 1)
    reservoir = protocol.load_labware("4ti0131_12_reservoir_21000ul", 2)
    plate = protocol.load_labware("costar3370flatbottomtransparent_96_wellplate_200ul", 3)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tips])

    # distribute diluent
    p1000.pick_up_tip()
    for i in range(36):
        p1000.aspirate(100, reservoir["A1"])
        p1000.dispense(100, plate.wells()['A1':'C12]'])
        p1000.blow_out
        p1000.touch_tip(plate.wells()['A1':'C12]'], speed=35)
    p1000.drop_tip()

    # no loop, 8-channel pipette

    # save the destination row to a variable
    row = plate.rows()[0]

    # transfer stock solution to first well in column
    left_pipette.pick_up_tip()
    left_pipette.transfer(200, reservoir["A4"], row[0], new_tip='never', blow_out=True, blowout_location= 'destination well')
    left_pipette.touch_tip(speed=35)

    # dilute the sample down the row
    left_pipette.transfer(100, row[:10], row[1:11], mix_after=(3, 50), new_tip='never', blow_out=True, blowout_location= 'destination well')
    left_pipette.transfer(100, row[10], reservoir["A3"], new_tip='never')
    left_pipette.drop_tip()