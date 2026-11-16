from otree.api import *
import random


doc = """
Short post-experiment survey for the spectator study.  Captures: familiarity
with the two artists, feelings about the assignment task, emotions, and
demographics.  Mirrors the stakeholder survey in structure so analyses can
compare spectator and stakeholder self-reports on the same scales.
"""


class C(BaseConstants):
    NAME_IN_URL = 'quest'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1
    FAMILIAR_CHOICES = ['Very unfamiliar', 'Unfamiliar',
                        'Neither unfamiliar nor familiar',
                        'Familiar', 'Very familiar']
    AGREE_CHOICES    = ['Strongly disagree', 'Disagree',
                        'Neither disagree nor agree',
                        'Agree', 'Strongly agree']
    EMOTION_CHOICES  = ['Not at all', 'To some extent', 'Moderately',
                        'Very much', 'Extremely']


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    question_1 = models.StringField(
        choices=['Klee', 'Kandinsky'],
        widget=widgets.RadioSelect,
        label="Which painting group were you assigned to in Part 1 of the study?",
    )
    question_2a = models.StringField(
        choices=C.FAMILIAR_CHOICES, widget=widgets.RadioSelectHorizontal, label="Klee")
    question_2b = models.StringField(
        choices=C.FAMILIAR_CHOICES, widget=widgets.RadioSelectHorizontal, label="Kandinsky")

    # Spectator-specific identity / assignment feelings
    sp_q1 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                               label="I felt attached to my own painting group throughout the study.")
    sp_q2 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                               label="I considered the painting groups when making my assignment decision.")
    sp_q3 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                               label="I tried to be fair in my assignment decision.")
    sp_q4 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                               label="I favoured participants from my own painting group.")
    sp_q5 = models.StringField(choices=C.AGREE_CHOICES, widget=widgets.RadioSelectHorizontal,
                               label="I found the assignment decision difficult.")

    # Emotions during the decision
    em_upset       = models.StringField(choices=C.EMOTION_CHOICES, label="Upset",       widget=widgets.RadioSelectHorizontal)
    em_angry       = models.StringField(choices=C.EMOTION_CHOICES, label="Angry",       widget=widgets.RadioSelectHorizontal)
    em_sad         = models.StringField(choices=C.EMOTION_CHOICES, label="Sad",         widget=widgets.RadioSelectHorizontal)
    em_anxious     = models.StringField(choices=C.EMOTION_CHOICES, label="Anxious",     widget=widgets.RadioSelectHorizontal)
    em_frustrated  = models.StringField(choices=C.EMOTION_CHOICES, label="Frustrated",  widget=widgets.RadioSelectHorizontal)
    em_discouraged = models.StringField(choices=C.EMOTION_CHOICES, label="Discouraged", widget=widgets.RadioSelectHorizontal)

    # Demographics
    age       = models.IntegerField(label='What is your age?', min=18, max=99)
    gender    = models.StringField(
        choices=[['Male', 'Male'], ['Female', 'Female']],
        label='What is your gender?',
        widget=widgets.RadioSelect,
    )
    education = models.StringField(
        choices=[['Completed some high school', 'Completed some high school'],
                 ['High school graduate', 'High school graduate']],
        label='What is the highest level of education you have completed?',
        widget=widgets.RadioSelect,
    )
    economics_count = models.IntegerField(
        label=('Approximately how many economics or psychology experimental '
               'studies have you previously taken part in? (Enter 0 if none.)'),
        min=0, max=1000,
    )


class Familiarity(Page):
    form_model  = 'player'
    form_fields = ['question_1', 'question_2a', 'question_2b']

    @staticmethod
    def vars_for_template(player):
        return dict(
            familiar_fields=[('question_2a', 'Klee'), ('question_2b', 'Kandinsky')],
            familiar_choices=C.FAMILIAR_CHOICES,
        )


class SpectatorFeelings(Page):
    form_model  = 'player'
    form_fields = ['sp_q1', 'sp_q2', 'sp_q3', 'sp_q4', 'sp_q5']

    @staticmethod
    def vars_for_template(player):
        fields = [
            ('sp_q1', 'I felt attached to my own painting group throughout the study.'),
            ('sp_q2', 'I considered the painting groups when making my assignment decision.'),
            ('sp_q3', 'I tried to be fair in my assignment decision.'),
            ('sp_q4', 'I favoured participants from my own painting group.'),
            ('sp_q5', 'I found the assignment decision difficult.'),
        ]
        random.shuffle(fields)
        return dict(agree_fields=fields, agree_choices=C.AGREE_CHOICES)


class Emotions(Page):
    form_model  = 'player'
    form_fields = ['em_upset', 'em_angry', 'em_sad',
                   'em_anxious', 'em_frustrated', 'em_discouraged']

    @staticmethod
    def vars_for_template(player):
        return dict(
            emotion_fields=[
                ('em_upset', 'Upset'),       ('em_angry', 'Angry'),
                ('em_sad', 'Sad'),           ('em_anxious', 'Anxious'),
                ('em_frustrated', 'Frustrated'), ('em_discouraged', 'Discouraged'),
            ],
            choices=C.EMOTION_CHOICES,
        )


class Demo(Page):
    form_model  = 'player'
    form_fields = ['age', 'gender', 'education', 'economics_count']


class EndSurvey(Page):
    pass


page_sequence = [Familiarity, SpectatorFeelings, Emotions, Demo, EndSurvey]
