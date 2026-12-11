from otree.api import *
import random
import itertools


doc = """
Spectator decision app.

Since the stakeholder study (Nov 2026 redesign) only ever forms mixed
Klee + Kandinsky (KD) pairs, the spectator study collapses to two
between-subjects conditions:

  * no_identity (feeds stakeholder-T2): the spectator decides between
    two anonymous stakeholders (labelled "A" and "B").  No painting-group
    identity is created or revealed to the spectator.  This condition
    runs in a session config that EXCLUDES painting_choice from the app
    sequence.

  * identity (feeds stakeholder-T5): the spectator goes through the
    painting-choice task themselves (so they are themselves in a
    Klee / Kandinsky group, same manipulation as the stakeholders),
    and decides between a Klee and a Kandinsky stakeholder with the
    group labels revealed.

In both conditions the spectator picks which of the two participants
receives the easy version of the slider task; the other receives the
hard version.
"""


class C(BaseConstants):
    NAME_IN_URL = 'spectator_task'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1
    TREATMENTS = ['no_identity', 'identity']


class Subsession(BaseSubsession):
    pass


def creating_session(subsession):
    """Set the spectator's between-subjects condition from session config.

    Session configs now dedicate one session per condition (set via
    `force_treatment` in settings.py) so we honour that directly; the
    legacy mixed-condition randomisation path is retained as a fallback.
    """
    forced = subsession.session.config.get('force_treatment', '')
    cycle = itertools.cycle(C.TREATMENTS)
    players = list(subsession.get_players())
    random.shuffle(players)
    for p in players:
        if forced in C.TREATMENTS:
            p.spectator_treatment = forced
        else:
            p.spectator_treatment = next(cycle)

        # Pre-randomise which side "A" sits on for the identity condition
        # so the spectator can't infer "A is always Klee". No-identity
        # spectators get blank labels.
        if p.spectator_treatment == 'identity':
            if random.random() < 0.5:
                p.participant_A_group = 'Klee'
                p.participant_B_group = 'Kandinsky'
            else:
                p.participant_A_group = 'Kandinsky'
                p.participant_B_group = 'Klee'
        else:  # no_identity
            p.participant_A_group = ''
            p.participant_B_group = ''


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    # One of C.TREATMENTS. Set in creating_session() from session config.
    spectator_treatment = models.StringField()
    # Group labels shown next to Participant A and Participant B, decided at
    # session creation. Empty strings in the no-identity condition.
    participant_A_group = models.StringField(blank=True)
    participant_B_group = models.StringField(blank=True)
    # The spectator's decision: which participant receives the EASY task.
    # The other receives the HARD task.
    decision_recipient = models.StringField(
        choices=[['A', 'Participant A'], ['B', 'Participant B']],
        widget=widgets.RadioSelect,
        label="Which participant should receive the easy version of the slider task?",
    )
    # Convenience column for the identity-condition analysis: 'Klee',
    # 'Kandinsky', or '' (no-identity).
    easy_assigned_to_group = models.StringField(blank=True)


# ---- Pages ----

class Introduction(Page):
    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            treatment  = player.spectator_treatment,
            own_group  = player.participant.vars.get('painting_group', ''),
            is_identity    = player.spectator_treatment == 'identity',
            is_no_identity = player.spectator_treatment == 'no_identity',
        )


class SpectatorDecision(Page):
    form_model  = 'player'
    form_fields = ['decision_recipient']

    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            treatment           = player.spectator_treatment,
            is_identity         = player.spectator_treatment == 'identity',
            is_no_identity      = player.spectator_treatment == 'no_identity',
            participant_A_group = player.participant_A_group,
            participant_B_group = player.participant_B_group,
            own_group           = player.participant.vars.get('painting_group', ''),
        )

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        # Record which group ended up with the easy task. For the
        # no-identity condition this stays blank since neither participant
        # has a group label.
        if player.spectator_treatment == 'no_identity':
            player.easy_assigned_to_group = ''
        else:
            if player.decision_recipient == 'A':
                player.easy_assigned_to_group = player.participant_A_group
            else:
                player.easy_assigned_to_group = player.participant_B_group


class DecisionConfirmed(Page):
    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            treatment              = player.spectator_treatment,
            is_identity            = player.spectator_treatment == 'identity',
            is_no_identity         = player.spectator_treatment == 'no_identity',
            decision_recipient     = player.decision_recipient,
            easy_assigned_to_group = player.easy_assigned_to_group,
            participant_A_group    = player.participant_A_group,
            participant_B_group    = player.participant_B_group,
        )


page_sequence = [Introduction, SpectatorDecision, DecisionConfirmed]
