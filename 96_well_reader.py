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
    # tipracks and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "11")
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", "1")
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    #reagents
    reservoir = protocol.load_labware("nest_12_reservoir_22ml", "2")

    # 96-well-plate
    well_plate = protocol.load_labware("nest_96_wellplate_200ul_flat", "3")

    # prepare dilutions (12 dilutions of each stock solution)
    p1000.pick_up_tip()
    for i in range(36):
    # transfer 100 microliters of PBS into 36 wells
        p1000.aspirate(100, reservoir.wells()['A1'], rate = 10)
        p1000.dispense(100, well_plate.wells()['A1':'C12'], rate = 10)
        p1000.touch_tip(well_plate.wells()['A1':'C12'], speed = 10)
    p1000.drop_tip()

    for i in range(3):
        # transfer 100 microliters of stock solution into first well
        p1000.pick_up_tip()
        p1000.aspirate(100, reservoir.wells()['A2':'A4'], rate = 10)
        p1000.dispense(100, well_plate.wells()['A1':'C12'], rate = 10)
        p1000.mix(3, 100, well_plate.wells()['A1':'C12'])
        p1000.blow_out(well_plate.wells()['A1':'C12'])
        p1000.touch_tip(well_plate.wells()['A1':'C12'], speed = 10)
        for j in range(12):
            # serially dilute the stock solution into the next 11 wells
            p1000.aspirate(100, well_plate.wells()[i*12+j], rate = 10)
            p1000.dispense(100, well_plate.wells()[i*12+j+1], rate = 10)
            p1000.mix(3, 100, well_plate.wells()[i*12+j+1])
            p1000.blow_out(well_plate.wells()[i*12+j+1])
            p1000.touch_tip(well_plate.wells()[i*12+j+1], speed = 10)
        p1000.aspirate(100, well_plate.wells()[i*12+12], rate = 10)
        p1000.dispense(100, reservoir.wells()[i+4])
        p1000.drop_tip() 

  
  

  
  
    
