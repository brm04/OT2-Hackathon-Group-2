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


def run(protocol: protocol_api.ProtocolContext):
    # Load labware and instruments

    # tips and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "7")
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", "11")
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    #Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap","8")

    #Heat block
    heat_block = protocol.load_module("temperatureModuleV2", "9")
    PCR_block = heat_block.load_labware("opentrons_96_well_aluminum_block", "200uL Block")
    #heat_block.set_temperature(37)

    #Cold block
    cold_block = protocol.load_module("temperatureModuleV2", "1")
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "1.5mL Block")
    cold_block.set_temperature(4)

    #Work block
    work_block = protocol.load_labware("opentrons_24_tuberack_eppendorf_1.5ml_safelock_snapcap", "3")

    
    
    
    
    