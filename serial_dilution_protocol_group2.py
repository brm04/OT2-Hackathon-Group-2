from opentrons import protocol_api

metadata = {
    "apiLevel": "2.26",
    "protocolName": "Serial Dilution of Fluoroscein",
    "description": """ This protocol takes a fluoroscein solution and progressively dilutes it in PBS by transferring it stepwise down a plate.""",
    "author": "MRes SSB Group 2"
}


def run(protocol: protocol_api.ProtocolContext):
    tips = protocol.load_labware("opentrons_96_tiprack_300ul", 1)
    reservoir = protocol.load_labware("4ti0131_12_reservoir_21000ul", 2)
    plate = protocol.load_labware("costar3370flatbottomtransparent_96_wellplate_200ul", 3)
    left_pipette = protocol.load_instrument(
        "p300_multi_gen2", "left", tip_racks=[tips]
    )

    # distribute diluent
    left_pipette.transfer(100, reservoir["A1"], plate.columns()[1:])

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