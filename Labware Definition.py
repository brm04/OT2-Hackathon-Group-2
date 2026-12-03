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
    # Labware definitions ======================================================================
    # Tips and pipettes
    tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", 7)
    tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", 10)
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
    tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", 11)
    p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

    # Reagent block
    reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", 8)

    # Heat + cold block
    heat_plus_cold_block = protocol.load_module("temperature module", 9)
    pcr_block = heat_plus_cold_block.load_labware("biorad_96_wellplate_200ul_pcr", "linker mix + SDS-PAGE samples")    

    # Cold block
    cold_block = protocol.load_module("temperature module", 1)
    antibody_block = cold_block.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap", "1.5mL Block")

    # Work block
    work_block = protocol.load_labware("opentrons_24_tuberack_eppendorf_1.5ml_safelock_snapcap", 3, "Filtered samples, enzymes and adapter mix (temporary)")


    # Define reagent locations =======================================================================
    # Linkers
    linker1 = reagent_block["A5"]
    linker2 = reagent_block["A6"]
    linker_mix = pcr_block["A1"]

    # Antibody working solutions
    ab1 = antibody_block["C1"]
    ab2 = antibody_block["C2"]
    ab3 = antibody_block["C3"]
    ab4 = antibody_block["C4"]
    ab5 = antibody_block["C5"]
    ab6 = antibody_block["C6"]
    ab7 = antibody_block["D1"]
    ab8 = antibody_block["D2"]
    ab9 = antibody_block["D3"]
    ab10 = antibody_block["D4"]
    ab11 = antibody_block["D5"]
    ab12 = antibody_block["D6"]
    sample_tubes = [ab1, ab2, ab3, ab4, ab5, ab6, ab7, ab8, ab9, ab10, ab11, ab12]

    # Large volume reagents
    diluent = reagent_block["A1"]
    storage_buffer = reagent_block.rows_by_name()["B"][0:6]

    # Tn5 1 enzyme
    tn5_1 = work_block["A1"]

    # Dimerisation master mix reagents
    water = reagent_block["A1"]
    annealing_buffer = reagent_block["C5"]
    glycerol = reagent_block["C6"]
    adapter_mix = work_block["A3"]
    tn5_2 = reagent_block["A2"]

    # Dimerisation master mix
    mastermix = reagent_block["C1"]

    # Quality control wells
    qc1 = pcr_block.rows_by_name()["G"][0:12]
    qc2 = pcr_block.rows_by_name()["H"][0:12]
