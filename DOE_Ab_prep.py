from opentrons import protocol_api
import csv

metadata = {
    "apiLevel": "2.26",
    "protocolName": "Preparation of up to twelve 3 ug / 7 ul antibody solutions",
    "description": """ This protocol takes solutions of different concentrations and prepares solutions containing the same mass of Ab.""",
    "author": "Defne"
}

# paste in the csv data here, using the same format as the example below. 
# ANTIBODY CONCENTRATIONS SHOULD BE < 3 and > 0.4286 MG/ML FOR ACCURATE PIPETTING
# We recommend prediluting the stocks accordingly and recording these for your records.
csv_raw = '''
source_tube,concentration_mg_per_mL
A1,1.0
A2,2.1
A3,0.6
A4,3.0
A5,0.9
A6,0.8
A7,1.2
A8,0.43
'''

# read labware
def run(protocol: protocol_api.ProtocolContext):
    # tips and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "7")
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])

    #Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap","8")

    #Cold block
    # cold_block = protocol.load_module("temperatureModuleV2", "1")
    antibody_block = protocol.load_labware("96_wellplate", "1")
    # cold_block.set_temperature(4)

    # read the csv data into a list 
    csv_data = csv_raw.splitlines()[1:] # Discard the blank first line.
    csv_reader = csv.DictReader(csv_data) 
    csv_rows = list(csv_reader)

    # create empty lists for which volumes to pipette of each stock solution and diluent
    Ab_volumes = []
    water_volumes = []

    # store stock tube coordinates 
    stock_coordinates = [row['source_tube'] for row in csv_rows]

    # set the working tube coordinates 
    working_coordinates = [
    "A2", "B2", "C2", "D2", "E2", "F2", "G2", "H2"
    ]

    # set the working concentration to 0.43286 mg/mL such that it contains 3 ug of Ab in 7 uL solutions
    working_concentration_mg_per_mL = 0.4286
    working_volume_uL = 7.0

    # associate each tube coordinate with its concentration
    for row in csv_rows:
        source_tube = row['source_tube']
        stock_concentration = float(row['concentration_mg_per_mL'])

        # calculate the volume of Ab required to achieve working mass
        Ab_vol_uL = working_concentration_mg_per_mL * working_volume_uL / stock_concentration
        water_vol = working_volume_uL - Ab_vol_uL

        # append the calculated volumes to the respective lists
        Ab_volumes.append(Ab_vol_uL)
        water_volumes.append(water_vol)

    # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=1)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=1)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=1)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=1)

        # mix the solution in the working solution tube
        p20.mix(3, 5, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

    # set the working tube coordinates 
    working_coordinates = [
    "A3", "B3", "C3", "D3", "E3", "F3", "G3", "H3"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=7)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=7)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=7)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=7)

        # mix the solution in the working solution tube
        p20.mix(10, 10, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

    # set the working tube coordinates 
    working_coordinates = [
    "A4", "B4", "C4", "D4", "E4", "F4", "G4", "H4"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=1)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=7)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=1)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=7)

        # mix the solution in the working solution tube
        p20.mix(10, 10, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

# set the working tube coordinates 
    working_coordinates = [
    "A5", "B5", "C5", "D5", "E5", "F5", "G5", "H5"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=1)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=1)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=1)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=1)

        # mix the solution in the working solution tube
        p20.mix(10, 10, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

# set the working tube coordinates 
    working_coordinates = [
    "A6", "B6", "C6", "D6", "E6", "F6", "G6", "H6"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=1)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=1)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=1)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=1)

        # mix the solution in the working solution tube
        p20.mix(3, 10, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

    # set the working tube coordinates 
    working_coordinates = [
    "A7", "B7", "C7", "D7", "E7", "F7", "G7", "H7"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=7)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=1)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=7)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=1)

        # mix the solution in the working solution tube
        p20.mix(3, 5, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

    # set the working tube coordinates 
    working_coordinates = [
    "A8", "B8", "C8", "D8", "E8", "F8", "G8", "H8"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=7)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=7)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=7)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=7)

        # mix the solution in the working solution tube
        p20.mix(3, 5, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

    # set the working tube coordinates 
    working_coordinates = [
    "A9", "B9", "C9", "D9", "E9", "F9", "G9", "H9"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=7)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=7)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=7)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=7)

        # mix the solution in the working solution tube
        p20.mix(10, 5, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

    # set the working tube coordinates 
    working_coordinates = [
    "A10", "B10", "C10", "D10", "E10", "F10", "G10", "H10"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=1)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=7)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=1)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=7)

        # mix the solution in the working solution tube
        p20.mix(3, 10, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()

    # set the working tube coordinates 
    working_coordinates = [
    "A11", "B11", "C11", "D11", "E11", "F11", "G11", "H11"
    ]

     # prepare equimolar antibody solutions
    p20.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=7)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=1)
        p20.blow_out()
        p20.touch_tip(speed=35)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], reagent_block[stock_coordinates[i]], rate=7)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=1)

        # mix the solution in the working solution tube
        p20.mix(10, 5, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=35)
        p20.drop_tip()
