#!/usr/bin/env python3
"""
export_spectator_decisions.py
-----------------------------
Read the oTree data export from the spectator study and produce a compact
CSV (`spectator_decisions.csv`) containing only the fields the stakeholder
project needs to drive easy / hard task assignment for T2 and T5
participants.

USAGE
-----
1. Launch an oTree session of the `spectator` config and have spectators
   complete the study.
2. From the admin interface, export the data for the `spectator_task` app
   (and `painting_choice` for the spectator's own group) as CSV.
   Save it as `all_apps_wide.csv` in this folder.
3. Run:
       python3 export_spectator_decisions.py
4. Copy the resulting `spectator_decisions.csv` into the stakeholder
   project folder (e.g. `social_exc_2025/`); the stakeholder app's
   `creating_session` reads it from there.

OUTPUT SCHEMA
-------------
spectator_code              oTree participant.code of the spectator
spectator_group             'Klee' or 'Kandinsky' (from painting_choice,
                             identity condition only — blank for
                             no_identity spectators since they skip the
                             painting-choice task)
spectator_strictness        3, 4, or 5 (count of in-group painting picks;
                             higher = stronger identification; blank for
                             no_identity spectators)
spectator_treatment         one of 'identity' / 'no_identity'
                             (Nov 2026 redesign: stakeholder pairs are
                             always mixed KD, so the former t5_kk /
                             t5_dd sub-conditions are retired.)
participant_A_group         group label shown next to Participant A
                             ('Klee', 'Kandinsky', or '' for no_identity)
participant_B_group         group label shown next to Participant B
decision_recipient          'A' or 'B' (which participant got the EASY task)
easy_assigned_to_group      'Klee', 'Kandinsky', or '' (derived)
"""

import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IN_FILE  = os.path.join(HERE, "all_apps_wide.csv")
OUT_FILE = os.path.join(HERE, "spectator_decisions.csv")


# Columns we expect from the oTree wide export. If oTree renames anything
# in a future version, update these mappings. See:
#   participant.code
#   painting_choice.1.player.participant.vars  (not exported)
# so we read participant_group from a Transition-level field; oTree's wide
# export typically names fields `<app>.<round>.player.<field>`.
COLS = {
    'code'                   : 'participant.code',
    'strictness'             : 'painting_choice.1.player.painting_group_strictness',
    'spectator_treatment'    : 'spectator_task.1.player.spectator_treatment',
    'participant_A_group'    : 'spectator_task.1.player.participant_A_group',
    'participant_B_group'    : 'spectator_task.1.player.participant_B_group',
    'decision_recipient'     : 'spectator_task.1.player.decision_recipient',
    'easy_assigned_to_group' : 'spectator_task.1.player.easy_assigned_to_group',
}


def read_painting_group(row):
    """Reconstruct the spectator's own painting group from their pair-choice
    pattern. We prefer to read it from participant.vars via a dedicated
    export field; if that field is absent, fall back to recomputing from
    the five painting-choice responses and the klee_letter_map."""
    direct_field = 'painting_choice.1.player.painting_group'
    if direct_field in row and row[direct_field]:
        return row[direct_field]
    # Fallback reconstruction
    mapping = row.get('painting_choice.1.player.klee_letter_map', '') or ''
    choices = [row.get(f'painting_choice.1.player.painting_choice_{i}', '')
               for i in range(1, 6)]
    if not mapping or len(mapping) != 5:
        return ''
    klee_hits = sum(c == mapping[i] for i, c in enumerate(choices) if c)
    return 'Klee' if klee_hits >= 3 else 'Kandinsky'


def main():
    if not os.path.exists(IN_FILE):
        print(f"Input not found: {IN_FILE}", file=sys.stderr)
        print("Export the oTree data as 'all_apps_wide.csv' into this folder first.",
              file=sys.stderr)
        sys.exit(1)

    with open(IN_FILE, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    out_rows = []
    for row in rows:
        # Skip rows where the spectator didn't finish the decision stage
        if not row.get(COLS['decision_recipient']):
            continue
        out_rows.append(dict(
            spectator_code         = row[COLS['code']],
            spectator_group        = read_painting_group(row),
            spectator_strictness   = row.get(COLS['strictness'], ''),
            spectator_treatment    = row[COLS['spectator_treatment']],
            participant_A_group    = row[COLS['participant_A_group']],
            participant_B_group    = row[COLS['participant_B_group']],
            decision_recipient     = row[COLS['decision_recipient']],
            easy_assigned_to_group = row[COLS['easy_assigned_to_group']],
        ))

    with open(OUT_FILE, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['spectator_code', 'spectator_group', 'spectator_strictness',
                      'spectator_treatment',
                      'participant_A_group', 'participant_B_group',
                      'decision_recipient', 'easy_assigned_to_group']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)

    print(f"Wrote {len(out_rows)} spectator decisions to:\n  {OUT_FILE}")
    # Quick breakdown by treatment
    by_treat = {}
    for r in out_rows:
        by_treat[r['spectator_treatment']] = by_treat.get(r['spectator_treatment'], 0) + 1
    print("Breakdown by treatment:")
    for t, n in sorted(by_treat.items()):
        print(f"  {t}: {n}")


if __name__ == '__main__':
    main()
