# High-Throughput Enzyme-Antibody Probe Conjugation Protocol

Semi-automated on Opentrons OT-2.

### Authors
Defne Karagul, Brian Matsuhashi, Yuwen Su, Zihao Yang

### Contents
- [File guide](#file-guide)
- [Introduction and overview](#introduction-and-overview)
- [Protocol set-up](#protocol-set-up)
- [Issues encountered and features added](#issues-encountered-and-features-added)
- [Further improvements](#further-improvements)


## File guide

| File | What it is |
| --- | --- |
| [ot2_protocol_base-code.py](ot2_protocol_base-code.py) | The production protocol. |
| [ot2_protocol_dye_test.py](ot2_protocol_dye_test.py) | The same liquid handling, with dyes in place of reagents, for checking accuracy on a plate reader. |
| [ot2_protocol_setup-gui.html](ot2_protocol_setup-gui.html) | The protocol setup GUI: a browser page that turns an antibody-stock CSV and optional run settings into a ready-to-run protocol `.py`, with a deck setup diagram and loading checklist. |
| [ot2_protocol_setup-gui-updater.py](ot2_protocol_setup-gui-updater.py) | Copies the current protocol into the setup GUI so it uses the latest version. |
| [antibody_stocks_example.csv](antibody_stocks_example.csv) | An example antibody-stock CSV with 12 stocks (A1–B6, 0.5–2.8 mg/mL), to upload to the setup GUI or use as a template. It matches what the setup GUI's **Download example CSV** button gives you. |

Both protocols target the OT-2 with API level 2.26.


## Introduction and overview

The protocol makes 12 enzyme–antibody probes in parallel. Each antibody is normalised to the same concentration, conjugated to a linker, cleaned up on an MWCO filter, conjugated to Tn5, and dimerised into an active enzyme complex. QC samples are taken along the way for SDS-PAGE.

The robot does the pipetting. Steps it can't do, such as incubation, UV crosslinking and centrifugation, are left to you: the protocol pauses and tells you what to do before you press **Resume**.

| Step | Robot | You |
| --- | --- | --- |
| 0. Working solutions | Dilutes each stock to 3 µg in 7 µL (C1V1 = C2V2), at 4 °C | — |
| 1. Linker mix | Mixes Linker 1 and Linker 2 at 10:1, with 10% overage, in plate A1 | Incubate 2 h at 37 °C |
| 2. Linker → antibody | Adds 1 µL linker per µg of antibody and mixes | UV crosslink at ~365 nm on ice for 120 min |
| 3. MWCO clean-up | Tops each tube up to 500 µL with storage buffer and moves it to a filter tube | Spin down to ~15 µL and recover the sample; the robot then takes QC 1 (2 µL → row G) |
| 4. Tn5-1 conjugation | Adds 0.88 µL Tn5-1 and mixes; after incubation, takes QC 2 (2 µL → row H) | Load Tn5-1, incubate 60 min at RT in the dark, then run rows G and H on SDS-PAGE |
| 5. Dimerisation | Builds 483 µL of 20× master mix (water, annealing buffer, glycerol, adapter mix, Tn5-2) and adds 24.15 µL to each tube | Load Tn5-2, incubate 1 h at RT |


## Protocol set-up

### Setting up the protocol with the setup GUI

1. Open `ot2_protocol_setup-gui.html` in a browser. It works offline and needs no server.
2. Upload a CSV of your antibody stocks. Use **Download example CSV** if you need a template.
3. Optionally, adjust the run settings: antibody amount per sample, working volume, linker overage, Tn5-1 volume, tip heights (including the slot 3 work-block offset), flow rates and mix repetitions. Each setting shows its default, and settings that would break the run are blocked. Changed settings are listed at the top of the generated file.
4. Check the review table, which lists the antibody and diluent volume for each tube, along with any errors or warnings.
5. Download the generated `.py` file. Simulate it if you want to check it first:
   ```bash
   opentrons_simulate protocol_<name>.py
   ```
   Then upload it in the Opentrons App.
6. Set up the deck using the **Deck setup** section. Its diagram and loading checklist update with your CSV and settings. Hover over a well for details.

### CSV format

```csv
source_tube,concentration_mg_per_mL
A1,1.0
A2,0.5
...
B6,2.8
```

- There must be one row per antibody, in sample order, and exactly `NUM_ANTIBODIES` rows (12).
- `source_tube` is the stock position on the slot 1 cold block, from A1 to A6 or B1 to B6, and each position can be used only once.
- Each working solution is made two rows down in the same column (A1 → C1, B6 → D6).
- Every stock must be at least as concentrated as the working concentration (3 µg in 7 µL ≈ 0.429 mg/mL). If a stock needs less than 1 µL, the protocol warns that the P20 is inaccurate at that volume.

The setup GUI runs the same checks as the protocol before it lets you download.

### Deck layout

![OT-2 deck layout: slots 1, 3, 6, 7, 9, 10 and 11 in use, with pipette mounts and a colour key for each reagent and well](ot2_deck_setup_overview.png)

| Slot | Labware | Contents |
| --- | --- | --- |
| 1 | Temperature module + 24-tube aluminium block | Antibody stocks (A1–B6) → working solutions (C1–D6) |
| 3 | 24-tube Eppendorf rack (work block) | Tn5-1 (A1), Tn5-2 (A2), adapter mix (A3), filter/recovered tubes (C1–D6) |
| 6 | 24-tube aluminium block (reagent block) | Water/diluent (A1), Linker 1 (A5), Linker 2 (A6), storage buffer (B1–B6), master mix (C1), annealing buffer (C5), glycerol (C6) |
| 7 | Temperature module + Bio-Rad 96-well plate | Linker mix (A1), QC rows G and H |
| 9 | 1000 µL tip rack | P1000 single GEN2 (right mount) |
| 10, 11 | 20 µL tip racks | P20 single GEN2 (left mount) |

Keep Tn5-1 and Tn5-2 on ice and load them into the work block only when the protocol asks for them, at steps 4 and 5.

### Running the dye test

`ot2_protocol_dye_test.py` runs the production liquid handling with fluorescent dyes in place of reagents, so you can measure how accurately each step pipettes. The settings are at the top of the file:

- **`TEST_MODE`**: when `True`, the temperature modules are not set, incubations are skipped or shortened, extra QC aliquots are taken, and the pause messages tell you what to preload. When `False`, the file behaves like the production protocol.
- **`RUN_STEPS`**: the steps to run, for example `["0"]` or `["1", "2"]`. Running one step at a time gives the cleanest numbers. If a step runs without the step before it, the robot pauses and lists what to preload by hand.
- **`TEST_INCUBATION_MIN`**: `0` skips incubations. Set it to the real incubation time to measure evaporation.
- **`DYE`**: which dye stands in for each reagent. Fluorescein (ex485/em520) is the main tracer, rhodamine B (ex550/em580) is the second channel, and coumarin 30 can optionally be added to the glycerol.

Fill every stock tube with the same fluorescein solution and leave the CSV concentrations unchanged. Each working tube should then hold `Ab_vol / 7` of the stock dye concentration.

In test mode, extra QC goes into the 96-well plate on slot 7:

| Wells | Sample |
| --- | --- |
| B1–B3 | Master mix, in triplicate (step 5) |
| C1–C12 | Tubes after step 5 |
| D1–D3 | Linker mix, in triplicate (step 1) |
| E1–E12 | Working solutions (step 0) |
| F1–F12 | Tubes after the linker is added (step 2) |
| G, H | Production QC (steps 3 and 4) |

To read the plate, add 98 µL of the buffer your fluorescein standard curve was made in to each used well (a 50× dilution), mix, and move 80 µL to a black flat-bottom plate. Keep plates covered, because fluorescein bleaches in light.

### Updating the setup GUI after editing the protocol

The setup GUI carries its own copy of the protocol, stored between `<!-- BEGIN PROTOCOL TEMPLATE -->` and `<!-- END PROTOCOL TEMPLATE -->`. After you change the protocol, run:

```bash
python ot2_protocol_setup-gui-updater.py                            # embeds ot2_protocol_base-code.py
python ot2_protocol_setup-gui-updater.py ot2_protocol_dye_test.py   # or embed another protocol
```

The protocol you embed must contain an `ANTIBODY_STOCKS_CSV = """..."""` block and must not contain `</script`.

You can also skip this step: in the setup GUI, open **Advanced: use a different protocol template** and choose a `.py` file. The setup GUI reads its run settings and their defaults (such as `ANTIBODY_WORKING_UG`, `ANTIBODY_WORKING_UL` and `WORK_BLOCK_Z_OFFSET_MM`) and `NUM_ANTIBODIES` from whichever template it uses, and shows only the settings that template contains.


## Issues encountered and features added

| Issue | What we added |
| --- | --- |
| Antibody stocks arrive at different concentrations, and editing the volumes in the code by hand is error-prone. | The protocol reads stock concentrations from a CSV block and calculates the antibody and diluent volumes itself. The setup GUI lets users supply the CSV without opening the code, and checks it first. |
| Keeping the setup GUI in step with the latest protocol by hand. | `ot2_protocol_setup-gui-updater.py` copies the protocol into the setup GUI in one command. |
| Tip heights, flow rates and sample amounts sometimes need tuning for a run, which meant editing the code. | The setup GUI exposes these settings with defaults, allowed ranges and checks, and lists any changes at the top of the generated file. |
| Loading the deck by hand is easy to get wrong when stock positions change between runs. | The setup GUI draws the deck for the uploaded CSV and gives a loading checklist with the volume each tube needs. |
| Tips hit the bottom of the tubes in the slot 3 rack, because the tubes sit higher than the labware definition says. | `WORK_BLOCK_Z_OFFSET_MM` raises every tip position on that rack by 2 mm. |
| Glycerol and the glycerol-rich master mix are too viscous for the default flow rates, which leaves liquid behind. | `GLYCEROL_SETTINGS` holds measured flow rates, delays, withdrawal speeds and blow-out rates for each pipette and glycerol %. The `glycerol_transfer` and `glycerol_mix` helpers apply them. |
| Some volumes are below the P20 minimum of 1 µL, such as 0.88 µL of Tn5-1 and very concentrated antibody stocks. | For Tn5-1, the tip stays in the liquid and mixes straight away. For small stock volumes, the protocol and setup GUI warn and suggest pre-diluting. |
| The Linker 1 volume can exceed the P20's 20 µL. | It is moved in equal chunks with a single tip. |
| The last tubes ran short of linker mix because of dead volume. | The linker mix is made with 10% overage (`LINKER_OVERAGE`). |
| The robot can't spin tubes down to collect liquid at the bottom. | After each linker addition, the tip blows out at the bottom of the tube, slowly sweeps down the wall, and leaves slowly. |
| Mixing with a volume close to the liquid volume pulled in air and caused foaming. | Mix volumes are capped at about 70% of the liquid in the tube. |
| Manual steps (incubations, UV crosslinking, centrifugation, loading enzymes) are easy to get wrong. | Each pause lists exactly what to do, and the deck map shows every liquid through `define_liquid`, including the recovered samples after the spin. |
| Testing the whole run with real reagents is expensive, and a failed run wastes antibody and enzyme. | The dye-test protocol reproduces the liquid handling with fluorescent dyes, runs one step at a time, and adds QC wells for plate-reader readout. |


## Further improvements

- **Calculate the master mix volumes.** The master mix (483 µL for 20×) and the per-tube volumes (12.08 + 12.07 µL) are fixed in the code. They could be calculated from `DIMER_RECIPE_UL` and `NUM_ANTIBODIES`, in the case that the number of antibodies used are increased.
- **Support other numbers of antibodies.** The protocol assumes exactly 12 antibodies. The CSV, tube positions and QC rows could all adapt to fewer or more samples.
- **Use a custom labware definition for the work block.** This would replace the 2 mm `WORK_BLOCK_Z_OFFSET_MM` workaround with the correct tube heights.
- **Time incubations on the robot.** Incubations are currently manual pauses where the user starts their own timer. Using `protocol.delay` with a final pause would make the timing consistent. However, this would depend on the user's ability to consistently finish mannual protocols in the fixed time.
- **Set the number of samples in the setup GUI.** The setup GUI sets the antibody amount, working volume, tip heights and flow rates, but the number of samples is fixed at 12 (see above).
