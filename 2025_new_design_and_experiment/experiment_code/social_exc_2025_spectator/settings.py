from os import environ


SESSION_CONFIGS = [
    # Identity-condition spectators (feeds stakeholder T5).
    # They go through the painting-choice task themselves, are assigned to
    # Klee or Kandinsky, then decide between a Klee and a Kandinsky
    # stakeholder with group labels revealed.
    dict(
        name='spectator_identity',
        display_name='Spectator — identity (feeds stakeholder T5)',
        app_sequence=['painting_choice', 'spectator_task', 'postExp_survey'],
        num_demo_participants=4,
        force_treatment='identity',
    ),
    # No-identity spectators (feeds stakeholder T2).
    # They skip the painting-choice task entirely and decide between two
    # anonymous stakeholders (labelled A and B).
    dict(
        name='spectator_no_identity',
        display_name='Spectator — no identity (feeds stakeholder T2)',
        app_sequence=['spectator_task', 'postExp_survey'],
        num_demo_participants=4,
        force_treatment='no_identity',
    ),
]

SESSION_CONFIG_DEFAULTS = dict(
    real_world_currency_per_point=1.00,
    participation_fee=0.00,
    doc="""
Spectator study for the Social Exclusion experiment (Nov 2026 redesign).

Two separate between-subjects conditions, one session config each, run as
two sequential Prolific studies with previous-participant exclusion:

  * spectator_identity      -> feeds stakeholder T5 (identity + spectator
                               exclusion).  Goes through painting_choice
                               themselves, decides between a Klee and a
                               Kandinsky stakeholder with group labels
                               revealed.
  * spectator_no_identity   -> feeds stakeholder T2 (no identity +
                               spectator exclusion).  Skips the painting-
                               choice task, decides between two anonymous
                               stakeholders labelled A and B.

Decisions are exported to a CSV that the stakeholder project reads to
drive easy / hard task assignment for T2 and T5 stakeholder sessions.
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
