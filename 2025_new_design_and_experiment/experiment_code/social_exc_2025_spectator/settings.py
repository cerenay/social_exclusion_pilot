from os import environ


SESSION_CONFIGS = [
    dict(
        name='spectator',
        display_name='Spectator study (collect T2 / T5 assignment decisions)',
        app_sequence=['painting_choice', 'spectator_task', 'postExp_survey'],
        num_demo_participants=4,
    ),
]

SESSION_CONFIG_DEFAULTS = dict(
    real_world_currency_per_point=1.00,
    participation_fee=0.00,
    doc="""
Spectator study for the Social Exclusion 2x2 experiment. Each spectator is
randomised to one of four between-subjects conditions:
  * T2 (no identity):   decides between two anonymous participants
  * T5-KK (identity):   decides between two Klee participants
  * T5-KD (identity):   decides between a Klee and a Kandinsky participant
  * T5-DD (identity):   decides between two Kandinsky participants
Decisions are exported to a CSV that the stakeholder project reads to drive
easy / hard task assignment for T2 and T5 stakeholder sessions.
""",
)

PARTICIPANT_FIELDS = []
SESSION_FIELDS = []

LANGUAGE_CODE = 'en'

REAL_WORLD_CURRENCY_CODE = 'GBP'
USE_POINTS = True

ROOMS = [
    dict(name='live_demo', display_name='Room for live demo (no participant labels)'),
]

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = environ.get('OTREE_ADMIN_PASSWORD', '12345')

DEMO_PAGE_INTRO_HTML = """
Spectator study for the Social Exclusion experiment.
"""

SECRET_KEY = environ.get('OTREE_SECRET_KEY', '7690814682727')

INSTALLED_APPS = ['otree']
