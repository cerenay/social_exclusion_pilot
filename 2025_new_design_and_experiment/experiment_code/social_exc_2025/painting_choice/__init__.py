from otree.api import *
import random

class C(BaseConstants):
    NAME_IN_URL = 'painting_choice'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1
    NUM_PAIRS = 5
    PAINTING_CHOICES = [
        ('klee', 'Paul Klee'),
        ('kandinsky', 'Wassily Kandinsky'),
    ]
    EXPLANATION_OPTIONS = [
        'I liked the colours',
        'I liked the shapes',
        'The paintings calmed me down',
        'I identify myself with the paintings',
        'It was a random choice',
        'Other',
    ]

class Subsession(BaseSubsession):
    pass


def creating_session(subsession):
    # For each participant, independently randomize — for every pair — which
    # letter (A or B) corresponds to the Klee painting. Stored as a 5-character
    # string like "ABBAB".  This way, answering "A" for every pair does not
    # automatically place the participant into the Klee (or Kandinsky) group.
    for p in subsession.get_players():
        p.klee_letter_map = ''.join(random.choice('AB') for _ in range(C.NUM_PAIRS))
        # Initialise badge vars so the global Page.html template can safely
        # reference them on every page. oTree's templating raises
        # UndefinedVariable on missing dict keys, so each key must exist from
        # the start. Empty string is falsy and produces no badge.
        p.participant.vars.setdefault('painting_group', '')
        p.participant.vars.setdefault('task_difficulty', '')
        p.participant.vars.setdefault('treatment', '')
        p.participant.vars.setdefault('target_pair_type', '')


# ---- Adaptive treatment assignment -------------------------------------
# Prolific-safe design: participants arrive one at a time. For each arrival
# we count how many participants in this subsession have already been
# assigned each treatment and pick the one with the lowest count (ties
# broken randomly). On a single big Prolific session, this keeps cell
# sizes within +/- 1 of each other regardless of attrition, which a plain
# `random.choice` cannot guarantee for realistic sample sizes.
TREATMENTS = ('t1', 't2', 't3', 't4', 't5')


def _count_treatments(subsession, exclude=None):
    """Return {treatment: count} across already-assigned participants in
    this subsession, excluding the current participant.
    """
    counts = {t: 0 for t in TREATMENTS}
    for other in subsession.get_players():
        if exclude is not None and other is exclude:
            continue
        t = other.participant.vars.get('treatment', '')
        if t in counts:
            counts[t] += 1
    return counts


def _choose_treatment(counts):
    """Pick the treatment with the lowest count; break ties randomly."""
    min_count = min(counts.values())
    candidates = [t for t, n in counts.items() if n == min_count]
    return random.choice(candidates)


# ---- Adaptive target-pair-type assignment ------------------------------
def _count_targets(subsession, exclude=None):
    """Count existing (group, target) assignments across the subsession.

    Returns a dict keyed by (K_KK, K_KD, D_KD, D_DD).  Participants who
    have not yet left Part 1 have no target_pair_type set and are skipped.
    `exclude` lets the calling participant exclude themselves from the
    count (not strictly required since they haven't been assigned yet,
    but defensive).
    """
    counts = {'K_KK': 0, 'K_KD': 0, 'D_KD': 0, 'D_DD': 0}
    for other in subsession.get_players():
        if exclude is not None and other is exclude:
            continue
        pv = other.participant.vars
        g = pv.get('painting_group', '')
        t = pv.get('target_pair_type', '')
        if g == 'Klee' and t == 'KK':
            counts['K_KK'] += 1
        elif g == 'Klee' and t == 'KD':
            counts['K_KD'] += 1
        elif g == 'Kandinsky' and t == 'KD':
            counts['D_KD'] += 1
        elif g == 'Kandinsky' and t == 'DD':
            counts['D_DD'] += 1
    return counts


def _choose_target_pair(group, counts):
    """Return 'KK', 'KD', or 'DD' for a participant of the given group.

    Rules:
      (a) Cross-group KD balance.  If this group's KD count already exceeds
          the other group's KD count, prefer the same-group pair type to
          avoid piling more participants onto the already-oversubscribed
          side.
      (b) Within-group 2:1 ratio.  Otherwise maintain a 2:1 ratio of
          same-group to mixed-group target assignments within each group,
          which (with ~50/50 K/D) produces 1/3 KK, 1/3 KD, 1/3 DD pairs.
    """
    if group == 'Klee':
        if counts['K_KD'] > counts['D_KD']:
            return 'KK'
        if counts['K_KK'] <= 2 * counts['K_KD']:
            return 'KK'
        return 'KD'
    else:  # Kandinsky
        if counts['D_KD'] > counts['K_KD']:
            return 'DD'
        if counts['D_DD'] <= 2 * counts['D_KD']:
            return 'DD'
        return 'KD'


class Group(BaseGroup):
    pass

class Player(BasePlayer):
    painting_choice_1 = models.StringField(choices=['A', 'B'], widget=widgets.RadioSelectHorizontal, label="Pair #1")
    painting_choice_2 = models.StringField(choices=['A', 'B'], widget=widgets.RadioSelectHorizontal, label="Pair #2")
    painting_choice_3 = models.StringField(choices=['A', 'B'], widget=widgets.RadioSelectHorizontal, label="Pair #3")
    painting_choice_4 = models.StringField(choices=['A', 'B'], widget=widgets.RadioSelectHorizontal, label="Pair #4")
    painting_choice_5 = models.StringField(choices=['A', 'B'], widget=widgets.RadioSelectHorizontal, label="Pair #5")
    # 5-character string, one letter per pair, identifying which radio button
    # (A or B) is the Klee painting for this participant on that pair.
    # Populated in creating_session().
    klee_letter_map = models.StringField()
    # Stores semicolon-separated list of selected reasons (multi-select, rendered manually in template)
    explanation = models.StringField(blank=True, label="Before you continue to Part 2, can you briefly describe the reason behind your choice of the paintings?")
    explanation_other_text = models.StringField(blank=True, label="Please specify")
    consent = models.StringField(
        choices=[['accept', 'Accept and proceed'], ['decline', 'Do not proceed']],
        label='By selecting the "Accept and proceed" option, you indicate that you are 18 years of age or older, that you understand the above information and that you voluntarily agree to participate in this study.',
        widget=widgets.RadioSelect
    )
    # Stored on the Player so the full-study CSV export reads the group and
    # the preference-strictness directly, and so counting_matrix can match
    # this participant to spectator decisions of comparable strictness.
    painting_group = models.StringField(blank=True)
    painting_group_strictness = models.IntegerField(blank=True)
    # The pair-type this participant was assigned to pursue in the dictator
    # game ('KK', 'KD', or 'DD'). Mirrored from participant.vars so the CSV
    # export has it directly.
    target_pair_type = models.StringField(blank=True)
    # The treatment this participant was randomised into at the end of Part 1
    # (t1-t5). Mirrored from participant.vars so the CSV export can read it.
    treatment = models.StringField(blank=True)

    def count_klee_choices(self):
        # For each pair, the Klee painting corresponds to the letter stored at
        # that position in klee_letter_map (per-participant randomization).
        mapping = self.klee_letter_map or ''
        choices = [
            self.painting_choice_1,
            self.painting_choice_2,
            self.painting_choice_3,
            self.painting_choice_4,
            self.painting_choice_5,
        ]
        return sum(
            choice == mapping[i]
            for i, choice in enumerate(choices)
            if i < len(mapping)
        )

    def count_kandinsky_choices(self):
        return C.NUM_PAIRS - self.count_klee_choices()


class Welcome(Page):
    form_model = 'player'
    form_fields = ['consent']

class Intro(Page):
    pass

class PaintingChoice(Page):
    form_model = 'player'
    form_fields = [
        'painting_choice_1',
        'painting_choice_2',
        'painting_choice_3',
        'painting_choice_4',
        'painting_choice_5',
    ]

    @staticmethod
    def vars_for_template(player):
        # Build a list of (pair_index, klee_letter) pairs so the template can
        # display the Klee painting on either the A or B side, based on this
        # participant's randomly-assigned mapping.
        mapping = player.klee_letter_map or 'A' * C.NUM_PAIRS
        pairs = [(i + 1, mapping[i]) for i in range(C.NUM_PAIRS)]
        return dict(pairs=pairs)

    @staticmethod
    def before_next_page(player, timeout_happened):
        # Assign painting group based on majority preference, before the
        # Transition page is shown.
        num_klee = player.count_klee_choices()
        group = 'Klee' if num_klee >= 3 else 'Kandinsky'
        player.participant.vars['painting_group'] = group
        player.painting_group = group
        # Strictness of the participant's identification: 3 (weak), 4
        # (moderate), or 5 (unanimous). Used by counting_matrix to match
        # this participant to spectator decisions of comparable strictness.
        strictness = num_klee if group == 'Klee' else (C.NUM_PAIRS - num_klee)
        player.painting_group_strictness = strictness
        player.participant.vars['painting_group_strictness'] = strictness
        # End-of-Part-1 treatment assignment.  Normally adaptive across the
        # five treatments (least-populated cell wins, ties broken randomly)
        # so cell sizes stay balanced in a Prolific setup. The debug session
        # configs in settings.py set `force_treatment` to pin a specific
        # treatment for screenshot runs.
        if not player.participant.vars.get('treatment'):
            forced = player.subsession.session.config.get('force_treatment', '')
            if forced:
                player.participant.vars['treatment'] = forced
            else:
                treatment_counts = _count_treatments(
                    player.subsession, exclude=player,
                )
                player.participant.vars['treatment'] = \
                    _choose_treatment(treatment_counts)
        # Pair-type (KK/KD/DD) is no longer pre-assigned here. Pairs form
        # at the start of Part 2 using an opportunistic + target-aware rule
        # over the actually-waiting pool; the realised pair-type is stamped
        # on each Player at pair-formation time by the counting_matrix
        # PairingWaitPage. See counting_matrix/__init__.py for details.
        player.treatment = player.participant.vars['treatment']

class Transition(Page):
    @staticmethod
    def vars_for_template(player):
        # Group is already set in PaintingChoice.before_next_page.  T1 and
        # T2 (no-identity treatments) do not reveal the painting group to
        # the participant; the template branches on `show_group`.
        pv = player.participant.vars
        treatment = pv.get('treatment', '')
        return dict(
            painting_group=pv.get('painting_group', ''),
            treatment=treatment,
            show_group=treatment not in ('t1', 't2'),
        )

class Explanation(Page):
    form_model = 'player'
    form_fields = ['explanation', 'explanation_other_text']

    @staticmethod
    def vars_for_template(player):
        # Randomize all options except 'Other', which always appears last
        options = [o for o in C.EXPLANATION_OPTIONS if o != 'Other']
        random.shuffle(options)
        options.append('Other')
        return dict(options=options)


page_sequence = [Welcome, Intro, PaintingChoice, Transition, Explanation]
