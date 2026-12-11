from os import environ


_MAIN_APP_SEQUENCE = ['painting_choice', 'counting_matrix', 'dictator', 'postExp_survey']

# Per-treatment pair target.  Pairs are always mixed-group (one Klee +
# one Kandinsky — i.e. KD), per Nov 2026 coauthor decision; KK and DD
# are left at 0 so the opportunistic matcher never attempts them.
# Raise the KD number for the real launch (e.g. 15 KD pairs per
# treatment = 30 participants), lower for quick tests.
_DEFAULT_PAIR_TARGETS = {'KK': 0, 'KD': 15, 'DD': 0}
_DEBUG_PAIR_TARGETS   = {'KK': 0, 'KD': 1,  'DD': 0}

SESSION_CONFIGS = [
    # ---- Main stakeholder study ----
    # One session config; every stakeholder participant is randomised to
    # one of the five treatments (T1-T5) at the end of Part 1. The
    # randomisation happens in painting_choice.PaintingChoice.before_next_page
    # and the chosen treatment is stored on participant.vars['treatment']
    # for the rest of the apps to read.
    dict(
        name='social_exclusion_main',
        display_name='Social Exclusion — main stakeholder study (mixed treatments)',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=10,
        pairs_per_treatment=_DEFAULT_PAIR_TARGETS,
        # Each spectator decision is re-used across up to this many
        # stakeholder pairs (1 decision drives 10 pairs).
        spectator_decisions_per_pairs=10,
    ),

    # ---- Per-treatment production configs ----
    # One config per treatment, to be launched sequentially on Prolific
    # with previous-wave exclusion so each participant appears in exactly
    # one treatment. Set `num_demo_participants` to your intended per-
    # treatment N (default here: 30 participants = 15 pairs with the
    # 5/5/5 pair-type target).
    dict(
        name='t1_main',
        display_name='T1 production — no identity, random exclusion',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=30,
        force_treatment='t1',
        pairs_per_treatment=_DEFAULT_PAIR_TARGETS,
        spectator_decisions_per_pairs=10,
    ),
    dict(
        name='t2_main',
        display_name='T2 production — no identity, spectator exclusion',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=30,
        force_treatment='t2',
        pairs_per_treatment=_DEFAULT_PAIR_TARGETS,
        spectator_decisions_per_pairs=10,
    ),
    dict(
        name='t3_main',
        display_name='T3 production — identity, no exclusion',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=30,
        force_treatment='t3',
        pairs_per_treatment=_DEFAULT_PAIR_TARGETS,
        spectator_decisions_per_pairs=10,
    ),
    dict(
        name='t4_main',
        display_name='T4 production — identity, random exclusion',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=30,
        force_treatment='t4',
        pairs_per_treatment=_DEFAULT_PAIR_TARGETS,
        spectator_decisions_per_pairs=10,
    ),
    dict(
        name='t5_main',
        display_name='T5 production — identity, spectator exclusion',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=30,
        force_treatment='t5',
        pairs_per_treatment=_DEFAULT_PAIR_TARGETS,
        spectator_decisions_per_pairs=10,
    ),

    # ---- DEBUG configs (force a specific treatment for screenshots) ----
    # These exist only so you can walk through each treatment deterministically
    # when taking screenshots. painting_choice reads force_treatment and uses
    # it instead of the usual random assignment. Do NOT use these configs for
    # real data collection.
    dict(
        name='t1_debug',
        display_name='DEBUG — force T1 (no identity, random exclusion)',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=2,
        force_treatment='t1',
        pairs_per_treatment=_DEBUG_PAIR_TARGETS,
        spectator_decisions_per_pairs=1,
    ),
    dict(
        name='t2_debug',
        display_name='DEBUG — force T2 (no identity, spectator exclusion)',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=2,
        force_treatment='t2',
        pairs_per_treatment=_DEBUG_PAIR_TARGETS,
        spectator_decisions_per_pairs=1,
    ),
    dict(
        name='t3_debug',
        display_name='DEBUG — force T3 (identity, no exclusion)',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=2,
        force_treatment='t3',
        pairs_per_treatment=_DEBUG_PAIR_TARGETS,
        spectator_decisions_per_pairs=1,
    ),
    dict(
        name='t4_debug',
        display_name='DEBUG — force T4 (identity, random exclusion)',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=2,
        force_treatment='t4',
        pairs_per_treatment=_DEBUG_PAIR_TARGETS,
        spectator_decisions_per_pairs=1,
    ),
    dict(
        name='t5_debug',
        display_name='DEBUG — force T5 (identity, spectator exclusion)',
        app_sequence=_MAIN_APP_SEQUENCE,
        num_demo_participants=2,
        force_treatment='t5',
        pairs_per_treatment=_DEBUG_PAIR_TARGETS,
        spectator_decisions_per_pairs=1,
    ),

    # ---- Legacy configs (kept for backward compatibility) ----
    dict(
        name='survey',
        app_sequence=['survey', 'payment_info'],
        num_demo_participants=1,
    ),
    dict(
        name='postExp_survey',
        app_sequence=['postExp_survey'],
        num_demo_participants=1,
    ),
]

# if you set a property in SESSION_CONFIG_DEFAULTS, it will be inherited by all configs
# in SESSION_CONFIGS, except those that explicitly override it.
# the session config can be accessed from methods in your apps as self.session.config,
# e.g. self.session.config['participation_fee']

SESSION_CONFIG_DEFAULTS = dict(
    real_world_currency_per_point=1.00, participation_fee=0.00, doc=""
)

PARTICIPANT_FIELDS = []
SESSION_FIELDS = []

# ISO-639 code
# for example: de, fr, ja, ko, zh-hans
LANGUAGE_CODE = 'en'

# e.g. EUR, GBP, CNY, JPY
REAL_WORLD_CURRENCY_CODE = 'USD'
USE_POINTS = True

ROOMS = [
    dict(
        name='econ101',
        display_name='Econ 101 class',
        participant_label_file='_rooms/econ101.txt',
    ),
    dict(name='live_demo', display_name='Room for live demo (no participant labels)'),
]

ADMIN_USERNAME = 'admin'
# for security, best to set admin password in an environment variable
ADMIN_PASSWORD = '12345'

DEMO_PAGE_INTRO_HTML = """
Here are some oTree games.
"""


SECRET_KEY = '7690814682726'

INSTALLED_APPS = ['otree']
