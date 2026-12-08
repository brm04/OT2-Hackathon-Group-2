# Opentrons OT-2 Protocol -- Enzyme-Antibody Probe Conjugation

## 1. What this protocol does

The protocol builds twelve enzyme-antibody probes. Each probe is one antibody carrying a Tn5 transposase dimer, assembled in five stages. The antibody is first normalised to a common concentration, a bifunctional linker is attached and covalently crosslinked to it by UV, unreacted linker is removed on a molecular-weight cut-off filter, a first Tn5 monomer is coupled to the antibody, and a second monomer is added to close the active dimer.

The robot performs every liquid-handling step. Four operations happen off the deck and are carried out by the operator at pause points: UV crosslinking, centrifugation, incubation in the dark, and SDS-PAGE sampling. Two further pauses are timed incubations: the 2 h linker conjugation at 37°C and the final 1 h dimerisation. The robot holds position and the operator runs the clock.

*Table 1. Division of work between robot and operator*

| Stage | What the robot does | What the operator does |
| --- | --- | --- |
| Set-up | - | Enters the stock concentrations in a CSV, uploads it to the setup GUI, downloads the generated protocol and loads the deck using the GUI's deck diagram and checklist |
| 0 | Prepares 12 equimolar antibody working solutions (3 µg in 7 µL) from stocks of different concentration, at 4°C | Loads the 12 stocks on the cold block |
| 1 | Mixes Linker 1 and Linker 2 at 10:1 with 10% overage, sets 37°C and pauses | Starts a 2 h timer, presses Resume when it is up |
| 2 | Adds 3.0 µL of linker mix (1 µL per µg antibody) to each antibody and mixes | Caps the tubes and crosslinks them under UV for 2 h on ice |
| 3 | Tops each tube up to 500 µL, moves it into a cut-off filter; after the spin, takes QC sample 1 | Centrifuges and recovers the retentate |
| 4 | Adds 0.88 µL Tn5-1 to each tube and mixes; after the incubation, takes QC sample 2 | Loads Tn5-1, incubates for 60 min in the dark, then runs SDS-PAGE and loads Tn5-2 |
| 5 | Builds a 483 µL dimerisation master mix and adds 24.15 µL to each tube, then pauses | Starts a 1 h timer, presses Resume when it is up |

All volumes, tip heights and flow rates in this document are the protocol defaults. Several of them can be changed per run in the setup GUI (Section 4); the GUI recalculates the dependent volumes and lists every changed setting at the top of the generated file.

## 2. Deck set-up

*Table 2. Hardware setting*

| Item | Setting |
| --- | --- |
| Robot / API level | OT-2, Opentrons API 2.26 |
| Pipettes | p20 single-channel GEN2 (left mount); p1000 single-channel GEN2 (right mount) |
| Samples per run | 12 antibodies in 1.5 mL tubes |
| Tube format | 1.5 mL screw-cap tubes in the slot 1 and slot 6 aluminium blocks; 1.5 mL snap-cap Eppendorf tubes in the slot 3 rack |
| Deck slots used | 1, 3, 6, 7, 9, 10, 11 |
| Final product | 12 tubes of Tn5-antibody probe, approximately 36 µL each |

*Table 3. Labware per slot*

| Slot | Labware | Purpose |
| --- | --- | --- |
| 1 | Temperature Module + 24-position 1.5 mL screw-cap aluminium block | Antibody block, held at 4°C: stocks in A1-A6 and B1-B6, working solutions in C1-C6 and D1-D6 |
| 3 | 24-position 1.5 mL Eppendorf snap-cap tube rack | Work block: A1 Tn5-1, A2 Tn5-2, A3 adapter mix, C1-C6 and D1-D6 filter / recovered tubes |
| 6 | 24-position 1.5 mL screw-cap aluminium block | Reagent block: A1 water/diluent, A5 Linker 1, A6 Linker 2, B1-B6 storage buffer, C1 master mix, C5 annealing buffer, C6 glycerol |
| 7 | Temperature Module + Bio-Rad 96-well PCR aluminium block | A1 linker mix, G1-G12 QC sample 1, H1-H12 QC sample 2 |
| 9 | 1000 µL tip rack | p1000, right mount |
| 10 | 20 µL tip rack | p20, left mount |
| 11 | 20 µL tip rack | p20, second rack |

The tubes in the slot 3 rack sit higher than its labware definition says, so every tip position on the work block is raised by 2 mm (`WORK_BLOCK_Z_OFFSET_MM`). The heights given below for slot 3 already include this offset.

![OT-2 deck setup overview](../ot2_deck_setup_overview.png)

*Figure 1. Labware setting*

## 3. Reagents

*Table 4. Reagent map for the run (for 12 samples)*

| Reagent | Position | Loaded volume | Note |
| --- | --- | --- | --- |
| Water / diluent | Reagent block A1 | 100 µL | One tube: dilutes the antibody stocks and is also the water of the master mix |
| Linker 1 | Reagent block A5 | 50 µL | - |
| Linker 2 | Reagent block A6 | 10 µL | - |
| Storage buffer | Reagent block B1-B6 | 1.5 mL each | Each tube serves two samples (B1 for samples 1-2, B2 for 3-4, ...) |
| Annealing buffer | Reagent block C5 | 120 µL | - |
| Glycerol, 100% | Reagent block C6 | 260 µL | - |
| Adapter mix | Work block A3 | 80 µL | - |
| Tn5-1 | Work block A1 | 20 µL | Placed at Step 4 only; keep on ice until then |
| Tn5-2 | Work block A2 | 50 µL | Placed at Step 5 only; keep on ice until then |
| Antibody stocks | Antibody block A1-A6, B1-B6 | 50 µL each | 0.5-2.8 mg/mL in the example CSV |
| Dimerisation master mix | Reagent block C1 | built in Step 5 | Starts empty |

## 4. Steps

### Set-up - Protocol setup GUI

The stock concentrations change from run to run, so they are not typed into the robot script. They travel in a CSV file with one row per antibody, in sample order:

- `source_tube`: the stock position on the slot 1 block, A1-A6 or B1-B6, each used once.
- `concentration_mg_per_mL`: the stock concentration.

There must be exactly 12 rows. Each working solution is made two rows below its stock in the same column (A1 → C1, B6 → D6).

*Table 5. Example CSV (antibody_stocks_example.csv)*

| source_tube | concentration_mg_per_mL |
| --- | --- |
| A1 | 1.0 |
| A2 | 0.5 |
| A3 | 2.0 |
| A4 | 1.0 |
| A5 | 0.75 |
| A6 | 1.25 |
| B1 | 0.5 |
| B2 | 1.5 |
| B3 | 2.5 |
| B4 | 1.0 |
| B5 | 0.6 |
| B6 | 2.8 |

The operator then uses the protocol setup GUI, *ot2_protocol_setup-gui.html*, which opens in any browser and works offline:

1)  Upload the CSV (or use **Download example CSV** as a template).

2)  Optionally adjust the run settings. Each shows its default and allowed range, and values that would break the run are blocked:

- Sample amounts: antibody per sample (3 µg), working solution volume (7 µL), linker mix overage (1.1×), Tn5-1 per sample (0.88 µL).

- Tip heights: work block extra height (2.0 mm), standard tip height (2.0 mm), low-volume tip height (0.5 mm).

- Liquid handling: P20 slow flow rate (4 µL/s), Tn5-1 mix repetitions and volume (5 × 8 µL), P1000 top-up aspirate, dispense and blow-out rates (200, 200 and 75 µL/s), pause after each top-up aspirate (2 s), top-up mix repetitions (5).

3)  Review the table of antibody and diluent volumes per tube, with any errors and warnings. The GUI runs the same checks as the protocol.

4)  Download the generated `.py` file, which has the CSV and any changed settings written in. Optionally check it with `opentrons_simulate`, then upload it to the Opentrons App and start the run.

5)  Load the deck using the GUI's **Deck setup** section: a deck diagram and a loading checklist that update with the CSV and settings, and give the volume the run draws from each tube.

![Protocol setup GUI](media/setup_gui.png)

*Figure 2. Protocol setup GUI*

### Step 0 - Antibody working solutions

Every downstream step needs to handle the same mass of antibody in the same volume, so each stock is normalised first. Each working solution contains 3 µg of antibody in 7 µL, that is 0.429 mg/mL. The stock volume follows from V<sub>stock</sub> = 3 / C<sub>stock</sub> (C1V1 = C2V2) and the diluent volume from V<sub>diluent</sub> = 7 - V<sub>stock</sub>.

Reagents: antibody stocks, antibody block A1-A6 and B1-B6; water/diluent, reagent block A1.

Steps:

1)  Check the CSV. If it does not have 12 rows, the run stops. If a stock is more dilute than 0.429 mg/mL, the run stops, because the target concentration cannot be reached. If a stock needs less than 1 µL (the p20 minimum), the run continues but logs a warning that accuracy is reduced and suggests pre-diluting that stock.

2)  Set the slot 1 temperature module to 4°C.

3)  Pick up one 20 µL tip and keep it for the whole diluent loop (it never touches antibody).

4)  For each of the twelve working tubes C1-C6 and D1-D6: transfer the calculated diluent volume from reagent block A1, blow out, touch tip at 35 mm/s. Skip any tube whose diluent volume is zero.

5)  Drop tip.

6)  For each of the twelve antibodies: pick up a fresh tip, transfer the calculated stock volume from its stock well into the working well two rows below in the same column, blow out, touch tip at 35 mm/s, mix 10 × 4.9 µL (70% of the 7 µL in the tube, so the tip does not pull air), drop tip.

### Step 1 - Linker conjugation

The linker mix is made for 1 µL per µg of antibody, plus 10% overage so the last tubes are not short: 12 × 3.0 µL × 1.1 = 39.6 µL, split 10:1 between Linker 1 and Linker 2.

*Table 6. Composition of the linker mix*

| Component | Volume |
| --- | --- |
| Linker 1 | 36.0 µL |
| Linker 2 | 3.6 µL |
| Linker mix, total | 39.6 µL |
| Linker mix per antibody | 3.0 µL |

Reagents: Linker 1, reagent block A5; Linker 2, reagent block A6; destination, PCR block A1.

Steps:

1)  Keep the slot 1 temperature module at 4°C.

2)  Pick up tip.

3)  Linker 1 exceeds the 20 µL maximum of the p20, so it is moved as two equal chunks of 18.0 µL with the same tip. For each chunk: aspirate 18.0 µL from A5, dispense into PCR block A1 at 1 mm above the bottom and 1 mm off centre, blow out, then sweep the tip along the wall (2.5 mm above the bottom, 1.3 mm off centre, at 10 mm/s) and leave the well at 50 mm/s.

4)  Drop tip.

5)  Pick up a fresh tip, transfer 3.6 µL Linker 2 from A6 into the same well, mix 5 × 5 µL, blow out, sweep the tip along the wall as above, drop tip. (The run stops if Linker 2 would exceed 20 µL.)

6)  Set the slot 7 temperature module to 37°C, then PAUSE - INCUBATION. Start manual timing for 120 min and press Resume when it is up.

### Step 2 - Linker crosslinking and UV irradiation

Reagents: linker mix, PCR block A1; antibody working solutions, antibody block C1-C6 and D1-D6.

Steps:

1)  Set the slot 7 temperature module to 4°C.

2)  For each of the twelve antibody tubes:

- Pick up a fresh tip.

- Aspirate 3.0 µL linker mix from PCR block A1 at 1 mm above the bottom and dispense it against the tube wall at 1 mm above the bottom and 1 mm off centre.

- Mix 8 × 7 µL (70% of the 10 µL in the tube) at 0.5 mm above the bottom, at half speed.

- Wait 2 s, then blow out at 1 mm above the bottom of the tube.

- In place of a spin-down: move the tip to 4.0 mm above the bottom, 1.3 mm off centre, at 10 mm/s; drag it down the wall to 0.5 mm at 5 mm/s; then withdraw to 2 mm above the tube at 20 mm/s.

- Drop tip.

3)  PAUSE - MANUAL UV CROSSLINK. Cap the tubes, lay them on their side on ice under approximately 365 nm UV for 120 min. Return the tubes to the same positions with the caps open and press Resume.

### Step 3 - MWCO clean-up and QC sample 1

Reagents: storage buffer, reagent block B1-B6; antibody tubes, antibody block C1-C6 and D1-D6; filter tubes, work block C1-C6 and D1-D6.

Steps:

1)  Set the slot 7 temperature module to 4°C. Set the p1000 to aspirate and dispense at 200 µL/s and blow out at 75 µL/s.

2)  For each of the twelve tubes, using the p1000:

- Pick up tip.

- Aspirate 490 µL storage buffer from its buffer tube (one tube per two samples) at 2 mm above the bottom, wait 2 s, dispense into the antibody tube at 2 mm, blow out, mix 5 × 200 µL.

- Aspirate the full 500 µL from the same tube at 0.5 mm above the bottom, wait 2 s.

- Dispense into the filter tube at the same grid position on the work block (4 mm above the bottom), blow out.

- Drop tip.

3)  Keep the slot 1 temperature module at 4°C.

4)  PAUSE - SPIN. Cap and balance the rotor; spin at 14,000 g for 10-30 min until about 15 µL remains. Detach the filter, place it upside down in a new clean tube and spin at 1,000 g for 2 min to collect the sample. Return the twelve recovered tubes to work block C1-C6 and D1-D6 and press Resume. The protocol then records about 15 µL in each recovered tube for the deck view.

5)  QC SAMPLE 1: set the p20 to aspirate and dispense at 4 µL/s. For each of the twelve tubes, pick up a 20 µL tip, mix 3 × 5 µL at 2.5 mm above the bottom, aspirate 2.0 µL, dispense into PCR block G1-G12 at 1 mm above the bottom, drop tip.

6)  Each tube now holds 13 µL.

### Step 4 - Tn5-1 conjugation and QC sample 2

Reagents: Tn5-1, work block A1, 20 µL.

Steps:

1)  Set the slot 7 temperature module to 22°C.

2)  PAUSE. Place the Tn5-1 tube in work block A1 (keep it on ice until this point) and confirm the batch concentration. Press Resume.

3)  For each of the twelve tubes: pick up a tip, aspirate 0.88 µL Tn5-1 from A1 at 2.5 mm above the bottom, dispense into the sample tube at 2.5 mm, and mix 5 × 8 µL straight away with the tip still in the liquid (0.88 µL is below the p20 minimum), drop tip.

4)  PAUSE - INCUBATION. Wait 60 min at room temperature, protected from light. Remove the Tn5-1 tube from A1 and press Resume.

5)  QC SAMPLE 2: for each of the twelve tubes, pick up a tip, aspirate 2.0 µL at 2.5 mm above the bottom, dispense into PCR block H1-H12, drop tip.

6)  Home the robot.

7)  PAUSE. Take the PCR plate out of the robot and run rows G and H on SDS-PAGE to check the band shift. Place the Tn5-2 tube in work block A2 (keep it on ice until this point) and press Resume.

### Step 5 - Dimerisation master mix

*Table 7. Dimerisation recipe, per sample and as the 20-fold batch*

| Component | Per sample (µL) | 20-fold mix (µL) |
| --- | --- | --- |
| Water | 0.26 | 5.2 |
| Annealing buffer | 5.5 | 110.0 |
| Glycerol, 100% | 12.6 | 252.0 |
| Adapter mix | 3.56 | 71.2 |
| Tn5-2 | 2.23 | 44.6 |
| Total | 24.15 | 483.0 |

Reagents: water, reagent block A1; annealing buffer, C5; glycerol, C6; adapter mix, work block A3; Tn5-2, work block A2; destination, reagent block C1.

Every transfer that moves glycerol uses a viscosity profile (`GLYCEROL_SETTINGS`). The profile is chosen from the glycerol fraction of the liquid being moved, and the fraction changes as the mix is built: about 69% after the glycerol alone has gone in, 52% in the finished master mix, and 36% once the master mix is diluted by the enzyme complex in the sample tube. None of the glycerol transfers uses touch tip.

*Table 8. Glycerol profiles used in Step 5*

| Profile | Used for | Aspirate (µL/s) | Pause (s) | Dispense (µL/s) | Pause (s) | Withdraw (mm/s) | Blow out (µL/s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| p1000, 99% | 252.0 µL glycerol into C1 | 41.2 | 20 | 19.2 | 20 | 1 | 5 |
| p1000, 90% | Mix 5 × 220 µL after the glycerol | 164.7 | 10 | 109.8 | 10 | 3 | 15 |
| p1000, 50% | Final mix, 10 × 300 µL | 247.1 | 3 | 247.1 | 3 | 30 | 75 |
| p20, 90% | 12.08 / 12.07 µL into each tube | 5.3 | 7 | 5.3 | 7 | 2 | 0.5 |
| p20, 10% | Mix 8 × 15 µL inside each tube | 6.8 | 2 | 6.8 | 2 | 5 | 0.5 |

Steps:

1)  Set the slot 1 temperature module to 4°C and the slot 7 module to 22°C.

2)  Water 5.2 µL: with the p20, aspirate from A1 at 1 mm above the bottom, dispense into C1 at 2 mm, blow out 2 mm below the rim, touch tip 2 mm below the rim at 20 mm/s.

3)  Annealing buffer 110.0 µL: with the p1000, aspirate at 30 µL/s, wait 3 s, withdraw at 15 mm/s; dispense into C1 at 25 µL/s with a 15 µL push-out, wait 3 s, withdraw at 15 mm/s, touch tip.

4)  Glycerol 252.0 µL with the p1000 99% profile: aspirate from C6 at 41.2 µL/s, pause 20 s, withdraw from the glycerol tube at 1 mm/s; dispense into C1 at 19.2 µL/s, pause 20 s. With the same tip, mix 5 × 220 µL with the 90% profile, then withdraw at 3 mm/s and blow out at 15 µL/s near the rim.

5)  Adapter mix 71.2 µL: four p20 transfers of 17.8 µL from work block A3 (3 mm above the bottom), a fresh tip for each, blow out, touch tip.

6)  Tn5-2 44.6 µL: three p20 transfers of 14.87, 14.87 and 14.86 µL from work block A2, a fresh tip for each: aspirate at 3 µL/s, wait 1 s, dispense at 3 µL/s with a 1 µL push-out, wait 1 s, touch tip.

7)  Mix the 483 µL master mix: 10 × 300 µL with the p1000 50% profile at 2 mm above the bottom, withdraw at 30 mm/s and blow out at 75 µL/s near the rim.

8)  Distribute 24.15 µL to each of the twelve recovered tubes on the work block as two transfers of 12.08 and 12.07 µL, a fresh tip for each, with the p20 90% profile: aspirate at 5.3 µL/s, pause 7 s, withdraw at 2 mm/s, dispense at 4 mm above the bottom at 5.3 µL/s, pause 7 s. After the first transfer, withdraw at 2 mm/s and blow out at 0.5 µL/s. After the second transfer, mix 8 × 15 µL with the p20 10% profile, then withdraw at 5 mm/s and blow out at 0.5 µL/s.

9)  PAUSE - INCUBATION. Start manual timing for 60 min at room temperature and press Resume when it is up.

10) Set the slot 1 temperature module to 4°C. End of run.
