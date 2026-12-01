from opentrons import protocol_api
from opentrons import types

metadata = {
    "apiLevel": "2.26",
    "protocolName": "Conjugation of linker 1 and linker 2",
    "description": """ This protocol pipettes small volumes of linkers to eppendorf tubes for conjugation.""",
    "author": "Defne"
}

def run(protocol: protocol_api.ProtocolContext):
    tips = protocol.load_labware("opentrons_96_tiprack_20ul", 1)
    tubes = protocol.load_labware('1.5mlstarlabmicrocentrifugetubes_24_tuberack_1500ul',2) # containing diluent in A1
    left_pipette = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tips])

    # distributing 10 uL of linker 1
    left_pipette.configure_for_volume(10)  # configure pipette for 10 uL volume

    # configure flow rates
    # left_pipette.flow_rate.aspirate = 0.25
    # left_pipette.flow_rate.dispense = 0.5
    # left_pipette.flow_rate.blow_out = 5

    
    left_pipette.pick_up_tip()
    left_pipette.aspirate(10, tubes['A1'])  # aspirate 10 uL from linker 1
    dispense_loc = tubes['B1'].bottom(z=1.0).move(types.Point(x=1.0, y=0, z=0))
    left_pipette.dispense(10, dispense_loc)  # dispense into destination tube

    # blow out and smearing to ensure complete transfer
    left_pipette.blow_out()  
    left_pipette.move_to(tubes['B1'].bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
    left_pipette.move_to(tubes['B1'].top(z=2), speed=50)

    left_pipette.drop_tip()

    # adding 1 ul of linker 2
    left_pipette.configure_for_volume(1)  # configure pipette for 1 uL volume

    # configure flow rates?

    left_pipette.pick_up_tip()
    left_pipette.aspirate(1, tubes['A2'])  # aspirate 1 uL from linker 2
    left_pipette.dispense(1, tubes['B1'])  # dispense into destination tube

    # gently mix the solution by pipetting up and down
    left_pipette.mix(5, 5, rate=1, location=tubes['B1'])

    # blow out and smearing to ensure complete transfer
    left_pipette.blow_out()  
    left_pipette.move_to(tubes['B1'].bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
    left_pipette.move_to(tubes['B1'].top(z=2), speed=50)

    left_pipette.drop_tip()

