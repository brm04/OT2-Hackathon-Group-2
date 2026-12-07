from opentrons import protocol_api

metadata = {
    "protocolName": "Transfer of samples to plate for fluorescence measurements",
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
  tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", "9")
  p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])
  p1000.well_bottom_clearance.aspirate = P1000_Z
  p1000.well_bottom_clearance.dispense = P1000_Z

  # Reagent block
  reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", "8")

  # 96-well-plate
  well_plate = protocol.load_labware("nest_96_wellplate_200ul_flat", "5")

  # transfer stage 1 samples to plate
  p1000.pick_up_tip()
  p1000.aspirate(100, reagent_block["B1"], rate=10)
  p1000.dispense(100, well_plate["A1"], rate=10)
  p1000.drop_tip()

  p1000.pick_up_tip()
  p1000.aspirate(100, reagent_block["B2"], rate=10)
  p1000.dispense(100, well_plate["A2"], rate=10)
  p1000.drop_tip()

  p1000.pick_up_tip()
  p1000.aspirate(100, reagent_block["B3"], rate=10)
  p1000.dispense(100, well_plate["A3"], rate=10)
  p1000.drop_tip()

  p1000.pick_up_tip()
  p1000.aspirate(100, reagent_block["B4"], rate=10)
  p1000.dispense(100, well_plate["A4"], rate=10)
  p1000.drop_tip()

  p1000.pick_up_tip()
  p1000.aspirate(100, reagent_block["A6"], rate=10)
  p1000.dispense(100, well_plate["A5"], rate=10) # blank
  p1000.drop_tip()


  # transfer stage 2 samples to plate
  p20.transfer(10, reagent_block["C1"], well_plate["B1"], aspirate_speed=2, dispense_speed=2)

  p20.transfer(10, reagent_block["C2"], well_plate["B2"], aspirate_speed=2, dispense_speed=2))

  p20.transfer(10, reagent_block["C3"], well_plate["B3"], aspirate_speed=2, dispense_speed=2)
  
  p20.transfer(10, reagent_block["C4"], well_plate["B4"], aspirate_speed=2, dispense_speed=2)

  p20.transfer(10, reagent_block["C5"], well_plate["B5"], aspirate_speed=2, dispense_speed=2)
  p20.transfer(10, reagent_block["C6"], well_plate["B6"], aspirate_speed=2, dispense_speed=2)

  p20.transfer(10, reagent_block["D1"], well_plate["B7"], aspirate_speed=2, dispense_speed=2)

  p20.transfer(10, reagent_block["D2"], well_plate["B8"], aspirate_speed=2, dispense_speed=2)

  p20.transfer(10, reagent_block["D3"], well_plate["B9"], aspirate_speed=2, dispense_speed=2)

  p20.transfer(10, reagent_block["D4"], well_plate["B10"], aspirate_speed=2, dispense_speed=2)

  p20.transfer(10, reagent_block["D5"], well_plate["B11"], aspirate_speed=2, dispense_speed=2)
  p20.transfer(10, reagent_block["CD6"], well_plate["B12"], aspirate_speed=2, dispense_speed=2)

  
  

  
  
    
