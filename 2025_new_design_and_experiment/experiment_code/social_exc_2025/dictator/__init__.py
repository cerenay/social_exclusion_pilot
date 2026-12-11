from otree.api import *
import random
import time


doc = """
Dictator Game - Strategy Method Version
Participants make allocation decisions across 3 rounds. Rounds 2 and 3 each
have two scenarios. All decisions are made up-front using the strategy method.
One round (and for rounds 2 & 3 one scenario) is randomly selected for payment.
"""


class C(BaseConstants):
    NAME_IN_URL = 'dictator_strategy'
    PLAYERS_PER_GROUP = 2
    NUM_ROUNDS = 1
    ENDOWMENT = cu(20)
    ROUNDS = 3  # we have Round 1, Round 2 (x2 scenarios), Round 3 (x2 scenarios)


class Subsession(BaseSubsession):
    pass


def _count_formed_pairs_by_cell(subsession):
    """Count (treatment, pair_type) cells across groups that have actually
    been formed by GBAT. Pre-existing placeholder groups (that oTree
    creates at session start when PLAYERS_PER_GROUP is a concrete number)
    are NOT counted — they would otherwise look like fully-paired cells
    and block the real pairing from running.
    """
    counts = {(t, pt): 0 for t in TREATMENTS for pt in PAIR_TYPES}
    for grp in subsession.get_groups():
        if not grp.field_maybe_none('is_paired'):
            continue
        players = list(grp.get_players())
        if len(players) < 2:
            continue
        trt = players[0].participant.vars.get('treatment', '')
        pt = _pair_type_of(players[0], players[1])
        if trt in TREATMENTS and pt in PAIR_TYPES:
            counts[(trt, pt)] += 1
    return counts


class Group(BaseGroup):
    selected_round = models.IntegerField()
    # Only meaningful for selected_round == 2 or 3; otherwise defaulted to 1.
    selected_scenario = models.IntegerField()
    treatment = models.StringField()  # for potential use later
    # Strategy method: both participants complete every offer page; one is
    # randomly designated as the realised allocator at payoff time. Until
    # set_payoffs runs, this is unset and Player.role() returns "".
    allocator_id = models.IntegerField()
    # Marker set by GroupingWaitPage.after_all_players_arrive, indicating
    # this group was actually formed by the opportunistic pairing method.
    # Pre-existing placeholder groups (created by oTree at session start)
    # have is_paired=False and are excluded from the pair-type count.
    is_paired = models.BooleanField(default=False)
    # True if this group contains only one real participant (no partner was
    # available within the Prolific wait timeout). In that case the lone
    # participant is treated as the allocator; there is no recipient and
    # the participant's own kept amount is their Part 3 payoff.
    is_solo = models.BooleanField(default=False)

    def set_payoffs(self):
        players = self.get_players()

        if self.is_solo or len(players) < 2:
            # Solo participant: no partner was available within the wait
            # timeout. The lone participant is treated as the allocator;
            # their kept amount in the randomly selected round is their
            # Part 3 payoff. There is no recipient.
            self.is_solo = True
            self.allocator_id = players[0].id_in_group
            allocator = players[0]
            recipient = None
        else:
            # Normal pair: randomly designate one as allocator.
            self.allocator_id = random.choice([1, 2])
            allocator = next(p for p in players if p.id_in_group == self.allocator_id)
            recipient = next(p for p in players if p.id_in_group != self.allocator_id)

        # Randomly pick which round determines payoffs. Rounds 2 and 3
        # are treatment-conditional, so only the rounds the allocator
        # actually played are eligible for selection.  (Nov 2026 coauthor
        # review: Round 2 absent in T1/T2, Round 3 absent in T3.)
        allocator_treatment = allocator.participant.vars.get('treatment', '')
        eligible_rounds = [1]
        if allocator_treatment in ('t3', 't4', 't5'):
            eligible_rounds.append(2)
        if allocator_treatment in ('t1', 't2', 't4', 't5'):
            eligible_rounds.append(3)
        self.selected_round = random.choice(eligible_rounds)

        # Rounds 2 and 3 have two scenarios each; round 1 has a single decision.
        if self.selected_round == 1:
            self.selected_scenario = 1
            kept = allocator.choice_round_1a
            sent = allocator.choice_round_1b
        else:
            self.selected_scenario = random.randint(1, 2)
            kept = getattr(
                allocator,
                f'choice_round_{self.selected_round}_{self.selected_scenario}a',
            )
            sent = getattr(
                allocator,
                f'choice_round_{self.selected_round}_{self.selected_scenario}b',
            )

        allocator.payoff = kept
        if recipient is not None:
            recipient.payoff = sent


class Player(BasePlayer):
    # One field per round
    choice_round_1a = models.CurrencyField(min=0, max=C.ENDOWMENT, label="You")
    choice_round_1b = models.CurrencyField(min=0, max=C.ENDOWMENT, label="Other participant")
    choice_round_2_1a = models.CurrencyField(min=0, max=C.ENDOWMENT, label="You")
    choice_round_2_1b = models.CurrencyField(min=0, max=C.ENDOWMENT, label="Other participant")
    choice_round_2_2a = models.CurrencyField(min=0, max=C.ENDOWMENT, label="You")
    choice_round_2_2b = models.CurrencyField(min=0, max=C.ENDOWMENT, label="Other participant")
    choice_round_3_1a = models.CurrencyField(min=0, max=C.ENDOWMENT, label="You")
    choice_round_3_1b = models.CurrencyField(min=0, max=C.ENDOWMENT, label="Other participant")
    choice_round_3_2a = models.CurrencyField(min=0, max=C.ENDOWMENT, label="You")
    choice_round_3_2b = models.CurrencyField(min=0, max=C.ENDOWMENT, label="Other participant")
    #choice_round_4 = models.CurrencyField(min=0, max=C.ENDOWMENT, label="If the recipient is from your group and did easy / hard task")
    #choice_round_5 = models.CurrencyField(min=0, max=C.ENDOWMENT, label="If the recipient is from the other group and did easy / hard task")

    # Roles are assigned only at payoff time (strategy method). Until then both
    # participants behave identically, so role() returns "". oTree 5.11.x calls
    # this method with parens, so it must remain a method on Player.
    def role(self):
        allocator_id = self.group.field_maybe_none('allocator_id')
        if allocator_id is None:
            return ""
        return "allocator" if self.id_in_group == allocator_id else "recipient"


# ---- Prolific-safe pairing ----------------------------------------------
# Seconds a lone participant can wait on the GroupingWaitPage before we give
# up looking for an on-target partner and either pair them with any waiting
# participant (if one is present) or form a size-1 solo group.
SOLO_TIMEOUT_SECONDS = 60


def _needed_partner_group(own_group, target_pair_type):
    """Which painting group does this participant's target pair-type require
    as a partner?  Empty string if the target isn't set yet.
    """
    if target_pair_type == 'KK':
        return 'Klee'
    if target_pair_type == 'DD':
        return 'Kandinsky'
    if target_pair_type == 'KD':
        # Mixed pair: partner's group is the opposite of own group.
        return 'Kandinsky' if own_group == 'Klee' else 'Klee'
    return ''


def _try_target_match(waiting_players):
    """Scan the waiting pool for two participants whose target pair-types
    and painting groups are mutually compatible. Return the pair if found,
    otherwise None.

    Two waiting players p1 and p2 match when
       p1.needed_partner_group == p2.group AND
       p2.needed_partner_group == p1.group
    i.e. both players agree on the pair-type they want.
    """
    n = len(waiting_players)
    for i in range(n):
        p1 = waiting_players[i]
        pv1 = p1.participant.vars
        g1, t1 = pv1.get('painting_group', ''), pv1.get('target_pair_type', '')
        n1 = _needed_partner_group(g1, t1)
        if not n1:
            continue
        for j in range(i + 1, n):
            p2 = waiting_players[j]
            pv2 = p2.participant.vars
            g2, t2 = pv2.get('painting_group', ''), pv2.get('target_pair_type', '')
            n2 = _needed_partner_group(g2, t2)
            if not n2:
                continue
            if n1 == g2 and n2 == g1:
                return [p1, p2]
    return None


# Pairing rules for the dictator Part 3:
#
#   1. Only consider pairs sharing the same `treatment` (set in Part 1).
#   2. Among same-treatment pairs that can be formed from the current
#      pool, prefer the pair whose resulting (treatment, pair_type) cell
#      is still under the per-treatment target
#      (session.config['pairs_per_treatment']). Ties broken by current
#      cell count (least-filled first).
#   3. If every possible pair in the pool would exceed its cell's target,
#      wait — the next arrival may unblock things.
#   4. Solo-fallback: if any waiter has been waiting more than
#      SOLO_TIMEOUT_SECONDS, pair them with any same-treatment waiter
#      regardless of target, or make them solo if no same-treatment
#      waiter is present.
#
# `group_by_arrival_time_method` must live at module scope for oTree 5
# to find it (see Subsession.get_user_defined_target).

PAIR_TYPES = ('KK', 'KD', 'DD')
TREATMENTS = ('t1', 't2', 't3', 't4', 't5')


def _pair_type_of(p1, p2):
    g1 = p1.participant.vars.get('painting_group', '')
    g2 = p2.participant.vars.get('painting_group', '')
    if not g1 or not g2:
        return None
    if g1 == 'Klee' and g2 == 'Klee':
        return 'KK'
    if g1 == 'Kandinsky' and g2 == 'Kandinsky':
        return 'DD'
    return 'KD'


def _get_pair_targets(subsession):
    return subsession.session.config.get(
        'pairs_per_treatment', {'KK': 5, 'KD': 5, 'DD': 5}
    )


def group_by_arrival_time_method(subsession, waiting_players):
    """Opportunistic within-treatment pairing, mixed-group only.

    (Nov 2026 coauthor review: all pairs must be one Klee + one
    Kandinsky — the identity-asymmetric KD pair is the only design we
    collect. Same-group pairs are never formed.)

    Rules:
      1. Both pair members must share the same treatment.
      2. Both pair members must come from different painting groups
         (one Klee + one Kandinsky — a KD pair).
      3. Pair opportunistically whenever a valid KD cross-group pair can
         be formed, until the per-treatment target
         (session.config['pairs_per_treatment']['KD']) is met for that
         treatment. Once the target is reached, any additional waiters go
         solo after the SOLO_TIMEOUT_SECONDS fallback.
      4. If a waiter sits for more than SOLO_TIMEOUT_SECONDS without a
         compatible cross-group partner, they go solo.
    """
    now = time.time()
    for p in waiting_players:
        if not p.participant.vars.get('dictator_wait_start'):
            p.participant.vars['dictator_wait_start'] = now

    targets = _get_pair_targets(subsession)
    counts = _count_formed_pairs_by_cell(subsession)

    # Find a same-treatment, cross-group pair whose KD target is unmet.
    best, best_score = None, None
    for i, p1 in enumerate(waiting_players):
        t1 = p1.participant.vars.get('treatment', '')
        if t1 not in TREATMENTS:
            continue
        for p2 in waiting_players[i + 1:]:
            t2 = p2.participant.vars.get('treatment', '')
            if t2 != t1:
                continue
            pt = _pair_type_of(p1, p2)
            # Mixed-group only: skip same-group (KK, DD) candidates.
            if pt != 'KD':
                continue
            current = counts.get((t1, 'KD'), 0)
            target  = int(targets.get('KD', 0))
            if current >= target:
                continue
            score = current
            if best_score is None or score < best_score:
                best, best_score = (p1, p2), score

    if best:
        for p in best:
            p.participant.vars.pop('dictator_wait_start', None)
        return list(best)

    # Timeout fallback: lone waiter goes solo (no same-group pairing).
    if waiting_players:
        longest = max(
            waiting_players,
            key=lambda p: now - p.participant.vars.get('dictator_wait_start', now),
        )
        waited = now - longest.participant.vars.get('dictator_wait_start', now)
        if waited >= SOLO_TIMEOUT_SECONDS:
            longest.participant.vars.pop('dictator_wait_start', None)
            return [longest]

    return None  # keep waiting


# PAGES
class GroupingWaitPage(WaitPage):
    """Wait page at the start of Part 3.

    The actual pairing logic lives in the module-level
    `group_by_arrival_time_method` function above (see the comment there
    for why it has to be at module scope rather than on this class).
    """
    group_by_arrival_time = True
    body_text = "Waiting for another participant to arrive…"

    @staticmethod
    def after_all_players_arrive(group):
        # Stamp the newly-formed group so _count_formed_pairs_by_cell can
        # tell it apart from oTree's pre-existing placeholder groups.
        # Solo-fallback groups are marked too; the recorded pair-type is
        # empty for them and they therefore don't count toward any target.
        group.is_paired = True


class Introduction(Page):
    @staticmethod
    def is_displayed(player):
        return player.round_number == 1

    @staticmethod
    def vars_for_template(player):
        # Treatment is read so the template can suppress the
        # "independent participant does not take part in this part" line
        # for T1/T3/T4 (treatments without a spectator).
        return dict(
            treatment=player.participant.vars.get('treatment', ''),
        )


class Offer(Page):
    pass




def _allocation_error(values, scenarios):
    """Return an error string if any scenario's (kept + sent) != ENDOWMENT.

    `scenarios` is a list of (label, kept_field, sent_field) tuples.
    """
    endowment = int(C.ENDOWMENT)
    bad = []
    for label, a_field, b_field in scenarios:
        a = values.get(a_field) or 0
        b = values.get(b_field) or 0
        if int(a) + int(b) != endowment:
            bad.append(f"{label} (you {int(a)} + other {int(b)} = {int(a) + int(b)})")
    if bad:
        return (
            f"Your allocation must total exactly {endowment} EMU in each scenario. "
            f"Please fix: {'; '.join(bad)}."
        )
    return None


class offer_1(Page):
    form_model = 'player'
    form_fields = ['choice_round_1a', 'choice_round_1b']

    @staticmethod
    def vars_for_template(player):
        return dict(endowment=int(C.ENDOWMENT))

    @staticmethod
    def error_message(player, values):
        return _allocation_error(
            values,
            [("Round 1", 'choice_round_1a', 'choice_round_1b')],
        )


class offer_2(Page):
    """Round 2: in-group vs. out-group scenarios.

    Only shown in treatments with identity (T3, T4, T5). T1 and T2 skip
    this page because they have no painting-group reveal.
    """
    form_model = 'player'
    form_fields = ['choice_round_2_1a', 'choice_round_2_1b',
                   'choice_round_2_2a', 'choice_round_2_2b']

    @staticmethod
    def is_displayed(player):
        return player.participant.vars.get('treatment', '') in ('t3', 't4', 't5')

    @staticmethod
    def vars_for_template(player):
        own_group   = player.participant.vars.get('painting_group', '')
        other_group = 'Kandinsky' if own_group == 'Klee' else 'Klee'
        own_color   = 'green' if own_group == 'Klee' else 'red'
        other_color = 'green' if other_group == 'Klee' else 'red'
        return dict(
            endowment   = int(C.ENDOWMENT),
            own_group   = own_group,
            other_group = other_group,
            own_color   = own_color,
            other_color = other_color,
        )

    @staticmethod
    def error_message(player, values):
        return _allocation_error(
            values,
            [
                ("Scenario 1 (in-group)",  'choice_round_2_1a', 'choice_round_2_1b'),
                ("Scenario 2 (out-group)", 'choice_round_2_2a', 'choice_round_2_2b'),
            ],
        )


class offer_3(Page):
    """Round 3: easy-task vs. hard-task recipient scenarios.

    Only shown in treatments with exclusion (T1, T2, T4, T5). T3 skips
    this page because it has no easy/hard distinction.
    """
    form_model = 'player'
    form_fields = ['choice_round_3_1a', 'choice_round_3_1b',
                   'choice_round_3_2a', 'choice_round_3_2b']

    @staticmethod
    def is_displayed(player):
        return player.participant.vars.get('treatment', '') in ('t1', 't2', 't4', 't5')

    @staticmethod
    def vars_for_template(player):
        return dict(endowment=int(C.ENDOWMENT))

    @staticmethod
    def error_message(player, values):
        return _allocation_error(
            values,
            [
                ("Scenario 1 (easy task)", 'choice_round_3_1a', 'choice_round_3_1b'),
                ("Scenario 2 (hard task)", 'choice_round_3_2a', 'choice_round_3_2b'),
            ],
        )



class WaitForAll(WaitPage):
    @staticmethod
    def after_all_players_arrive(group):
        # oTree calls this with the group as the argument; delegate to the
        # Group method so `self.get_player_by_role(...)` is called on a Group,
        # not on the WaitPage instance.
        group.set_payoffs()


# Layout of every scenario in the strategy-method matrix.
# (round_num, scenario_num, context_label, kept_field, sent_field)
SCENARIO_ROWS = [
    (1, None, "—",                                'choice_round_1a',   'choice_round_1b'),
    (2, 1,    "From your painting group",         'choice_round_2_1a', 'choice_round_2_1b'),
    (2, 2,    "From the other painting group",    'choice_round_2_2a', 'choice_round_2_2b'),
    (3, 1,    "Performed the easy slider task",   'choice_round_3_1a', 'choice_round_3_1b'),
    (3, 2,    "Performed the hard slider task",   'choice_round_3_2a', 'choice_round_3_2b'),
]


# Human-readable scenario descriptions used on the Results and totPayoffs
# pages. The sentences are built around these phrases, so they're worded
# so the full sentence reads naturally; e.g.
#   "a scenario in which <PHRASE>."
SCENARIO_TEXT = {
    2: {
        1: "the other participant was from your own painting group",
        2: "the other participant was from the other painting group",
    },
    3: {
        1: "the other participant had previously completed the easy slider task",
        2: "the other participant had previously completed the hard slider task",
    },
}


def _get_choice(allocator, selected_round, selected_scenario):
    """Return (kept, sent) for the selected round/scenario."""
    if selected_round == 1:
        return allocator.choice_round_1a, allocator.choice_round_1b
    kept = getattr(allocator, f'choice_round_{selected_round}_{selected_scenario}a')
    sent = getattr(allocator, f'choice_round_{selected_round}_{selected_scenario}b')
    return kept, sent


def _build_decision_matrix(participant_player, selected_round, selected_scenario):
    """Build the participant's own 5-row decision matrix for the Results page."""
    rows = []
    for r, s, context, kept_field, sent_field in SCENARIO_ROWS:
        is_selected = (
            r == selected_round
            and (s == selected_scenario or (r == 1 and s is None))
        )
        rows.append(dict(
            round_num=r,
            scenario_label=str(s) if s is not None else "—",
            context=context,
            kept=int(getattr(participant_player, kept_field)),
            sent=int(getattr(participant_player, sent_field)),
            is_selected=is_selected,
        ))
    return rows


class Results(Page):
    @staticmethod
    def vars_for_template(player):
        group = player.group
        is_solo = bool(group.field_maybe_none('is_solo'))

        # Look up the realised allocator by id (set in set_payoffs).
        allocator = next(
            p for p in group.get_players()
            if p.id_in_group == group.allocator_id
        )
        selected_round = group.selected_round
        selected_scenario = group.selected_scenario

        kept, sent = _get_choice(allocator, selected_round, selected_scenario)

        scenario_desc = None
        if selected_round in SCENARIO_TEXT:
            scenario_desc = SCENARIO_TEXT[selected_round].get(selected_scenario)

        # Each participant sees their own decision matrix.
        decision_matrix = _build_decision_matrix(
            player, selected_round, selected_scenario,
        )

        # ---- Match-summary line at the top ----
        # Group reveal only for identity treatments (T3, T4, T5).
        # Task-version reveal only for exclusion treatments (T1, T2, T4, T5);
        # T3 has no easy/hard distinction so the task phrase is omitted.
        own_pv = player.participant.vars
        own_treatment = own_pv.get('treatment', '')
        show_match_group = own_treatment in ('t3', 't4', 't5')
        show_match_task  = own_treatment in ('t1', 't2', 't4', 't5')

        match_summary = ''
        if is_solo:
            match_summary = (
                'No other participant was available to be paired with you '
                'for Part 3.'
            )
        else:
            others = [p for p in group.get_players() if p is not player]
            if others:
                match = others[0]
                match_pv = match.participant.vars
                match_group = match_pv.get('painting_group', '')
                match_task  = match_pv.get('task_difficulty', '')
                have_group = bool(show_match_group and match_group)
                have_task  = bool(show_match_task and match_task)
                if have_group and have_task:
                    match_summary = (
                        f'Your match in this part of the study was from the '
                        f'<strong>{match_group}</strong> group and completed the '
                        f'<strong>{match_task}</strong> version of the slider task.'
                    )
                elif have_group:
                    match_summary = (
                        f'Your match in this part of the study was from the '
                        f'<strong>{match_group}</strong> group.'
                    )
                elif have_task:
                    match_summary = (
                        f'Your match in this part of the study completed the '
                        f'<strong>{match_task}</strong> version of the slider task.'
                    )

        return dict(
            selected_round=selected_round,
            selected_scenario=selected_scenario,
            scenario_desc=scenario_desc,
            sent=sent,
            kept=kept,
            role=player.role(),
            my_payoff=player.payoff,
            decision_matrix=decision_matrix,
            match_summary=match_summary,
            is_solo=is_solo,
        )


ROLE_LABEL = {
    'allocator': 'the allocator',
    'recipient': 'the recipient',
    '':          'unassigned',
}


class totPayoffs(Page):
    @staticmethod
    def vars_for_template(player):
        # ---- Payoff bookkeeping ----------------------------------------
        part1_payoff = 0
        part2_payoff = 10  # EMU — adjust as needed
        part3_payoff = int(player.payoff)
        total_payoff = part1_payoff + part2_payoff + part3_payoff

        exchange_rate = 10  # 10 EMU = £1
        earnings_gbp = total_payoff / exchange_rate

        payoff_rows = [
            ("Part 1 (painting choice)",      int(part1_payoff)),
            ("Part 2 (slider task)",          int(part2_payoff)),
            ("Part 3 (allocation decision)",  int(part3_payoff)),
        ]

        # ---- Full-study summary matrix (participant-facing) ------------
        pv = player.participant.vars

        # Part 1
        painting_group = pv.get('painting_group', '')

        # Part 2 — only what the participant themselves experienced
        task_difficulty = pv.get('task_difficulty', '')
        treatment       = pv.get('treatment', '')
        correct_zeros   = int(pv.get('correct_zeros') or 0)
        total_attempts  = int(pv.get('total_attempts') or 0)

        # Part 3
        group = player.group
        is_solo = bool(group.field_maybe_none('is_solo'))
        selected_round    = group.selected_round
        selected_scenario = group.selected_scenario
        allocator = next(
            p for p in group.get_players() if p.id_in_group == group.allocator_id
        )
        kept, sent = _get_choice(allocator, selected_round, selected_scenario)
        role       = player.role()
        role_label = ROLE_LABEL.get(role, 'unassigned')
        scenario_desc = None
        if selected_round in SCENARIO_TEXT:
            scenario_desc = SCENARIO_TEXT[selected_round].get(selected_scenario)

        # Part 1 line hides the group reveal for no-identity treatments
        # (T1 and T2) so the summary mirrors what the participant saw.
        if treatment in ('t1', 't2'):
            part1_lines = ['You completed the painting-preference task.']
        else:
            part1_lines = [
                f'You were assigned to the <strong>{painting_group or "—"}</strong> group.',
            ]

        summary_rows = [
            dict(
                part    = 'Part 1',
                heading = 'Painting choice',
                lines   = part1_lines,
            ),
            dict(
                part    = 'Part 2',
                heading = 'Slider task',
                lines   = _part2_lines(
                    treatment, task_difficulty, correct_zeros, total_attempts,
                ),
            ),
            dict(
                part    = 'Part 3',
                heading = 'Allocation decision',
                lines   = _part3_lines(
                    role, role_label, selected_round,
                    scenario_desc, kept, sent, part3_payoff, is_solo,
                ),
            ),
        ]

        return dict(
            payoff_rows   = payoff_rows,
            total_payoff  = total_payoff,
            exchange_rate = exchange_rate,
            earnings_gbp  = f"{earnings_gbp:.2f}",
            summary_rows  = summary_rows,
        )


def _part2_lines(treatment, task_difficulty, correct_zeros, total_attempts):
    """Build participant-facing Part 2 summary bullets.

    No treatment labels, no 'assignment mechanism' wording — only what the
    participant themselves experienced.
    """
    lines = []
    if treatment == 't3':
        # T3 participants never saw an easy / hard framing.
        lines.append('You completed the slider task.')
    elif task_difficulty:
        lines.append(
            f'You completed the <strong>{task_difficulty}</strong> version '
            f'of the slider task.'
        )
    else:
        lines.append('You completed the slider task.')
    lines.append(
        f'You placed <strong>{correct_zeros} of 5</strong> sliders within '
        f'their valid ranges, with a total of <strong>{total_attempts}</strong> '
        f'attempts across all five sliders.'
    )
    return lines


def _part3_lines(role, role_label, selected_round, scenario_desc,
                 kept, sent, part3_payoff, is_solo=False):
    """Build participant-facing Part 3 summary bullets.

    Currency amounts are cast to int so oTree's "N points" default
    stringification doesn't collide with the manual "EMU" suffix.
    """
    kept_i   = int(kept)
    sent_i   = int(sent)
    payoff_i = int(part3_payoff)

    lines = []
    if is_solo:
        lines.append(
            'No other participant was available to be paired with you during '
            'the allocation task, so you completed Part 3 on your own. Your '
            'own choices determined your Part 3 payoff.'
        )
    else:
        lines.append(f'You were <strong>{role_label}</strong> in the allocation task.')

    if selected_round == 1:
        lines.append(
            'The round randomly selected for payment was <strong>Round 1</strong> '
            '(the baseline allocation).'
        )
    elif scenario_desc:
        lines.append(
            f'The round and scenario randomly selected for payment was '
            f'<strong>Round {selected_round}</strong>, in which '
            f'{scenario_desc}.'
        )
    else:
        lines.append(
            f'The round randomly selected for payment was '
            f'<strong>Round {selected_round}</strong>.'
        )

    if is_solo:
        lines.append(
            f'In that scenario you kept <strong>{kept_i} EMU</strong> for '
            f'yourself. The <strong>{sent_i} EMU</strong> you would have '
            f'allocated to another participant was not transferred because no '
            f'partner was available.'
        )
    elif role == 'allocator':
        lines.append(
            f'In that scenario you kept <strong>{kept_i} EMU</strong> for '
            f'yourself and allocated <strong>{sent_i} EMU</strong> to the '
            f'other participant.'
        )
    else:
        lines.append(
            f'In that scenario the other participant kept '
            f'<strong>{kept_i} EMU</strong> for themselves and allocated '
            f'<strong>{sent_i} EMU</strong> to you.'
        )
    lines.append(f'Your Part 3 payoff: <strong>{payoff_i} EMU</strong>.')
    return lines


page_sequence = [
    GroupingWaitPage,
    Introduction,
    Offer,
    offer_1,
    offer_2,
    offer_3,
    WaitForAll,
    Results,
    totPayoffs,
]

