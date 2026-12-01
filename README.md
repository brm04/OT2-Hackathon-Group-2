# OT2-Hackathon-Group-2


High-throughput conjugation of enzyme-antibody (Tn5) probes — OT-2 protocol.

Follows "General Workflow and Protocol for Conjugation":
  1. Conjugate Linker 1 to Linker 2 (2 h, 37 °C)
  2. Crosslink linker product to each antibody (1 µL per 1 µg)    -> MANUAL UV 2 h on ice
  3. Top up with Storage Buffer to 500 µL, load MWCO filter        -> MANUAL centrifugation
     QC: 2 µL to a cold 0.2 mL tube
  4. Conjugate Linker 2 to Tn5 enzyme 1 (1 h, RT); QC: 2 µL
  5. Dimerise with Tn5 enzyme 2 + adapters (master mix, 1 h, RT)

Steps the robot can't do (spin-downs, UV, centrifugation, filter inversion) are
replaced by protocol pauses with instructions shown in the Opentrons App.
"Briefly spin down" is replaced by dispensing at the tube bottom + blow-out.

DECK LAYOUT
  Slot 1  Temperature module (COLD, 4 °C) + 96-well aluminium block w/ NEST 0.2 mL PCR tubes
            A1 Tn5 enzyme 1 | B1 Tn5 enzyme 2 (20 µM) | C1 Adapter mix (50 µM)
            Columns 3+ : empty QC tubes (post-cleanup QC first, then post-Tn5 QC)
  Slot 3  Temperature module (REACTION) + 24-well aluminium block w/ 1.5 mL LoBind tubes
            A1 empty tube -> linker mix | A2 empty tube -> dimerisation master mix
            B1, B2, ... antibody tubes (loaded after step 1 — see pause)
  Slot 4  MWCO filters (Amicon UFC5100) in a 24-tube rack, same positions as samples
  Slot 5  24-tube rack, 1.5 mL tubes (RT):
            A1 Linker 1 (33 µM) | A2 Linker 2 (330 µM) | A3 Annealing buffer
            A4 Glycerol | A5 Nuclease-free water
  Slot 6  15 mL conical rack: A1 Storage buffer
  Slot 7, 8  20 µL tips | Slot 9  1000 µL tips
  Left mount P20 single GEN2, right mount P1000 single GEN2

STEP FILES (steps/)
  The protocol is split into one standalone file per step, each runnable on its own:
    step1_linker_mix.py  step2_linker_to_antibodies.py  step3_buffer_and_mwco.py
    step4_qc_and_tn5.py  step5_dimerisation.py
  Every file uses the same deck layout above and contains an identical
  "SHARED: deck" block. Each file tags its own inputs (including products of
  earlier steps) so the App's Liquids screen shows what to load for that step.
  To combine: keep one SHARED block, then paste each file's STEP sections in order.
