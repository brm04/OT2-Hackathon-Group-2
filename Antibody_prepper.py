from opentrons import protocol_api
import csv

metadata = {
    "apiLevel": "2.26",
    "protocolName": "Preparation of equimolar solutions",
    "description": """ This protocol takes solutions of different concentrations and dilutes them to be equimolar.""",
    "author": "Defne"
}

# paste in the csv data here, using the same format as the example below.
csv_raw = '''
source_tube,concentration_mg_per_mL
A1,5.0
A2,10.0
A3,6.0
A4,3.5
A5,9.0
A6,8.0
B1,12.0
B2,4.0
'''

# read labware
def run(protocol: protocol_api.ProtocolContext):
    p20_tips = protocol.load_labware("geb_96_tiprack_1000ul", 10)
    Reagent_block = protocol.load_labware('nest_12_reservoir_22ml',8) # containing diluent in D1
    Cold_block = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_screwcap", 3)
    p20_pipette = protocol.load_instrument("p1000_single_gen2", "left", tip_racks=[p20_tips])

    # read the csv data into a list 
    csv_data = csv_raw.splitlines()[1:] # Discard the blank first line.
    csv_reader = csv.DictReader(csv_data) 
    csv_rows = list(csv_reader)

    # create empty lists for which volumes to pipette of each stock solution and diluent
    Ab_volumes = []
    diluent_volumes = []

    # store tube coordinates 
    tube_coordinates = [row['source_tube'] for row in csv_rows]

    # set the working tube coordinates according to stock coordinates
    working_coordinates = {
        tuple(stock_coordinates[0:6]): ['C1', 'C2', 'C3', 'C4', 'C5', 'C6'], 
        tuple(stock_coordinates[6:8]): ['D1', 'D2', 'D3', 'D4', 'D5', 'D6']
    }

    # set the working mass to 3 ug in 7 ul working solutions
    working_mass_mg = 0.003
    working_volume_uL = 7.0


    # associate each tube coordinate with its concentration
    for row in csv_rows:
        source_tube = row['source_tube']
        stock_concentration = float(row['concentration_mg_per_mL'])

        # calculate the volume of Ab required to achieve working mass
        Ab_vol_ul = working_mass_mg / stock_concentration * 1000
        water_vol = working_volume_uL - Ab_vol_ul

        # append the calcul ated volumes to the respective lists
        Ab_volumes.append(Ab_vol_ul)
        water_volumes.append(water_vol)

    # prepare equimolar antibody solutions
    p20_pipette.pick_up_tip()

    # dispense water in working test tubes
    for i, source_tube in enumerate(stock_coordinates):
   
        # transfer the calculated volumes of water to the working solution tubes
        p20_pipette.aspirate(water_volumes[i], Reagent_block['D1'])
        p20_pipette.dispense(water_volumes[i], Cold_block[working_coordinates[tuple(stock_coordinates)][i]])
        p20_pipette.blow_out()
        p20_pipette.touch_tip(speed=35)

    p20_pipette.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(stock_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        p20_pipette.pick_up_tip()
        p20_pipette.aspirate(Ab_volumes[i], stock_solutions[stock_coordinates[i]])
        p20_pipette.dispense(Ab_volumes[i], working_solutions[working_coordinates[tuple(stock_coordinates)][i]])

        # mix the solution in the working solution tube
        p20_pipette.mix(10, 100, working_solutions[working_coordinates[tuple(stock_coordinates)][i]])
        p20_pipette.blow_out()
        p20_pipette.touch_tip(speed=35)
        p20_pipette.drop_tip()
