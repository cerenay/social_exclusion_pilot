# Screenshot checklist

How to take a complete set of 100%-faithful screenshots per treatment.

## Setup

In a terminal on your Mac:

```bash
cd ~/social_exclusion_pilot/2025_new_design_and_experiment/experiment_code/social_exc_2025
otree devserver
```

That starts the dev server at `http://localhost:8000`. Open that URL in a browser.

Log in to the admin interface (default password is `12345` unless you set a different one).

## Taking screenshots per treatment

For each of the five treatments:

1. In the admin's left sidebar, go to **Sessions**.
2. Click **Create new session**.
3. From the "Session config" dropdown, pick one of the five debug configs:
   - `t1_debug` — DEBUG — force T1 (no identity, random exclusion)
   - `t2_debug` — DEBUG — force T2 (no identity, spectator exclusion)
   - `t3_debug` — DEBUG — force T3 (identity, no exclusion)
   - `t4_debug` — DEBUG — force T4 (identity, random exclusion)
   - `t5_debug` — DEBUG — force T5 (identity, spectator exclusion)
4. Set the number of participants to **2** (so Part 3 can pair you with yourself in a second tab).
5. Create the session, open the session's "Links" tab, copy the demo participant URL.
6. Open the demo URL in one browser tab. (Open a second tab with the second participant's URL for the dictator pair — see note at bottom.)
7. Click through every page and screenshot each one.

## Screenshot shortcut (macOS)

`Cmd + Shift + 5` opens the screenshot toolbar — select "Capture Selected Window" for a clean window shot, or "Capture Selected Portion" to crop. Saves to the Desktop by default.

## Pages to capture per treatment

Suggested filename pattern: `tX_NN_pagename.png`

| # | App | Page | Suggested filename |
|---|---|---|---|
| 01 | painting_choice | Welcome (consent) | `tX_01_welcome.png` |
| 02 | painting_choice | Intro (Part 1 overview) | `tX_02_intro.png` |
| 03 | painting_choice | PaintingChoice (5 pairs) | `tX_03_paintings.png` |
| 04 | painting_choice | Transition (group assignment) | `tX_04_group.png` |
| 05 | painting_choice | Explanation (reasons) | `tX_05_explanation.png` |
| 06 | counting_matrix | Instructions (Part 2) | `tX_06_instructions.png` |
| 07 | counting_matrix | SliderExample (practice) | `tX_07_slider_practice.png` |
| 08 | counting_matrix | MatrixTask (5 sliders) | `tX_08_slider_task.png` |
| 09 | counting_matrix | Results (slider results) | `tX_09_slider_results.png` |
| 10 | dictator | Introduction (Part 3 overview) | `tX_10_dictator_intro.png` |
| 11 | dictator | offer_1 (Round 1 baseline) | `tX_11_offer_round1.png` |
| 12 | dictator | offer_2 (Round 2 group scenarios) | `tX_12_offer_round2.png` |
| 13 | dictator | offer_3 (Round 3 task scenarios) | `tX_13_offer_round3.png` |
| 14 | dictator | Results (allocation outcome) | `tX_14_dictator_results.png` |
| 15 | dictator | totPayoffs (final summary) | `tX_15_totpayoffs.png` |
| 16 | postExp_survey | Postexp_surv1 (familiarity) | `tX_16_survey_familiarity.png` |
| 17 | postExp_survey | Postexp_surv2 (identity/task feelings) | `tX_17_survey_feelings.png` |
| 18 | postExp_survey | Postexp_surv2b (emotions) | `tX_18_survey_emotions.png` |
| 19 | postExp_survey | Postexp_surv3 (allocation questions) | `tX_19_survey_allocation.png` |
| 20 | postExp_survey | Demo (demographics) | `tX_20_demographics.png` |
| 21 | postExp_survey | EndSurvey (thank you) | `tX_21_end.png` |

Replace `tX` with `t1`, `t2`, `t3`, `t4`, or `t5`.

**Total**: 21 pages × 5 treatments = **105 screenshots**.

## Notes

- **Dictator pairing.** The dictator Part 3 has a GroupingWaitPage that waits for a partner. Options:
  - Open the second demo participant URL in a second tab, click through them to the same point, so the pair forms. (Both participants get the same `force_treatment`, so you'll see Treatment X's version from both sides.)
  - OR just wait 60 seconds on the GroupingWaitPage; the solo-fallback kicks in and you continue alone (Part 3 pages still look the same except for the match-summary line and the recipient view).
- **GroupingWaitPage itself** is not in the standard flow screenshots since it's a waiting indicator. If you want to capture it, screenshot it before the pair forms (or during the solo wait).
- **Spectator CSV.** `social_exc_2025/spectator_decisions.csv` is in place (the mock version), so T2 and T5 will show real spectator-driven text in their Part 2 Instructions and the match-summary on dictator Results.
- **Group assignment is still random** per participant (you don't force Klee or Kandinsky). Click through PaintingChoice making an obvious K or D pattern (5× all A for Klee if klee_letter_map is "AAAAA", etc. — but easier to just see what you get and repeat if needed).
- **Reset the database** before starting if you've already run sessions:
  ```bash
  otree resetdb
  otree devserver
  ```

## Compiling for sharing

Once you have the 105 PNGs, options:

- Zip the folder: `zip -r screenshots.zip screenshots/`
- Compile into a PDF via Preview on macOS: select PNGs in Finder → right-click → Open with Preview → File → Print → Save as PDF
- Drop into a Google Slides deck, one slide per screen, section per treatment
