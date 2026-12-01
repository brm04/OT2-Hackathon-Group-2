# Validation plan — Tn5 conjugation protocol

Validate in chunks, cheapest first. Do not run a chunk on the robot until the one before it has passed.

Each robot chunk is its own protocol file in this folder (`00_deck_check.py` … `05_dimerisation.py`). Upload it to the Opentrons App and run it like any protocol. The deck layout is the same as the full protocol, `conjugation_protocol_from-doc.py`. The part files copy the full protocol's steps, so after changing a step in one, make the same change in the other.

| # | Chunk | Where | Time | Reagents |
|---|-------|-------|------|----------|
| A | Simulation matrix | Laptop | ~10 s | none |
| 0 | Deck & position check (`00_deck_check.py`) | Robot | ~10 min | none |
| 1 | Linker mix (`01_linker_mix.py`) | Robot | ~5 min (dry run) | water |
| 2 | Linker onto antibodies (`02_linker_to_antibodies.py`) | Robot | ~5 min | water |
| 3 | Buffer top-up & MWCO load (`03_buffer_and_mwco.py`) | Robot | ~10 min | water + **real filters** |
| 4 | QC + Tn5 enzyme 1 (`04_qc_and_tn5.py`) | Robot | ~10 min | water, 50% glycerol, balance |
| 5 | Dimerisation (`05_dimerisation.py`) | Robot | ~10 min | water, 50% glycerol |
| F | Full protocol, dry run | Robot | ~1 h + manual steps | water / 50% glycerol |
| R | First real run, 1-2 antibodies | Robot | ~5 h | real |

**For every robot chunk:** Dry run is On by default in the part files. The App's Liquids screen lists exactly what to load, and where, for the chosen section. Use water for aqueous reagents and 50% glycerol for Tn5 enzymes, glycerol and annealing buffer. Put fresh tips in slots 7-9.

---

## A — Simulation matrix (before any robot time)

```
.venv/bin/python validation/simulate_all.py
```

This simulates every part file and the full protocol with up to 7 parameter scenarios: defaults, dry run, 1 sample at minimum amounts, 16 samples at maximum, a small Tn5 batch, maximum overage, and an invalid MWCO volume that must be rejected. It reports tips used, pauses, timed delays, and any pipetting below a pipette's minimum volume.

**Pass:** the last line is `ALL RUNS OK`. Rerun after every code change.

Known warnings (see **Open issues**):
- 0.88 µL Tn5 enzyme 1 is below the P20 minimum.
- With 1 sample at minimum amounts, the linker mix and dimerisation water volumes drop below 1 µL.

## 0 — Deck & position check (no liquid)

Settings: Number of antibodies = **16** (the default; visits every possible position).

Each pipette picks up one tip, visits every well it will use (2 mm above the rim), then stops at 5 depth checks.

- [ ] No collisions. Labware sits in the slots shown in the README.
- [ ] Depth: P20 ~1 mm above the bottom of the 0.2 mL tube (slot 1). Most critical for the 0.88 µL Tn5 addition.
- [ ] Depth: P20 ~1 mm above the bottom of the 1.5 mL tube (slots 3 and 5).
- [ ] Depth: P1000 ~3 mm above the bottom of the 15 mL conical.
- [ ] Depth: P1000 **above the MWCO membrane, not touching it**. Slot 4 uses stand-in labware. If this fails, build a custom UFC5100 labware definition before chunk 3.

If a position is off, redo labware position check / calibration in the App, not the code.

## 1 — Linker mix

Settings: defaults (4 antibodies).

- [ ] Weigh slot 3 A1 before and after. Expected mass ≈ (Linker 1 + Linker 2 volume from the run log) mg, within ±5%.
- [ ] Mixing does not splash or create bubbles.
- [ ] The reaction module reaches 37 °C.

## 2 — Linker onto antibodies

Settings: defaults. Load water as "linker mix" and "antibody", as the App's Liquids screen shows.

- [ ] Each antibody tube gains 10 µL (1 µL per µg). Weigh 2 tubes.
- [ ] Gentle mixing leaves no droplets on the tube wall.
- [ ] Repeat with Antibody per tube = 20 µg, to test the 2-load (>20 µL) path.

## 3 — Buffer top-up & MWCO load (use real filters)

Settings: defaults. Put real Amicon UFC5100 filters in collection tubes in slot 4.

- [ ] Each sample tube reaches the MWCO load volume (500 µL). Weigh 2.
- [ ] The P1000 aspirates from the 15 mL conical without going dry. Watch the last sample.
- [ ] Each filter receives the full volume. The tip does not touch the membrane, and nothing is left in the sample tube.
- [ ] Spin the filters to confirm the membranes are intact (water flows through).

## 4 — QC sampling + Tn5 enzyme 1 (highest-risk chunk)

Settings: defaults. Use 50% glycerol as Tn5 enzyme 1.

- [ ] **Gravimetric check of the Tn5 addition (0.88 µL).** Weigh 4 tubes before and after on a 0.01 mg balance. Record the mean and CV. Target: within ±10%, CV < 5%.
- [ ] Gravimetric check of the 2 µL QC withdrawals into the slot 1 tubes. Target: within ±10%.
- [ ] No droplet is left on the outside of the tip after aspirating glycerol, and the touch-tip clears it.
- [ ] The QC tubes in slot 1 stay at 4 °C.

## 5 — Dimerisation

Settings: defaults.

- [ ] The master mix in slot 3 A2 is homogeneous after mixing. Add a little dye to the "glycerol" to check by eye.
- [ ] Each sample receives ~24 µL of master mix (weigh 2). Final volume ≈ 36 µL.
- [ ] Repeat with Number of antibodies = 16. This switches to the P1000 mixing path.

## F — Full protocol, dry run

File: `conjugation_protocol_from-doc.py`. Settings: Dry run = On, 4 antibodies, water/glycerol stand-ins.

- [ ] The 3 manual pauses (load antibodies → UV → MWCO) give clear instructions and resume cleanly.
- [ ] The final run log message matches tube positions on the deck.
- [ ] Note the total hands-on and robot time.

## R — First real run

Use 1-2 antibodies, Dry run = **Off**. Compare the post-cleanup and post-Tn5 QC samples against a manual (hand-pipetted) conjugation.

---

## Open issues found by validation

1. **Tn5 enzyme 1 at 0.88 µL is below the P20's 1 µL minimum.** Chunk 4's gravimetric check decides whether this is acceptable. If not: pre-dilute enzyme 1, or add it as a mini master mix.
2. **Small runs push volumes below 1 µL.** With 1 sample at low µg, the Linker 2 volume (0.1 µL) and dimerisation water (0.3 µL) fall below the P20 minimum. Options: a minimum batch size for the shared mixes, or raising the minimum antibody amount.
3. **MWCO filter labware is a stand-in** (1.5 mL tube rack). Chunk 0 and chunk 3 must confirm the dispense height, or a custom definition is needed.

## Results log

| Date | Chunk | Settings | Result | Notes / measurements | Initials |
|------|-------|----------|--------|----------------------|----------|
| | | | | | |
