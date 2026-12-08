# Opentrons OT-2 Protocol -- Enzyme-Antibody Probe Conjugation

## 1. What this protocol does

The protocol builds twelve enzyme-antibody probes. Each probe is one antibody carrying a Tn5 transposase dimer, assembled in five stages. The antibody is first normalised to a common concentration, a bifunctional linker is attached and covalently crosslinked to it by UV, unreacted linker is removed on a molecular-weight cut-off filter, a first Tn5 monomer is coupled to the antibody, and a second monomer is added to close the active dimer.

The robot performs every liquid-handling step. Four operations happen off the deck and are carried out by the operator at pause points: UV crosslinking, centrifugation, incubation in the dark, and SDS-PAGE sampling. Two further pauses are timed incubations: the 2 h linker conjugation at 37°C and the final 1 h dimerisation. The robot will hold position and the operator runs the clock.

<p align="center"><strong>Table 1. Division of work between robot and operator</strong></p>

| Stage | What the robot does | What the operator does |
| --- | --- | --- |
| 0 | Prepares 12 equimolar antibody working solutions from stocks of different concentration | Input concentration of the stock antibodies and loads the 12 stocks on the cold block |
| 1 | Mixes Linker 1 and Linker 2 at 10:1, sets 37°C and pauses | Starts a 2 h timer, presses Resume when it is up |
| 2 | Adds 3.0 µL of linker mix to each antibody and mixes | Caps the tubes and crosslinks them under UV for 2 h on ice |
| 3 | Tops each tube up to 500 µL, moves it into a cut-off filter, takes QC sample 1 | Centrifuges and recovers the retentate |
| 4 | Adds 0.88 µL Tn5-1 to each tube, mixes, takes QC sample 2 | Incubates for 60 min in the dark, then runs SDS-PAGE |
| 5 | Builds a 483 µL dimerisation master mix and adds 24.15 µL to each tube, then pauses | Starts a 1 h timer, presses Resume when it is up |

## 2. Deck set-up

<p align="center"><strong>Table 2. Hardware setting</strong></p>

| Setting | Details |
| --- | --- |
| Robot / API level | OT-2, Opentrons API 2.26 |
| Pipettes | p20 single-channel GEN2 (left mount); p1000 single-channel GEN2 (right mount) |
| Samples per run | 12 antibodies in 1.5 mL tubes |
| Tube format | 1.5 mL screw-cap tubes in the slot 1 and slot 6 aluminium blocks; 1.5 mL snap-cap Eppendorf tubes in the slot 3 rack |
| Deck slots used | 1, 3, 6, 7, 9, 10, 11 |
| Final product | 12 tubes of Tn5-antibody probe, approximately 36 µL each |

<p align="center"><strong>Table 3. Labware per slot</strong></p>

| Slot | Labware | Purpose |
| --- | --- | --- |
| 1 | Temperature Module + 24-position 1.5 mL screw-cap aluminium block | Antibody block, held at 4°C: stocks in A1-A6 and B1-B6, working solutions in C1-C6 and D1-D6 |
| 3 | 24-position 1.5 mL Eppendorf snap-cap tube rack | Work block: A1 Tn5-1, A2 Tn5-2, A3 adapter mix, C1-C6 and D1-D6 filter tubes |
| 6 | 24-position 1.5 mL screw-cap aluminium block | Reagent block: A1 water/diluent, A5 Linker 1, A6 Linker 2, B1-B6 storage buffer, C1 master mix, C5 annealing buffer, C6 glycerol |
| 7 | Temperature Module + 96-well PCR aluminium block | A1 linker mix, G1-G12 QC sample 1, H1-H12 QC sample 2 |
| 9 | 1000 µL tip rack | p1000, right mount |
| 10 | 20 µL tip rack | p20, left mount |
| 11 | 20 µL tip rack | p20, second rack |


<img width="1417" height="738" alt="figure_1_labware" src="https://github.com/user-attachments/assets/bafb8c31-9eec-406f-ad32-b414f43bfd51" />

<p align="center"><em>Figure 1. Labware setting</em></p>

## 3. Reagents

<p align="center"><strong>Table 4. Reagent map for the run (For 12 samples)</strong></p>

| Reagent | Position | Loaded volume | Note |
| --- | --- | --- | --- |
| Water / diluent | Reagent block A1 | 100 µL | Dilutes the antibody stocks and is also the water of the master mix |
| Linker 1 | Reagent block A5 | 50 µL | - |
| Linker 2 | Reagent block A6 | 10 µL | - |
| Storage buffer | Reagent block B1-B6 | 1.5 mL each | - |
| Annealing buffer | Reagent block C5 | 120 µL | - |
| Glycerol, 100% | Reagent block C6 | 260 µL | - |
| Adapter mix | Work block A3 | 80 µL | - |
| Tn5-1 | Work block A1 | 20 µL | Placed at Step 4 only; keep on ice until then |
| Tn5-2 | Work block A2 | 50 µL | Placed at Step 5 only; keep on ice until then |
| Antibody stocks | Antibody block A1-A6, B1-B6 | 50 µL each | 1.0-2.1 mg/mL in this run |
| Dimerisation master mix | Reagent block C1 | built in Step 5 | Starts empty |

## 4. Steps

### Step 0 - Antibody working solutions

The twelve stocks may differ in concentration from run to run, but every downstream step need to handle the same mass of antibody in the same volume.

Antibody nomalization will be done as follows: Each working solution therefore contains 3 µg of antibody in 7 µL, that is 0.43 mg/mL. The stock volume follows from `Vstock = 3 / Cstock` and the diluent volume from `Vdiluent = 7 - Vstock`.

Therefore the concentrations are not typed into the robot script. They travel in a CSV file. Operator need to write the concentrations into the CSV by hand (The example CSV is on the protal *ot2_protocol_csv-importer.html*). Upload the file to the portal, which returns a ready-to-run Opentrons protocol with the volumes already calculated and written in. Upload that protocol to the Opentrons app and start the run.

<p align="center"><strong>Table 5. Example CSV</strong></p>

```csv
source_tube,concentration_mg_per_mL
A1,1
A2,1.1
A3,1.2
A4,1.3
A5,1.4
A6,1.5
B1,1.6
B2,1.7
B3,1.8
B4,1.9
B5,2
B6,2.1
```

<p align="center"><img width="2628" height="5983" alt="interface_overview" src="https://github.com/user-attachments/assets/a0ad7363-712a-40d1-9528-4171d7ea3df6" />

<p align="center"><em>Figure 2. CSV upload protal</em></p>

**Reagents:** antibody stocks, antibody block A1-A6 and B1-B6; water/diluent, reagent block A1.

**Steps:**

1. Set the slot 1 temperature module to 4°C.
2. Pick up one 20 µL tip and keep it for the whole diluent loop.
3. For each of the twelve working tubes C1-C6 and D1-D6: transfer the calculated diluent volume from reagent block A1, blow out, touch tip at 35 mm/s. Skip any tube whose diluent volume is zero.
4. Drop tip.
5. For each of the twelve antibodies: pick up a fresh tip, transfer the calculated stock volume from its stock well into the working well two rows below in the same column, blow out, touch tip, mix 10 × 4.9 µL, drop tip.
6. If a stock needs less than 2 µL the run continues but logs a warning that accuracy is reduced. If a stock is more dilute than 0.43 mg/mL the run stops, because the target concentration cannot be reached.

### Step 1 - Linker conjugation

<p align="center"><strong>Table 6. Composition of the linker mix</strong></p>

| Component | Volume |
| --- | --- |
| Linker 1 | 36.0 µL |
| Linker 2 | 3.6 µL |
| Linker mix, total | 39.6 µL |
| Linker mix per antibody | 3.0 µL |

**Reagents:** Linker 1, reagent block A5; Linker 2, reagent block A6; destination, PCR block A1.

**Steps:**

1. Pick up tip.
2. Linker 1 exceeds the 20 µL maximum of the p20, so it is moved as two equal chunks of 18.0 µL. For each chunk: aspirate 18.0 µL from A5, dispense into PCR block A1 at 1 mm above the bottom and 1 mm off centre, blow out, then smear the tip slowly up the wall.
3. Drop tip.
4. Pick up a fresh tip, transfer 3.6 µL Linker 2 from A6 into the same well, mix 5 × 5 µL, blow out, smear up the wall, drop tip.
5. Set the slot 7 temperature module to 37°C, then **PAUSE - INCUBATION**. Start manual timing for 120 min and press Resume when it is up.

### Step 2 - Linker crosslinking and UV irradiation

**Reagents:** linker mix, PCR block A1; antibody working solutions, antibody block C1-C6 and D1-D6.

**Steps:**

1. Set the slot 7 temperature module to 4°C.
2. For each of the twelve antibody tubes:
   - Pick up a fresh tip.
   - Transfer 3.0 µL linker mix from PCR block A1, dispensing against the tube wall at 1 mm above the bottom and 1 mm off centre.
   - Mix 8 × 7 µL at half speed.
   - Wait 2 s.
   - Blow out at the bottom of the tube.
   - Drag the tip down the wall from 4.0 mm to 0.5 mm at 5 mm/s, then withdraw to 2 mm above the tube at 20 mm/s.
   - Drop tip.
3. **PAUSE - MANUAL UV CROSSLINK.** Cap the tubes, lay them on their side on ice under approximately 365 nm UV for 120 min. Return the tubes to the same positions with the caps open and press Resume.

### Step 3 - MWCO clean-up and QC sample 1

**Reagents:** storage buffer, reagent block B1-B6; antibody tubes, antibody block C1-C6 and D1-D6; filter tubes, work block C1-C6 and D1-D6.

**Steps:**

1. For each of the twelve tubes, using the p1000:
   - Pick up tip.
   - Transfer 490 µL storage buffer from its buffer tube into the antibody tube, wait 2 s, blow out, mix 5 × 200 µL.
   - Aspirate 500 µL from the same tube at 0.5 mm above the bottom, wait 2 s.
   - Dispense into the filter tube at the same grid position on the work block, blow out.
   - Drop tip.
2. **PAUSE - SPIN.** Cap and balance the rotor; spin at 14,000 g for 10-30 min at 4°C until about 15 µL remains. Detach the filter, invert it into a clean tube and spin at 1,000 g for 2 min to collect the sample. Return the twelve recovered tubes to work block C1-C6 and D1-D6 and press Resume.
3. **QC SAMPLE 1:** for each of the twelve tubes, pick up a 20 µL tip, mix 3 × 5 µL, aspirate 2.0 µL, dispense into PCR block G1-G12, drop tip.
4. Each tube now holds 13 µL.

### Step 4 - Tn5-1 conjugation and QC sample 2

**Reagents:** Tn5-1, work block A1, 20 µL.

**Steps:**

1. **PAUSE.** Place the Tn5-1 tube in work block A1.
2. For each of the twelve tubes: pick up a tip, transfer 0.88 µL Tn5-1 from A1, dispense into the sample tube, mix 5 × 8 µL, drop tip.
3. **PAUSE - INCUBATION.** Wait 60 min at room temperature, protected from light. Remove the Tn5-1 tube from A1 and press Resume.
4. **QC SAMPLE 2:** for each of the twelve tubes, aspirate 2.0 µL and dispense into PCR block H1-H12.
5. **PAUSE.** Take the PCR plate out of the robot and run rows G and H on SDS-PAGE to check the band shift. Place the Tn5-2 tube in work block A2 and press Resume.

### Step 5 - Dimerisation master mix

<p align="center"><strong>Table 7. Dimerisation recipe, per sample and as the 20-fold batch</strong></p>

| Component | Per sample (µL) | 20-fold mix (µL) |
| --- | --- | --- |
| Water | 0.26 | 5.2 |
| Annealing buffer | 5.5 | 110.0 |
| Glycerol, 100% | 12.6 | 252.0 |
| Adapter mix | 3.56 | 71.2 |
| Tn5-2 | 2.23 | 44.6 |
| Total | 24.15 | 483.0 |

**Reagents:** water, reagent block A1; annealing buffer, C5; glycerol, C6; adapter mix, work block A3; Tn5-2, work block A2; destination, reagent block C1.

Every transfer that moves glycerol uses a viscosity profile. The profile is chosen from the glycerol fraction of the liquid being moved, and the fraction changes as the mix is built: about 69% after the glycerol alone has gone in, 52% in the finished master mix, and 36% once the master mix is diluted by the enzyme complex in the sample tube.

<p align="center"><strong>Table 8. Glycerol profiles used in Step 5</strong></p>

| Profile | Used for | Aspirate (µL/s) | Pause (s) | Dispense (µL/s) | Pause (s) | Withdraw (mm/s) | Blow out (µL/s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| p1000, 99% | 252.0 µL glycerol into C1 | 41.2 | 20 | 19.2 | 20 | 1 | 5 |
| p1000, 90% | Mix 5 × 220 µL after the glycerol | 164.7 | 10 | 109.8 | 10 | 3 | 15 |
| p1000, 50% | Final mix, 10 × 300 µL | 247.1 | 3 | 247.1 | 3 | 30 | 75 |
| p20, 90% | 12.08 / 12.07 µL into each tube | 5.3 | 7 | 5.3 | 7 | 2 | 0.5 |
| p20, 10% | Mix 8 × 15 µL inside each tube | 6.8 | 2 | 6.8 | 2 | 5 | 0.5 |

**Steps:**

1. Set the slot 1 temperature module to 4°C and the slot 7 module to 22°C.
2. Water 5.2 µL: with the p20, transfer from A1 into C1, blow out, touch tip.
3. Annealing buffer 110.0 µL: with the p1000 at 30 µL/s, wait 3 s, dispense into C1 at 25 µL/s with a 15 µL push-out, touch tip.
4. Glycerol 252.0 µL with the p1000 99% profile: aspirate at 41.2 µL/s, pause 20 s, withdraw to the mouth of the tube at 1 mm/s, dispense at 19.2 µL/s, pause 20 s. Then mix 5 × 220 µL with the 90% profile, withdraw at 3 mm/s and blow out at 5 µL/s at the rim of the tube. No touch tip.
5. Adapter mix 71.2 µL: four p20 transfers of 17.8 µL, a fresh tip for each, blow out, touch tip.
6. Tn5-2 44.6 µL: three p20 transfers of 14.87, 14.87 and 14.86 µL at 3 µL/s, touch tip.
7. Mix the 483 µL master mix: 10 × 300 µL with the p1000 50% profile, withdraw at 30 mm/s and blow out at 75 µL/s at the rim. No touch tip.
8. Distribute 24.15 µL to each of the twelve tubes as two transfers of 12.08 and 12.07 µL with the p20 90% profile: aspirate at 5.3 µL/s, pause 7 s, dispense at 5.3 µL/s, pause 7 s, blow out at 0.5 µL/s. No push-out and no touch tip. After the second transfer mix 8 × 15 µL with the p20 10% profile, then withdraw at 5 mm/s.
9. **PAUSE - INCUBATION.** Start manual timing for 60 min at room temperature and press Resume when it is up.
10. Set the slot 1 temperature module to 4°C. End of run.
