from opentrons import protocol_api

metadata = {
    "protocolName": "Step 3: Mixing and incubation",
    "description": """Mixes the antibody + enzyme in each conjugation tube,
    then incubates the tubes on the temperature module.""",
    "author": "MRes SSB Group 2",
}

requirements = {"robotType": "OT-2", "apiLevel": "2.26"}

# ---- Parameters (edit these to match the experiment) ----
CONJUGATION_TUBES = ["A1", "A2", "A3", "A4"]  # tubes holding antibody + enzyme
MIX_REPETITIONS = 10
MIX_VOLUME_UL = 15           # must be <= 20 µL for the P20
INCUBATION_TEMP_C = 4
INCUBATION_MINUTES = 60
REMIX_EVERY_MINUTES = 15     # gently re-mix during incubation; set to 0 to disable


def run(protocol: protocol_api.ProtocolContext):
    # Labware
    tips = protocol.load_labware("opentrons_96_tiprack_20ul", 1)
    temp_mod = protocol.load_module("temperature module", 2)
    tube_block = temp_mod.load_labware(
        "opentrons_24_aluminumblock_nest_1.5ml_snapcap"
    )

    # Single-channel P20: an 8-channel can't address a 24-tube block
    # (tube spacing doesn't match the 9 mm nozzle spacing).
    pipette = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tips])

    # Cool the block before mixing; set_temperature waits until it is reached
    temp_mod.set_temperature(celsius=INCUBATION_TEMP_C)

    tubes = [tube_block[name] for name in CONJUGATION_TUBES]

    def mix_all(label: str):
        protocol.comment(label)
        for tube in tubes:
            pipette.pick_up_tip()
            # mix near the bottom, slow-ish flow rates to avoid foaming proteins
            pipette.mix(
                repetitions=MIX_REPETITIONS,
                volume=MIX_VOLUME_UL,
                location=tube.bottom(z=1),
                rate=0.5,
            )
            pipette.blow_out(tube.top(z=-2))
            pipette.touch_tip(tube)
            pipette.drop_tip()

    # 1. Initial mix of antibody + enzyme
    mix_all("Initial mixing of antibody-enzyme conjugation reactions")

    # 2. Incubate, optionally re-mixing at intervals
    if REMIX_EVERY_MINUTES and REMIX_EVERY_MINUTES < INCUBATION_MINUTES:
        elapsed = 0
        while elapsed + REMIX_EVERY_MINUTES < INCUBATION_MINUTES:
            protocol.delay(
                minutes=REMIX_EVERY_MINUTES,
                msg=f"Incubating at {INCUBATION_TEMP_C} °C",
            )
            elapsed += REMIX_EVERY_MINUTES
            mix_all(f"Re-mixing at {elapsed} min")
        protocol.delay(
            minutes=INCUBATION_MINUTES - elapsed,
            msg=f"Incubating at {INCUBATION_TEMP_C} °C",
        )
    else:
        protocol.delay(
            minutes=INCUBATION_MINUTES,
            msg=f"Incubating at {INCUBATION_TEMP_C} °C",
        )

    # 3. Leave the module holding temperature so samples stay cold until collected
    protocol.comment(
        f"Incubation complete. Tubes held at {INCUBATION_TEMP_C} °C — "
        "remove samples, then deactivate the temperature module."
    )
