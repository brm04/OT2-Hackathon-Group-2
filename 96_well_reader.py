from opentrons import protocol_api

metadata = {
    "protocolName": "Transfer of samples to plate for fluorescence measurements",
    "author": "Defne",
    "description": "Mix each glycerol-containing source tube, then transfer to a 96-well plate for fluorescence reading (P1000 100 uL stage 1, P20 10 uL stage 2)",
}
requirements = {
    "robotType": "OT-2",
    "apiLevel": "2.26",
}

# Glycerol handling settings, taken from the Stage 0 winners in zihao_glycerol_test.py
# (P1000: UltraSlow_Fwd, P20: Slow_Push). Flow rates are absolute uL/s, not multipliers.

# P1000 tip height above the tube bottom (mm). Lower than this, the wide tip wedges into the
# conical bottom of the 1.5 mL tube and the vacuum from viscous glycerol lifts the tube out.
P1000_TUBE_Z = 5.0
P20_TUBE_Z = 1.0
PLATE_DISPENSE_Z = 1.0

# Lift-and-drip: rise inside the tube to this depth below the rim, hold so glycerol runs back,
# then clear the rim before any sideways move so the tip can't catch it.
DRIP_BELOW_RIM = 5.0
SAFE_ABOVE_RIM = 10.0

P1000_SETTINGS = {
    "vol": 100.0,
    "asp_rate": 15.0, "disp_rate": 15.0,
    "asp_delay": 5.0, "disp_delay": 5.0,
    "retract_speed": 10.0, "drip_delay": 5.0,
    "push_out": 20.0,
    "mix_reps": 10, "mix_vol": 250.0, "mix_rate": 30.0, "mix_delay": 1.5,
}

P20_SETTINGS = {
    "vol": 10.0,
    "asp_rate": 2.0, "disp_rate": 1.5,
    "asp_delay": 2.0, "disp_delay": 2.0,
    "retract_speed": 15.0, "drip_delay": 3.0,
    "push_out": 2.0,
    # stage 2 tubes hold only ~24 uL, so keep the mix volume well under that
    "mix_reps": 5, "mix_vol": 12.0, "mix_rate": 3.0, "mix_delay": 0.5,
}

# (source tube, plate well)
STAGE1_TRANSFERS = [
    ("B1", "A1"),
    ("B2", "A2"),
    ("B3", "A3"),
    ("B4", "A4"),
    ("A6", "A5"),  # blank
]

STAGE2_TRANSFERS = [
    ("C1", "B1"), ("C2", "B2"), ("C3", "B3"), ("C4", "B4"), ("C5", "B5"), ("C6", "B6"),
    ("D1", "B7"), ("D2", "B8"), ("D3", "B9"), ("D4", "B10"), ("D5", "B11"), ("D6", "B12"),
]


def run(protocol: protocol_api.ProtocolContext):
  # tipracks and pipettes
  tiprack_20_1 = protocol.load_labware("opentrons_96_tiprack_20ul", "11")
  tiprack_20_2 = protocol.load_labware("opentrons_96_tiprack_20ul", "10")
  p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_20_1, tiprack_20_2])
  tiprack_1000 = protocol.load_labware("opentrons_96_tiprack_1000ul", "9")
  p1000 = protocol.load_instrument("p1000_single_gen2", "right", tip_racks=[tiprack_1000])

  # Reagent block
  reagent_block = protocol.load_labware("opentrons_24_aluminumblock_nest_1.5ml_screwcap", "8")

  # 96-well-plate
  well_plate = protocol.load_labware("nest_96_wellplate_200ul_flat", "5")

  def lift_and_drip(pip, well, s):
    pip.move_to(well.top(-DRIP_BELOW_RIM), speed=s["retract_speed"])
    protocol.delay(seconds=s["drip_delay"])
    pip.move_to(well.top(SAFE_ABOVE_RIM), speed=s["retract_speed"])

  def mix_and_transfer(pip, src, dst, tube_z, s):
    pip.pick_up_tip()
    src_loc = src.bottom(tube_z)

    # mix the source tube slowly so the glycerol is homogeneous before sampling
    for _ in range(s["mix_reps"]):
      pip.aspirate(s["mix_vol"], src_loc, flow_rate=s["mix_rate"])
      protocol.delay(seconds=s["mix_delay"])
      pip.dispense(s["mix_vol"], src_loc, flow_rate=s["mix_rate"])
      protocol.delay(seconds=s["mix_delay"])
    protocol.delay(seconds=s["asp_delay"])  # let liquid settle back into the tip region

    # aspirate sample (same tip, same tube)
    pip.aspirate(s["vol"], src_loc, flow_rate=s["asp_rate"])
    protocol.delay(seconds=s["asp_delay"])
    lift_and_drip(pip, src, s)

    # dispense into plate
    pip.dispense(s["vol"], dst.bottom(PLATE_DISPENSE_Z), flow_rate=s["disp_rate"], push_out=s["push_out"])
    protocol.delay(seconds=s["disp_delay"])
    pip.move_to(dst.top(SAFE_ABOVE_RIM), speed=s["retract_speed"])
    pip.drop_tip()

  # transfer stage 1 samples to plate
  for src, dst in STAGE1_TRANSFERS:
    mix_and_transfer(p1000, reagent_block[src], well_plate[dst], P1000_TUBE_Z, P1000_SETTINGS)

  # transfer stage 2 samples to plate
  for src, dst in STAGE2_TRANSFERS:
    mix_and_transfer(p20, reagent_block[src], well_plate[dst], P20_TUBE_Z, P20_SETTINGS)
