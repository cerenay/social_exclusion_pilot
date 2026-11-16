from otree.api import *
import random
import itertools


doc = """
Spectator decision app.
Each spectator is randomised to one of four between-subjects conditions and
makes a single task-assignment decision:
  * t2    : no identity.  Decide between two anonymous participants.
  * t5_kk : identity.     Decide between two Klee participants.
  * t5_kd : identity.     Decide between a Klee and a Kandinsky participant.
  * t5_dd : identity.     Decide between two Kandinsky participants.
In every condition the spectator picks which participant receives the easy
version of the slider task; the other receives the hard version.
"""


class C(BaseConstants):
    NAME_IN_URL = 'spectator_task'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1
    TREATMENTS = ['t2', 't5_kk', 't5_kd', 't5_dd']


class Subsession(BaseSubsession):
    pass


def creating_session(subsession):
    """Randomise spectators across the four conditions in equal proportions
    using a cycling iterator seeded by random player order."""
    cycle = itertools.cycle(C.TREATMENTS)
    # Shuffle player order so the cycle doesn't correlate with id_in_subsession
    players = list(subsession.get_players())
    random.shuffle(players)
    for p in players:
        p.spectator_treatment = next(cycle)
        # Pre-randomise the group label shown as "A" for the mixed-group case
        # so the spectator cannot infer "A is always Klee".
        if p.spectator_treatment == 't5_kd':
            if random.random() < 0.5:
                p.participant_A_group = 'Klee'
                p.participant_B_group = 'Kandinsky'
            else:
                p.participant_A_group = 'Kandinsky'
                p.participant_B_group = 'Klee'
        elif p.spectator_treatment == 't5_kk':
            p.participant_A_group = 'Klee'
            p.participant_B_group = 'Klee'
        elif p.spectator_treatment == 't5_dd':
            p.participant_A_group = 'Kandinsky'
            p.participant_B_group = 'Kandinsky'
        else:  # t2
            p.participant_A_group = ''
            p.participant_B_group = ''


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    # Randomised at session creation.  One of C.TREATMENTS.
    spectator_treatment = models.StringField()
    # Group labels shown next to Participant A and Participant B, decided at
    # session creation.  Empty strings in the t2 condition (no information).
    participant_A_group = models.StringField(blank=True)
    participant_B_group = models.StringField(blank=True)
    # The spectator's decision.  Which of the two participants receives the
    # EASY slider task; the other receives the HARD task.
    decision_recipient = models.StringField(
        choices=[['A', 'Participant A'], ['B', 'Participant B']],
        widget=widgets.RadioSelect,
        label="Which participant should receive the easy version of the slider task?",
    )
    # Convenience field computed in before_next_page for t5_kd analysis:
    # 'Klee', 'Kandinsky', or '' (for t2).
    easy_assigned_to_group = models.StringField(blank=True)


# ---- Pages ----

class Introduction(Page):
    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            own_group = player.participant.vars.get('painting_group', ''),
        )


class SpectatorDecision(Page):
    form_model  = 'player'
    form_fields = ['decision_recipient']

    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            treatment           = player.spectator_treatment,
            is_t2               = player.spectator_treatment == 't2',
            is_t5_kk            = player.spectator_treatment == 't5_kk',
            is_t5_kd            = player.spectator_treatment == 't5_kd',
            is_t5_dd            = player.spectator_treatment == 't5_dd',
            participant_A_group = player.participant_A_group,
            participant_B_group = player.participant_B_group,
            own_group           = player.participant.vars.get('painting_group', ''),
        )

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        # Record which group ended up with the easy task.  For t2 (no info)
        # we leave this empty since neither participant has a group label.
        if player.spectator_treatment == 't2':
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
            treatment             = player.spectator_treatment,
            decision_recipient    = player.decision_recipient,
            easy_assigned_to_group = player.easy_assigned_to_group,
            participant_A_group   = player.participant_A_group,
            participant_B_group   = player.participant_B_group,
        )


page_sequence = [Introduction, SpectatorDecision, DecisionConfirmed]
