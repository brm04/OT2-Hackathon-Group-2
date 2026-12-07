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
A2,1.1
A3,1.2
A4,1.3
A5,1.4
A6,1.5
B1,1.6
B2,1.7
B3,1.8
B4,1.9
B5,2.0
B6,2.1
'''

# read labware
def run(protocol: protocol_api.ProtocolContext):
    # tips and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "7")
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])

    #Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap","8")

    #Cold block
    cold_block = protocol.load_module("temperatureModuleV2", "1")
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", "1.5mL Block")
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
    "C1", "C2", "C3", "C4", "C5", "C6",
    "D1", "D2", "D3", "D4", "D5", "D6"
    ]

    # set the working concentration to 0.43286 mg/mL such that it contains 3 ug of Ab in 7 uL solutions
    working_concentration_mg_per_mL = 0.4286
    working_volume_uL = 14.0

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
        p20.aspirate(water_volumes[i], reagent_block['D1'], rate=7)
        p20.dispense(water_volumes[i], antibody_block[working_coordinates[i]], rate=1)
        p20.blow_out()
        p20.touch_tip(speed=20)

    p20.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20.pick_up_tip()
        p20.aspirate(Ab_volumes[i], antibody_block[stock_coordinates[i]], rate=7)
        p20.dispense(Ab_volumes[i], antibody_block[working_coordinates[i]], rate=1)

        # mix the solution in the working solution tube
        p20.mix(5, 3, antibody_block[working_coordinates[i]])
        p20.blow_out()
        p20.touch_tip(speed=20)
        p20.drop_tip()
