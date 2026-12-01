from opentrons import protocol_api
metadata = {
    "protocolName": "OT-2 Enzyme-Linker Antibodies Conjugation",
    "author": "ZihaoYang Group2",
    "description": "Minimal OT-2 API v2.26 starter protocol for enzyme-linker premix and 1:1 antibody dispensing",
}
requirements = {
    "robotType": "OT-2",
    "apiLevel": "2.26",
}

ANTIBODY_VOL_UL = 10.0 # AB of each well in the 24-well antibody rack (µL)
PREMIX_COMP_UL = 25.0 # A3 premix well total volume (µL) for enzyme-linker mixture
PREMIX_MIX_VOL_UL = 35.0 # Mix volume (µL) in A3 well
PREMIX_MIX_REPS = 3 # Mix repetitions in A3 well
DISPENSE_VOL_UL = 1.76 # Dispense volume (µL) of premix to each AB
ANTIBODY_MIX_VOL_UL = 8.0 # Mix volume (µL) in each AB well
ANTIBODY_MIX_REPS = 10 # Mix repetitions in each AB well
P20_FLOW_RATE = 3.78 # Speed of p20 aspirate/dispense/blow_out
P300_FLOW_RATE = 46.43 # Speed of p300 aspirate/dispense/blow_out

def run(protocol: protocol_api.ProtocolContext):
    temp_mod_ab = protocol.load_module("temperatureModuleV2", "1") # Temperature control module for antibody rack
    antibody_rack = temp_mod_ab.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "Normalized Antibody 1.5mL Rack") # load AB rack on temp module
    temp_mod_reagent = protocol.load_module("temperatureModuleV2", "3") # Temperature control module for enzyme-linker premix
    reagent_rack = temp_mod_reagent.load_labware("opentrons_24_aluminumblock_nest_2ml_screwcap", "Enzyme & Linker 2mL Rack") # load reagent rack on temp module
    tiprack_20 = protocol.load_labware("opentrons_96_tiprack_20ul", "4")
    tiprack_300 = protocol.load_labware("opentrons_96_tiprack_300ul", "5")
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20])
    p300 = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tiprack_300])

    p20.flow_rate.aspirate = P20_FLOW_RATE
    p20.flow_rate.dispense = P20_FLOW_RATE
    p20.flow_rate.blow_out = P20_FLOW_RATE
    p300.flow_rate.aspirate = P300_FLOW_RATE
    p300.flow_rate.dispense = P300_FLOW_RATE
    p300.flow_rate.blow_out = P300_FLOW_RATE 

    temp_mod_ab.set_temperature(4) # Set temperature of AB module to 4°C
    temp_mod_reagent.set_temperature(4) # Set temperature of reagent module to 4°C
    antibody_wells = [well for row in antibody_rack.rows() for well in row] # define the list of antibody wells in the 24-well rack

    p300.pick_up_tip()
    p300.aspirate(PREMIX_COMP_UL, reagent_rack["A2"].bottom(1.0)) # aspirate 25.0 µL Linker from A2 well
    p300.dispense(PREMIX_COMP_UL, reagent_rack["A3"].bottom(1.0)) # dispense 25.0 µL Linker into A3 well for premix
    p300.blow_out(reagent_rack["A3"].top(-2.0))
    p300.drop_tip()

    p300.pick_up_tip()
    p300.aspirate(PREMIX_COMP_UL, reagent_rack["A1"].bottom(1.0)) # aspirate 25.0 µL Enzyme from A1 well
    p300.dispense(PREMIX_COMP_UL, reagent_rack["A3"].bottom(1.0)) # dispense 25.0 µL Enzyme into A3 well for premix
    p300.mix(PREMIX_MIX_REPS, PREMIX_MIX_VOL_UL, reagent_rack["A3"].bottom(1.0)) # mix the enzyme-linker premix in A3 well with 35.0 µL for 3 times
    p300.blow_out(reagent_rack["A3"].top(-2.0))
    p300.drop_tip()

    for well in antibody_wells:
        p20.pick_up_tip()
        p20.aspirate(DISPENSE_VOL_UL, reagent_rack["A3"].bottom(1.0)) # aspirate premix from A3 well
        p20.dispense(DISPENSE_VOL_UL, well.bottom(1.0)) # dispense premix into each antibody well
        p20.mix(ANTIBODY_MIX_REPS, ANTIBODY_MIX_VOL_UL, well.bottom(1.0)) # mix the antibody and premix in each well with 8.0 µL for 10 times
        p20.blow_out(well.top(-2.0))
        p20.drop_tip()
