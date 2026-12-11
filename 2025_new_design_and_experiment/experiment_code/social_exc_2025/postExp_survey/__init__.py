from otree.api import *
import random

doc = """
Your app description
"""


class C(BaseConstants):
    NAME_IN_URL = 'quest'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1
    FAMILIAR_CHOICES = ['Very unfamiliar', 'Unfamiliar', 'Neither unfamiliar nor familiar', 'Familiar', 'Very familiar']
    AGREE_CHOICES = ['Strongly disagree', 'Disagree', 'Neither disagree nor agree', 'Agree', 'Strongly agree']
    EMOTION_CHOICES = ['Not at all', 'To some extent', 'Moderately', 'Very much', 'Extremely']

class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    question_1 = models.StringField(
        choices=['Klee', 'Kandinsky'],
        widget=widgets.RadioSelect,
        label="Which painting group were you assigned to in Part 1 of the study?")
    question_2a = models.StringField(
        choices=C.FAMILIAR_CHOICES,
        widget=widgets.RadioSelectHorizontal,
        label="Klee")
    question_2b = models.StringField(
        choices=C.FAMILIAR_CHOICES,
        widget=widgets.RadioSelectHorizontal,
        label="Kandinsky")

    question_3 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                                    label="I felt attached to my own group throughout the study.")
    question_4 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                                    label="I felt left out because of my group.")
    question_5 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                                    label="I felt that my group was devalued during this interaction.")
    question_6 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                                    label="I felt valued by the independent participant or system that assigned the task.")
    question_7 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                                    label="The independent participant assigning the task favoured their own group.")
    question_8 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                                    label="I was given this task because of my group.")
    question_9 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                                    label="The decision regarding my task was unfair.")
    question_10 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                                     label="The task I was assigned was easy.")


    question_11_upset = models.StringField(choices=C.EMOTION_CHOICES, label="Upset", widget=widgets.RadioSelectHorizontal)
    question_11_angry = models.StringField(choices=C.EMOTION_CHOICES, label="Angry", widget=widgets.RadioSelectHorizontal)
    question_11_sad = models.StringField(choices=C.EMOTION_CHOICES, label="Sad", widget=widgets.RadioSelectHorizontal)
    question_11_anxious = models.StringField(choices=C.EMOTION_CHOICES, label="Anxious", widget=widgets.RadioSelectHorizontal)
    question_11_frustrated = models.StringField(choices=C.EMOTION_CHOICES, label="Frustrated", widget=widgets.RadioSelectHorizontal)
    question_11_discouraged = models.StringField(choices=C.EMOTION_CHOICES, label="Discouraged", widget=widgets.RadioSelectHorizontal)

    # Strategy-method questions. Wording updated per Armando (Nov 2026):
    # "equally between us" -> "more equally between us", since in practice
    # people allocate "more equally" within-group rather than literally 50/50.
    question_12 = models.StringField(
        choices=['Try to allocate money more equally between us', 'Try to allocate more money to myself',
                 'Try to allocate more money to the other participant', 'Randomly', 'Other - Please specify:'],
        widget=widgets.RadioSelect,
        label="In Part 3 when you were asked to allocate money between yourself and another participant, how would you describe the strategy you used?")
    question_12_other = models.StringField(blank=True, label="")
    question_13 = models.StringField(
        choices=['Yes', 'No'],
        widget=widgets.RadioSelect,
        label="In Part 3, when you were asked to allocate money between yourself and another participant, did it affect your decision in any way which group the other participant came from?")
    question_14a = models.StringField(
        choices=['Try to allocate money more equally between us', 'Try to allocate more money to myself',
                 'Try to allocate more money to the other participant', 'Randomly', 'Other - Please specify:'],
        widget=widgets.RadioSelect,
        label="In Part 3 when you were asked to allocate money between yourself and a participant from <strong>your own</strong> group, how would you describe the strategy you used?")
    question_14a_other = models.StringField(blank=True, label="")
    question_14b = models.StringField(
        choices=['Try to allocate money more equally between us', 'Try to allocate more money to myself',
                 'Try to allocate more money to the other participant', 'Randomly', 'Other - Please specify:'],
        widget=widgets.RadioSelect,
        label="In Part 3 when you were asked to allocate money between yourself and a participant from <strong>the other</strong> group, how would you describe the strategy you used?")
    question_14b_other = models.StringField(blank=True, label="")
    question_15 = models.StringField(
        choices=['Yes', 'No'],
        widget=widgets.RadioSelect,
        label="In Part 3, when you were asked to allocate money between yourself and another participant, did it affect your decision in any way which task the other participant performed?")
    question_16a = models.StringField(
        choices=['Try to allocate money more equally between us', 'Try to allocate more money to myself',
                 'Try to allocate more money to the other participant', 'Randomly', 'Other - Please specify:'],
        widget=widgets.RadioSelect,
        label="In Part 3 when you were asked to allocate money between yourself and a participant who performed the <strong>easy</strong> task, how would you describe the strategy you used?")
    question_16a_other = models.StringField(blank=True, label="")
    question_16b = models.StringField(
        choices=['Try to allocate money more equally between us', 'Try to allocate more money to myself',
                 'Try to allocate more money to the other participant', 'Randomly', 'Other - Please specify:'],
        widget=widgets.RadioSelect,
        label="In Part 3 when you were asked to allocate money between yourself and a participant who performed the <strong>difficult</strong> task, how would you describe the strategy you used?")
    question_16b_other = models.StringField(blank=True, label="")

    # Belief-elicitation (Nov 2026 coauthor review): ask the stakeholder
    # to guess how many attempts a typical participant needed, separately
    # for the easy and the hard version. Shown on Part 2 Results page
    # along with their own trial counts.
    belief_trials_easy = models.IntegerField(
        min=0, max=1000, blank=True,
        label="How many attempts do you think a typical participant needed to complete the <strong>easy</strong> version?")
    belief_trials_hard = models.IntegerField(
        min=0, max=1000, blank=True,
        label="How many attempts do you think a typical participant needed to complete the <strong>hard</strong> version?")

    age = models.IntegerField(label='What is your age?', min=18, max=99)
    gender = models.StringField(
        choices=[['Male', 'Male'], ['Female', 'Female'],
                 ['Other', 'Other'],
                 ['Prefer not to say', 'Prefer not to say']],
        label='What is your gender?',
        widget=widgets.RadioSelect,
    )
    # UK education levels (we're launching the study on Prolific UK).
    education = models.StringField(
        choices=[
            ['No qualifications', 'No formal qualifications'],
            ['GCSEs', 'GCSEs / O-levels'],
            ['A-levels', 'A-levels / BTEC / equivalent'],
            ['Undergraduate', 'Undergraduate degree'],
            ['Postgraduate', "Postgraduate degree (Master's)"],
            ['Doctorate', 'Doctorate (PhD)'],
            ['Other', 'Other'],
        ],
        label='What is the highest level of education you have completed?',
        widget=widgets.RadioSelect,
    )
    sibling = models.StringField(
        choices=[['0', '0 siblings'], ['1-2', '1-2 siblings'],
                 ['3', '3 or more siblings']],
        label='How many siblings do you have?',
        widget=widgets.RadioSelect,
    )
    # Estimate of how many economics / psychology experiments the participant
    # has taken part in. 0 means they have not participated in any.
    economics_count = models.IntegerField(
        label=('Specify an estimate on how many economics or psychology '
               'experimental studies you have participated in. '
               '(Enter 0 if none.)'),
        min=0,
        max=1000,
    )
    # Donation: restructured per Nov 2026 coauthor review. Previously a
    # single 4-choice field where picking "Amount donated" or "Number of
    # hours volunteered" left no way to enter the actual figure.  Now
    # split into yes/no plus optional amount (£) and hours fields.
    donation = models.StringField(
        choices=[['Yes', 'Yes'], ['No', 'No']],
        label='In the past twelve months, have you donated money to or done volunteer work for charities or other nonprofit organizations?',
        widget=widgets.RadioSelect,
    )
    donation_amount = models.IntegerField(
        blank=True, min=0, max=1000000,
        label='If yes, approximately how much (in £) did you donate in total?',
    )
    donation_hours = models.IntegerField(
        blank=True, min=0, max=10000,
        label='If yes, approximately how many hours did you volunteer in total?',
    )

def _player_treatment(player):
    """Read the participant's treatment (set at end of Part 1). Empty
    string if it was never assigned (e.g. a legacy session)."""
    return player.participant.vars.get('treatment', '')


class Postexp_surv1(Page):
    form_model = 'player'

    @staticmethod
    def get_form_fields(player):
        # Group-recall question is only meaningful in identity treatments
        # (T3, T4, T5). T1 and T2 participants never saw a group reveal,
        # so the question is dropped for them.
        fields = []
        if _player_treatment(player) in ('t3', 't4', 't5'):
            fields.append('question_1')
        fields += ['question_2a', 'question_2b']
        return fields

    @staticmethod
    def vars_for_template(player):
        return dict(
            familiar_fields=[
                ('question_2a', 'Klee'),
                ('question_2b', 'Kandinsky'),
            ],
            familiar_choices=C.FAMILIAR_CHOICES,
            show_group_recall=_player_treatment(player) in ('t3', 't4', 't5'),
        )

# Treatment-conditional display for the agree/disagree Likert items on
# Postexp_surv2.  Per Eleonora's Nov 2026 review:
#   question_7 (spectator favoured own group)  -> only T2 and T5 (the
#        only treatments with an independent-participant spectator)
#   question_6 (felt valued by spectator/system) -> drop in T3 (no
#        exclusion), keep in others
#   question_9 (decision about task was unfair) -> drop in T3
#   question_10 (task I was assigned was easy)  -> drop in T3 (no
#        easy/hard distinction to rate)
#   question_3 (felt attached to own group)    -> drop in T1 and T2
#        (no identity)
# Helia Nov 2026: belonging-type items q4, q5, q8 stay in T1 and T2 as
# a measure of baseline group-feeling against the control condition.
def _surv2_items_for_treatment(treatment):
    all_items = [
        ('question_3',  'I felt attached to my own group throughout the study.',
         ('t3', 't4', 't5')),
        ('question_4',  'I felt left out because of my group.',
         ('t1', 't2', 't4', 't5')),
        ('question_5',  'I felt that my group was devalued during this interaction.',
         ('t1', 't2', 't4', 't5')),
        ('question_6',  'I felt valued by the independent participant or system that assigned the task.',
         ('t1', 't2', 't4', 't5')),
        ('question_7',  'The independent participant assigning the task favoured their own group.',
         ('t2', 't5')),
        ('question_8',  'I was given this task because of my group.',
         ('t1', 't2', 't4', 't5')),
        ('question_9',  'The decision regarding my task was unfair.',
         ('t1', 't2', 't4', 't5')),
        ('question_10', 'The task I was assigned was easy.',
         ('t1', 't2', 't4', 't5')),
    ]
    return [(fname, label) for fname, label, trs in all_items if treatment in trs]


class Postexp_surv2(Page):
    form_model = 'player'

    @staticmethod
    def get_form_fields(player):
        items = _surv2_items_for_treatment(_player_treatment(player))
        return [fname for fname, _ in items]

    @staticmethod
    def vars_for_template(player):
        agree_fields = _surv2_items_for_treatment(_player_treatment(player))
        random.shuffle(agree_fields)
        return dict(agree_fields=agree_fields, agree_choices=C.AGREE_CHOICES)

class Postexp_surv2b(Page):
    form_model = 'player'

    @staticmethod
    def get_form_fields(player):
        fields = ['question_11_upset', 'question_11_angry', 'question_11_sad',
                  'question_11_anxious', 'question_11_frustrated',
                  'question_11_discouraged']
        # Belief-elicitation (Nov 2026): ask participants to guess how
        # many attempts a typical participant needed for easy and hard
        # versions. Only makes sense in exclusion treatments where the
        # easy/hard distinction exists for them to reason about.
        if _player_treatment(player) in ('t1', 't2', 't4', 't5'):
            fields += ['belief_trials_easy', 'belief_trials_hard']
        return fields

    @staticmethod
    def vars_for_template(player):
        return dict(
            emotion_fields=[
                ('question_11_upset', 'Upset'),
                ('question_11_angry', 'Angry'),
                ('question_11_sad', 'Sad'),
                ('question_11_anxious', 'Anxious'),
                ('question_11_frustrated', 'Frustrated'),
                ('question_11_discouraged', 'Discouraged'),
            ],
            choices=C.EMOTION_CHOICES,
            show_belief=_player_treatment(player) in ('t1', 't2', 't4', 't5'),
        )

class Postexp_surv3(Page):
    form_model = 'player'

    @staticmethod
    def get_form_fields(player):
        # q12 (overall strategy) shown to everyone.
        # q13 / q14a / q14b (group-conditional strategy) only make sense
        # when the participant knew the groups — identity treatments.
        # q15 / q16a / q16b (task-conditional strategy) only make sense
        # when the easy/hard distinction existed — exclusion treatments.
        t = _player_treatment(player)
        fields = ['question_12', 'question_12_other']
        if t in ('t3', 't4', 't5'):
            fields += ['question_13',
                       'question_14a', 'question_14a_other',
                       'question_14b', 'question_14b_other']
        if t in ('t1', 't2', 't4', 't5'):
            fields += ['question_15',
                       'question_16a', 'question_16a_other',
                       'question_16b', 'question_16b_other']
        return fields

    @staticmethod
    def vars_for_template(player):
        t = _player_treatment(player)
        return dict(
            show_group_qs = t in ('t3', 't4', 't5'),
            show_task_qs  = t in ('t1', 't2', 't4', 't5'),
        )

class Demo(Page):
    form_model = 'player'
    # Nov 2026 coauthor review: run is on Prolific UK, so the US
    # racial/ethnic background question is dropped entirely; donation
    # restructured into yes/no + amount + hours; gender expanded.
    form_fields = ['age', 'gender', 'education', 'sibling',
                   'economics_count',
                   'donation', 'donation_amount', 'donation_hours']

class EndSurvey(Page):
    pass

page_sequence = [Postexp_surv1, Postexp_surv2, Postexp_surv2b, Postexp_surv3, Demo, EndSurvey]