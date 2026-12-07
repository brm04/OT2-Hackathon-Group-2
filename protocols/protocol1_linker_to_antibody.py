import csv
from typing import Any, cast

from opentrons import protocol_api
from opentrons import types

metadata = {
    "protocolName": "Probe conjugation 1/3 - Linker mix + antibody",
    "description": "Steps 1-2: linker conjugation, antibody normalisation with diluent, then "
    "linker product added to antibodies. Ends before the manual UV crosslink. Next: Protocol 2.",
    "author": "Group 2",
}

# Antibody stock concentrations (from Antibody_prepper.py) ====================
# One row per antibody, in sample order (Ab1, Ab2, ...). `source_tube` is the
# stock tube position in the slot 5 stock rack. Only the first `num_samples`
# rows are used. Each stock is diluted to antibody_ug / antibody_volume_ul
# (mg/mL == µg/µL) in a final volume of antibody_volume_ul.
ANTIBODY_STOCKS_CSV = """
source_tube,concentration_mg_per_mL
A1,5.0
A2,10.0
A3,6.0
A4,3.5
B1,8.0
B2,12.0
"""

requirements = {"robotType": "OT-2", "apiLevel": "2.26"}

# Runtime parameters - client can set experiment parameters in the Opentrons App to start a run
# no code edits required.

def add_parameters(parameters: protocol_api.ParameterContext):
    # Samples = antibody
    parameters.add_int(
        variable_name="num_samples",
        display_name="Number of antibodies",
        description="Antibody tubes loaded in slot 3 from B1 onwards (B1-B6, C1-C6, D1-D4).",
        default=4,
        minimum=1,
        maximum=16,
    )
    parameters.add_float(
        variable_name="antibody_ug",
        display_name="Mass of antibody per tube",
        description="Mass of antibody in each tube. 1 µL linker product is added per µg.",
        default=10.0,
        minimum=1.0,
        maximum=20.0,
        unit="µg",
    )
    parameters.add_float(
        variable_name="antibody_volume_ul",
        display_name="Antibody volume per tube",
        description="Final volume per tube after normalising (stock + diluent). Target = mass / volume.",
        default=10.0,
        minimum=1.0,
        maximum=200.0,
        unit="µL",
    )

    # Incubations
    parameters.add_int(
        variable_name="linker_incubation_min",
        display_name="Linker incubation",
        description="Step 1: Linker 1 + Linker 2 incubation time at the temperature below.",
        default=120,
        minimum=1,
        maximum=480,
        unit="min",
    )
    parameters.add_int(
        variable_name="linker_incubation_temp_c",
        display_name="Linker incubation temp",
        description="Step 1 reaction-block temperature.",
        default=37,
        minimum=20,
        maximum=95,
        unit="°C",
    )
    parameters.add_int(
        variable_name="uv_minutes",
        display_name="UV crosslink time (manual)",
        description="Shown in the end-of-run message for the manual UV step.",
        default=120,
        minimum=1,
        maximum=480,
        unit="min",
    )
    parameters.add_float(
        variable_name="overage",
        display_name="Master-mix overage",
        description="Multiplier for shared mixes to cover dead volume (1.15 = 15% extra).",
        default=1.15,
        minimum=1.0,
        maximum=1.5,
    )

    # For dry-runs
    parameters.add_bool(
        variable_name="dry_run",
        display_name="Dry run",
        description="Skip incubation timers (for testing with water). Never use for real samples.",
        default=False,
    )


# Fixed constants
# Temperature definitions
ROOM_TEMP_C = 22
COLD_TEMP_C = 4

# Linker ratio: 1 µL Linker 2 per 10 µL Linker 1
LINKER1_RATIO = 10
LINKER2_RATIO = 1

# Linker volume per µg of antibody
LINKER_UL_PER_UG_ANTIBODY = 1.0


def run(protocol: protocol_api.ProtocolContext):

    # Load in parameters selected in the Opentrons App
    params: Any = protocol.params  # RTP attributes are added at runtime

    n = params.num_samples
    OVERAGE = params.overage
    LINKER_INCUBATION_TEMP_C = params.linker_incubation_temp_c
    LINKER_INCUBATION_MIN = params.linker_incubation_min
    DRY_RUN = params.dry_run


    # Define deck ========================================
    # Tips
    tips20 = [protocol.load_labware("opentrons_96_tiprack_20ul", s) for s in (7, 10)]

    # Pipettes
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=tips20)

    # Temperature modules
    cold_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 6))
    rxn_mod = cast(protocol_api.TemperatureModuleContext, protocol.load_module("tempdeck", 4))

    # Tube racks - on top of temperature modules
    cold = cold_mod.load_labware("opentrons_96_aluminumblock_nest_wellplate_100ul")
    rxn = rxn_mod.load_labware("opentrons_24_aluminumblock_nest_1.5ml_snapcap")

    # Reagent tube racks
    reagents = protocol.load_labware("opentrons_24_tuberack_nest_1.5ml_snapcap", 8, "RT reagents")

    # Antibody stocks (un-normalised) and diluent for normalisation
    stocks = protocol.load_labware(
        "opentrons_24_tuberack_nest_1.5ml_snapcap", 5, "Antibody stocks"
    )
    diluent_res = protocol.load_labware("nest_12_reservoir_15ml", 9, "Diluent")


    # Define reagent locations =================================================
    # Linker mix
    linker_mix = rxn["A1"]

    # Samples
    sample_tubes = [w for row in rxn.rows()[1:] for w in row][:n]

    # RT reagents
    linker1          = reagents["A1"]
    linker2          = reagents["A2"]

    # Diluent for antibody normalisation
    diluent          = diluent_res["A1"]


    # Define global helpers
    # Define liquid tags ================================================
    def tag(wells, name, vol, color):
        liquid = protocol.define_liquid(name, display_color=color)
        for w in wells if isinstance(wells, list) else [wells]:
            if vol > w.max_volume:
                raise ValueError(
                        f"{name}: {vol:.0f} µL needed but {w.display_name} holds {w.max_volume:.0f} µL"
                )
            w.load_liquid(liquid, volume=vol)
            protocol.comment(f"Load: {name} >= {vol:.1f} µL -> {w.display_name}")

    # Define incubation ================================================
    def incubate(minutes, msg):
        if DRY_RUN:
            protocol.comment(f"DRY RUN — skipping {minutes} min: {msg}")
        else:
            protocol.delay(minutes=minutes, msg=msg)


    # 1. Conjugate Linker 1 to Linker 2 =======================================

    # Calculate volumes required
    linker_per_sample = [params.antibody_ug * LINKER_UL_PER_UG_ANTIBODY] * n
    linker_total = sum(linker_per_sample) * OVERAGE
    linker1_vol = round(linker_total * LINKER1_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)
    linker2_vol = round(linker_total * LINKER2_RATIO / (LINKER1_RATIO + LINKER2_RATIO), 2)

    # Define specific helpers


    # Tag
    tag(linker1, "Linker 1 (33 µM)", linker1_vol + 5, "#4CAF50")
    tag(linker2, "Linker 2 (330 µM)", linker2_vol + 5, "#8BC34A")

    # Show current step
    cold_mod.set_temperature(COLD_TEMP_C)  # Set temperature module
    protocol.comment(
        f"STEP 1: Linker mix ({linker1_vol} µL Linker 1 + {linker2_vol} µL Linker 2) in slot 3 A1"
    )

    # Add Linker 2 (330 µM) and Linker 1 (33 µM) at 1:10 ratio
    # distributing 10 uL of linker 1
    p20.configure_for_volume(linker1_vol)  # configure pipette for calculated linker 1 volume

    # configure flow rates
    # p20.flow_rate.aspirate = 0.25
    # p20.flow_rate.dispense = 0.5
    # p20.flow_rate.blow_out = 5

    p20.pick_up_tip()
    p20.aspirate(linker1_vol, linker1)  # aspirate from linker 1 tube
    dispense_loc = linker_mix.bottom(z=1.0).move(types.Point(x=1.0, y=0, z=0))
    p20.dispense(linker1_vol, dispense_loc)  # dispense into linker mix tube

    # blow out and smearing to ensure complete transfer
    p20.blow_out()
    p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
    p20.move_to(linker_mix.top(z=2), speed=50)

    p20.drop_tip()

    # adding linker 2
    p20.configure_for_volume(linker2_vol)  # configure pipette for calculated linker 2 volume

    # configure flow rates?

    p20.pick_up_tip()
    p20.aspirate(linker2_vol, linker2)  # aspirate from linker 2 tube
    p20.dispense(linker2_vol, linker_mix)  # dispense into linker mix tube

    # gently mix the solution by pipetting up and down
    p20.mix(5, 5, rate=1, location=linker_mix)

    # blow out and smearing to ensure complete transfer
    p20.blow_out()
    p20.move_to(linker_mix.bottom(z=2.5).move(types.Point(x=1.3, y=0, z=0)), speed=10)
    p20.move_to(linker_mix.top(z=2), speed=50)

    p20.drop_tip()

    # Incubate for 2 hours at 37°C
    rxn_mod.set_temperature(LINKER_INCUBATION_TEMP_C)  # Turn on temperature module
    incubate(LINKER_INCUBATION_MIN, f"Linker conjugation at {LINKER_INCUBATION_TEMP_C} °C")


    # 2. Crosslink Linker 1 to antibody ========================================
    # Load in parameters selected in the Opentrons App
    SAMPLES = [
        {
            "name": f"Ab{i + 1}",
            "antibody_ug": params.antibody_ug,
            "antibody_volume_ul": params.antibody_volume_ul,
        }
        for i in range(n)
    ]

    # Define specific helpers
    P20_MIN_UL = 1.0  # smallest volume the p20 can reliably move
    STOCK_DEAD_UL = 5  # extra stock/diluent to load to cover dead volume

    # Read antibody stock concentrations (first n rows, in sample order)
    stock_rows = list(csv.DictReader(ANTIBODY_STOCKS_CSV.strip().splitlines()))
    if len(stock_rows) < n:
        raise ValueError(
            f"num_samples = {n} but ANTIBODY_STOCKS_CSV only lists {len(stock_rows)} stocks."
        )
    stock_rows = stock_rows[:n]

    # Calculate volumes required
    linker_per_sample = [s["antibody_ug"] * LINKER_UL_PER_UG_ANTIBODY for s in SAMPLES]

    # Normalisation (C1V1 = C2V2): target mg/mL == µg/µL
    target_conc = params.antibody_ug / params.antibody_volume_ul
    final_vol = params.antibody_volume_ul
    for s, row in zip(SAMPLES, stock_rows):
        stock_conc = float(row["concentration_mg_per_mL"])
        ab_vol = round(target_conc * final_vol / stock_conc, 2)
        if ab_vol > final_vol:
            raise ValueError(
                f"{s['name']} stock {row['source_tube']} ({stock_conc} mg/mL) is more dilute "
                f"than the target ({target_conc:.2f} mg/mL). Lower antibody_ug or raise "
                "antibody_volume_ul."
            )
        if ab_vol < P20_MIN_UL:
            raise ValueError(
                f"{s['name']} needs {ab_vol} µL of stock {row['source_tube']} "
                f"({stock_conc} mg/mL), below the p20 minimum of {P20_MIN_UL} µL. "
                "Raise antibody_volume_ul or pre-dilute the stock."
            )
        s["stock_tube"] = stocks[row["source_tube"]]
        s["stock_conc"] = stock_conc
        s["stock_ul"] = ab_vol
        s["diluent_ul"] = round(final_vol - ab_vol, 2)

    # Tag
    for s in SAMPLES:
        tag(s["stock_tube"], f"{s['name']} stock ({s['stock_conc']} mg/mL)",
            s["stock_ul"] + STOCK_DEAD_UL, "#7E57C2")
    tag(diluent, "Antibody diluent",
        sum(s["diluent_ul"] for s in SAMPLES) * OVERAGE + STOCK_DEAD_UL, "#90CAF9")

    rxn_mod.set_temperature(COLD_TEMP_C)  # Set temperature module

    # Pause robot while client loads antibody stocks + empty normalisation tubes
    protocol.pause(
        f"Load antibody stocks in slot 5 and diluent in slot 9 A1. Place EMPTY LoBind tubes "
        "(caps open) in the reaction block: "
        + ", ".join(
            f"{s['name']} {s['stock_tube'].well_name}->{t.well_name}"
            for s, t in zip(SAMPLES, sample_tubes)
        )
        + ". Resume when ready."
    )

    # Normalise antibodies with diluent ========================================
    protocol.comment(
        f"STEP 2a: Normalising antibodies to {target_conc:.2f} mg/mL in {final_vol} µL"
    )

    # Diluent first - one tip, dispense at the top of the empty tubes
    p20.pick_up_tip()
    for s, tube in zip(SAMPLES, sample_tubes):
        if s["diluent_ul"] <= 0:
            continue
        p20.transfer(
            s["diluent_ul"], diluent, tube.top(z=-2), new_tip="never", blow_out=True,
            blowout_location="destination well",
        )
    p20.drop_tip()

    # Then antibody stock - fresh tip per antibody, mix into the diluent
    for s, tube in zip(SAMPLES, sample_tubes):
        p20.pick_up_tip()
        p20.transfer(s["stock_ul"], s["stock_tube"], tube, new_tip="never")
        p20.mix(5, min(15.0, final_vol * 0.5), tube)
        p20.blow_out(tube.top(z=-2))
        p20.touch_tip(tube, speed=35)
        p20.drop_tip()
        protocol.comment(
            f"{s['name']}: {s['stock_ul']} µL stock + {s['diluent_ul']} µL diluent -> "
            f"{tube.well_name}"
        )

    # Show current step
    protocol.comment("STEP 2b: Adding linker product to antibodies")

    # Mix 1 µL of Linker 1/2 per 1 µg of antibody in a LoBind 1.5 mL Eppendorf tube
    # Mix
    # Briefly spin down - in the robot's case, we just need to make it accurately at the bottom of tube.


    # End of Protocol 1 ===================================================
    # MANUAL - Close cap + place sideways on ice under UV for 2 hours, then run Protocol 2
    protocol.comment(
        f"PROTOCOL 1 DONE. MANUAL UV CROSSLINK: cap tubes, place sideways on ice under ~365 nm UV "
        f"for {params.uv_minutes} min. Then return tubes (caps open) to the SAME positions "
        "and start Protocol 2."
    )
