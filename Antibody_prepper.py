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
B1,8.0
B2,12.0
'''

# read labware
def run(protocol: protocol_api.ProtocolContext):
    tips = protocol.load_labware("geb_96_tiprack_1000ul", 1)
    reservoir = protocol.load_labware('nest_12_reservoir_22ml',2) # containing diluent in A1
    stock_solutions = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_screwcap", 3)
    working_solutions = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_screwcap", 6)
    left_pipette = protocol.load_instrument("p1000_single_gen2", "left", tip_racks=[tips])

    # read the csv data into a list 
    csv_data = csv_raw.splitlines()[1:] # Discard the blank first line.
    csv_reader = csv.DictReader(csv_data) 
    csv_rows = list(csv_reader)

    # create empty lists for which volumes to pipette of each stock solution and diluent
    Ab_volumes = []
    diluent_volumes = []

    # store tube coordinates 
    tube_coordinates = [row['source_tube'] for row in csv_rows]

    # set the working concentration to 3 mg/ml in 1 mL working solutions
    working_concentration = 3.0 
    working_volume_uL = 1000.0

    # associate each tube coordinate with its concentration
    for row in csv_rows:
        source_tube = row['source_tube']
        stock_concentration = float(row['concentration_mg_per_mL'])

        # calculate the volumes of antibody and diluent needed to achieve the final concentration (c1v1 = c2v2)
        Ab_vol = working_concentration * working_volume_uL / stock_concentration
        diluent_vol = working_volume_uL - Ab_vol

        # ensure that the stock solution is more concentrated than the target concentration
        if Ab_vol > working_volume_uL:
            raise ValueError(
                f"Stock {source_tube} ({stock_concentration} mg/mL) is more dilute "
                f"than the target concentration ({working_concentration} mg/mL) "
                f"Lower the target concentration."
            )
    
        # append the calculated volumes to the respective lists
        Ab_volumes.append(Ab_vol)
        diluent_volumes.append(diluent_vol)

    # prepare equimolar antibody solutions
    left_pipette.pick_up_tip()

    # dispense diluent in working test tubes
    for i, source_tube in enumerate(tube_coordinates):
   
        # transfer the calculated volumes of diluent to the working solution tubes
        left_pipette.aspirate(diluent_volumes[i], reservoir['A1'])
        left_pipette.dispense(diluent_volumes[i], working_solutions[tube_coordinates[i]])
        left_pipette.blow_out()
        left_pipette.touch_tip(speed=35)

    left_pipette.drop_tip()

    # add antibodies and mix
    for i, source_tube in enumerate(tube_coordinates):
        # transfer the calculated volumes of stock solution to the working solution tubes
        left_pipette.pick_up_tip()
        left_pipette.aspirate(Ab_volumes[i], stock_solutions[tube_coordinates[i]])
        left_pipette.dispense(Ab_volumes[i], working_solutions[tube_coordinates[i]])

        # mix the solution in the working solution tube
        left_pipette.mix(10, 100, working_solutions[tube_coordinates[i]])
        left_pipette.blow_out()
        left_pipette.touch_tip(speed=35)
<<<<<<< HEAD
        left_pipette.mix(10, 100, working_solutions[tube_coordinates[i]])
        left_pipette.drop_tip()
=======
        left_pipette.drop_tip()
>>>>>>> 1646ac4420e2adeca37c05daa4f04f0876b04637
