from otree.api import *
import random
import json
import time
import csv
import os
import itertools


doc = """
counting_matrix (Part 2 of the stakeholder study).

Each stakeholder session is run with one of five treatments, specified via
session.config['treatment']:

    t1 : no identity, random exclusion   -> computer randomly assigns easy/hard
    t2 : no identity, spectator exclusion -> easy/hard pulled from spectator_decisions.csv
    t3 : identity, no exclusion          -> no easy/hard distinction
                                             (all participants see the same task)
    t4 : identity, random exclusion      -> computer randomly assigns easy/hard
    t5 : identity, spectator exclusion   -> easy/hard pulled from spectator_decisions.csv,
                                             matched by painting-group pair type
"""


class C(BaseConstants):
    NAME_IN_URL = 'counting_matrix'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1

    # Per-slider ranges for each difficulty level
    EASY_RANGES  = [[0, 20], [20, 40], [40, 60], [60, 80], [80, 100]]
    HARD_RANGES  = [[15, 20], [25, 30], [45, 50], [50, 55], [65, 70]]


class Subsession(BaseSubsession):
    pass


# ---- Spectator-decision loading ---------------------------------------------
# Path of the CSV produced by social_exc_2025_spectator/export_spectator_decisions.py.
# Place that file at the project root (next to settings.py) and the loader
# below will pick it up at session-creation time.
_SPECTATOR_CSV_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'spectator_decisions.csv',
)


def _load_spectator_decisions():
    """Load spectator_decisions.csv if present; return [] if not.

    One dict per spectator row with the keys produced by
    export_spectator_decisions.py:
      spectator_code, spectator_group, spectator_treatment,
      participant_A_group, participant_B_group,
      decision_recipient, easy_assigned_to_group.
    """
    if not os.path.exists(_SPECTATOR_CSV_PATH):
        return []
    with open(_SPECTATOR_CSV_PATH, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def _match_t2(decisions):
    """Return (task_difficulty, spectator_code, spectator_group, scenario) for a T2 stakeholder.

    The no-identity spectator decided between anonymous participants A and
    B with no information. We randomly assign this stakeholder to be A or
    B and then follow the spectator's call.
    """
    # Accept both the new 'no_identity' label and the legacy 't2' label
    # so historical CSV exports still work.
    pool = [d for d in decisions
            if d['spectator_treatment'] in ('no_identity', 't2')]
    if not pool:
        return random.choice(['easy', 'hard']), '', '', 'random_fallback'
    d = random.choice(pool)
    stake_is = random.choice(['A', 'B'])
    gets_easy = (d['decision_recipient'] == stake_is)
    return ('easy' if gets_easy else 'hard',
            d['spectator_code'],
            d.get('spectator_group', ''),
            'no_identity')


def _match_t5(decisions, own_group):
    """Return (task_difficulty, spectator_code, spectator_group, scenario) for a T5 stakeholder.

    Nov 2026 redesign: stakeholder pairs are always mixed (KD), so there
    is a single identity-condition spectator pool to sample from. The
    spectator's decision names whichever painting group receives the easy
    task; the stakeholder gets easy if their own group matches, else hard.
    """
    pool = [d for d in decisions
            if d['spectator_treatment'] in ('identity', 't5_kd')]
    if not pool:
        return random.choice(['easy', 'hard']), '', '', 'random_fallback'
    d = random.choice(pool)
    easy_group = d.get('easy_assigned_to_group', '')
    if easy_group:
        gets_easy = (easy_group == own_group)
    else:
        # Legacy CSV or odd data: fall back to coin flip.
        gets_easy = random.choice([True, False])
    return ('easy' if gets_easy else 'hard',
            d['spectator_code'],
            d.get('spectator_group', ''),
            'identity')


def _count_task_difficulty_in_treatment(subsession, treatment, exclude=None):
    """Count how many participants in this subsession have already been
    assigned 'easy' vs 'hard' within the given treatment.  Participants
    who haven't reached Part 2 yet have no `task_difficulty` and are
    skipped. Used by T1/T4 to keep the easy/hard split at exactly 50/50.
    """
    counts = {'easy': 0, 'hard': 0}
    for other in subsession.get_players():
        if exclude is not None and other is exclude:
            continue
        if other.field_maybe_none('treatment') != treatment:
            continue
        d = other.field_maybe_none('task_difficulty')
        if d in counts:
            counts[d] += 1
    return counts


def _assign_task_difficulty(player, treatment, decisions):
    """Set this participant's task_difficulty + bookkeeping fields given
    their treatment. Called the first time the participant reaches Part 2.
    """
    pv = player.participant.vars
    # Mirror strictness onto the Player for direct CSV export, even though
    # we no longer use it for spectator matching (that's a within-stakeholder
    # pairing concern now, handled in the dictator app).
    player.painting_group_strictness = int(pv.get('painting_group_strictness') or 0) or None

    if treatment == 't3':
        player.task_difficulty         = 'easy'
        player.assignment_source       = 'none'
        player.spectator_code_used     = ''
        player.spectator_scenario_used = ''

    elif treatment in ('t1', 't4'):
        # Adaptive 50/50 within the treatment's population: assign the
        # less-populated side, ties broken randomly.  Guarantees a clean
        # half-easy / half-hard split at the treatment level regardless
        # of sample size, instead of leaving it to the drift of
        # independent coin flips.
        counts = _count_task_difficulty_in_treatment(player.subsession, treatment,
                                                     exclude=player)
        if counts['easy'] < counts['hard']:
            chosen = 'easy'
        elif counts['hard'] < counts['easy']:
            chosen = 'hard'
        else:
            chosen = random.choice(['easy', 'hard'])
        player.task_difficulty         = chosen
        player.assignment_source       = 'random'
        player.spectator_code_used     = ''
        player.spectator_scenario_used = ''

    elif treatment == 't2':
        diff, code, sgroup, scen = _match_t2(decisions)
        player.task_difficulty         = diff
        player.assignment_source       = 'spectator' if code else 'random_fallback'
        player.spectator_code_used     = code
        player.spectator_group_used    = sgroup
        player.spectator_scenario_used = scen

    elif treatment == 't5':
        own_group = pv.get('painting_group', '') or random.choice(['Klee', 'Kandinsky'])
        diff, code, sgroup, scen = _match_t5(decisions, own_group)
        player.task_difficulty         = diff
        player.assignment_source       = 'spectator' if code else 'random_fallback'
        player.spectator_code_used     = code
        player.spectator_group_used    = sgroup
        player.spectator_scenario_used = scen

    else:
        player.task_difficulty         = random.choice(['easy', 'hard'])
        player.assignment_source       = 'random'
        player.spectator_code_used     = ''
        player.spectator_scenario_used = ''


# ---- Opportunistic + target-aware pairing (Prolific-safe) --------------
# Pairs form on the first page of Part 2.  Rules:
#   1. Pairs must share the same `treatment` (set in Part 1).
#   2. Among same-treatment pairs that can be formed from the current pool,
#      prefer the pair whose resulting (treatment, pair_type) cell is still
#      under the per-treatment target.  Ties broken by current cell count
#      (least-filled first).
#   3. If every possible pair would exceed its cell's target, wait.
#   4. Solo-fallback: if any waiter has been waiting more than
#      SOLO_TIMEOUT_SECONDS, pair them with any same-treatment waiter even
#      if the target is exceeded, or send them solo if no same-treatment
#      waiter is present.
#
# Targets come from session.config['pairs_per_treatment'], defaulting to
# {'KK': 5, 'KD': 5, 'DD': 5}.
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


def _count_formed_pairs_by_cell(subsession):
    """Return {(treatment, pair_type): count} across already-formed groups
    in this subsession.
    """
    counts = {(t, pt): 0 for t in TREATMENTS for pt in PAIR_TYPES}
    for grp in subsession.get_groups():
        players = list(grp.get_players())
        if len(players) < 2:
            continue
        trt = players[0].participant.vars.get('treatment', '')
        pt = _pair_type_of(players[0], players[1])
        if trt in TREATMENTS and pt in PAIR_TYPES:
            counts[(trt, pt)] += 1
    return counts


def _get_targets(subsession):
    cfg = subsession.session.config
    return cfg.get('pairs_per_treatment', {'KK': 5, 'KD': 5, 'DD': 5})


def group_by_arrival_time_method(subsession, waiting_players):
    now = time.time()
    # Record arrival times on first sight.
    for p in waiting_players:
        if not p.participant.vars.get('pairing_wait_start'):
            p.participant.vars['pairing_wait_start'] = now

    targets = _get_targets(subsession)
    counts = _count_formed_pairs_by_cell(subsession)

    # Opportunistic target-aware matching.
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
            if pt is None:
                continue
            current = counts.get((t1, pt), 0)
            target = int(targets.get(pt, 0))
            if current >= target:
                continue
            score = current
            if best_score is None or score < best_score:
                best, best_score = (p1, p2), score

    if best:
        for p in best:
            p.participant.vars.pop('pairing_wait_start', None)
        return list(best)

    # Solo-fallback for stragglers.
    if waiting_players:
        longest = max(
            waiting_players,
            key=lambda p: now - p.participant.vars.get('pairing_wait_start', now),
        )
        waited = now - longest.participant.vars.get('pairing_wait_start', now)
        if waited >= C.SOLO_TIMEOUT_SECONDS:
            trt = longest.participant.vars.get('treatment', '')
            others = [q for q in waiting_players
                      if q is not longest
                      and q.participant.vars.get('treatment', '') == trt]
            if others:
                partner = others[0]
                for p in (longest, partner):
                    p.participant.vars.pop('pairing_wait_start', None)
                return [longest, partner]
            longest.participant.vars.pop('pairing_wait_start', None)
            return [longest]

    return None


# ---- Shared spectator decision: 1 decision per N pairs -----------------
def _pop_shared_decision(session, decisions, scenario_key, count_key):
    pool = [d for d in decisions if d['spectator_treatment'] == scenario_key]
    if not pool:
        return None
    per = max(1, int(session.config.get('spectator_decisions_per_pairs', 10)))
    n = session.vars.get(count_key, 0)
    idx = (n // per) % len(pool)
    session.vars[count_key] = n + 1
    return pool[idx]


def _assign_pair_tasks(group):
    """Set task_difficulty + bookkeeping fields for both members of a
    newly-formed pair, or for a lone solo participant. Called from
    PairingWaitPage.after_all_players_arrive.

    Within-pair consistency:
      - T2 / T5: both members receive the same spectator decision; one is
        assigned role A (gets the recipient's task), the other role B
        (gets the opposite).
      - T1 / T4: random coin flip inside the pair; one gets easy, the
        other hard.
      - T3: both 'easy', no exclusion asymmetry.
      - Solo (size-1 group): no partner, so each treatment falls back to
        a random coin flip (T1/T4/T2/T5) or 'easy' (T3).
    """
    players = list(group.get_players())
    if not players:
        return

    treatment = players[0].participant.vars.get('treatment', '')
    is_solo = (len(players) < 2)
    group.is_solo = is_solo
    decisions = _load_spectator_decisions()

    # Common bookkeeping: stamp realised pair-type on each player's
    # participant.vars (for CSV export later), and record partner code so
    # the dictator app can re-form the same pair.
    if not is_solo:
        pt = _pair_type_of(players[0], players[1]) or ''
        for p in players:
            p.target_pair_type = pt
            p.participant.vars['target_pair_type'] = pt
        players[0].participant.vars['partner_code'] = players[1].participant.code
        players[1].participant.vars['partner_code'] = players[0].participant.code
    else:
        players[0].target_pair_type = ''
        players[0].participant.vars['target_pair_type'] = ''
        players[0].participant.vars['is_solo'] = True

    def _write(p, difficulty, source, scode='', sgroup='', scen=''):
        p.task_difficulty          = difficulty
        p.assignment_source        = source
        p.spectator_code_used      = scode
        p.spectator_group_used     = sgroup
        p.spectator_scenario_used  = scen
        p.participant.vars['task_difficulty'] = difficulty
        p.painting_group_strictness = int(
            p.participant.vars.get('painting_group_strictness') or 0) or None

    if treatment == 't3':
        for p in players:
            _write(p, 'easy', 'none')
        return

    if treatment in ('t1', 't4'):
        if not is_solo:
            easy_idx = random.choice([0, 1])
            for i, p in enumerate(players):
                _write(p, 'easy' if i == easy_idx else 'hard', 'random')
        else:
            _write(players[0], random.choice(['easy', 'hard']), 'random')
        return

    if treatment == 't2':
        if not is_solo:
            d = _pop_shared_decision(group.session, decisions, 't2',
                                     'formed_t2_pairs')
            if d is not None:
                easy_role = d['decision_recipient']  # 'A' or 'B'
                for i, p in enumerate(players):
                    my_role = 'A' if i == 0 else 'B'
                    diff = 'easy' if my_role == easy_role else 'hard'
                    _write(p, diff, 'spectator',
                           scode=d['spectator_code'],
                           sgroup=d.get('spectator_group', ''),
                           scen='t2')
            else:
                easy_idx = random.choice([0, 1])
                for i, p in enumerate(players):
                    _write(p, 'easy' if i == easy_idx else 'hard',
                           'random_fallback')
        else:
            _write(players[0], random.choice(['easy', 'hard']),
                   'random_fallback')
        return

    if treatment == 't5':
        if not is_solo:
            pt = _pair_type_of(players[0], players[1])
            scen = {'KK': 't5_kk', 'KD': 't5_kd', 'DD': 't5_dd'}.get(pt)
            d = (_pop_shared_decision(group.session, decisions, scen,
                                       f'formed_{scen}_pairs')
                 if scen else None)
            if d is not None:
                if scen == 't5_kd':
                    easy_group = d['easy_assigned_to_group']
                    for p in players:
                        own = p.participant.vars.get('painting_group', '')
                        diff = 'easy' if own == easy_group else 'hard'
                        _write(p, diff, 'spectator',
                               scode=d['spectator_code'],
                               sgroup=d.get('spectator_group', ''),
                               scen=scen)
                else:
                    easy_role = d['decision_recipient']
                    for i, p in enumerate(players):
                        my_role = 'A' if i == 0 else 'B'
                        diff = 'easy' if my_role == easy_role else 'hard'
                        _write(p, diff, 'spectator',
                               scode=d['spectator_code'],
                               sgroup=d.get('spectator_group', ''),
                               scen=scen)
            else:
                easy_idx = random.choice([0, 1])
                for i, p in enumerate(players):
                    _write(p, 'easy' if i == easy_idx else 'hard',
                           'random_fallback')
        else:
            _write(players[0], random.choice(['easy', 'hard']),
                   'random_fallback')
        return

    # Fallback for any unrecognised treatment.
    for p in players:
        _write(p, random.choice(['easy', 'hard']), 'random')


def creating_session(subsession):
    """No treatment work here anymore.

    Treatment is randomised per participant at the end of Part 1
    (painting_choice.PaintingChoice.before_next_page) and task_difficulty
    is computed when the pair forms on PairingWaitPage (first page of
    this app). This function remains defined so oTree can still call it;
    it currently
    does nothing session-level that this app needs.
    """
    pass


class Group(BaseGroup):
    # True when this group has a single player (solo-fallback at the
    # PairingWaitPage timeout). The counting_matrix slider task still
    # runs; the dictator app uses this flag to short-circuit its own
    # wait page and send the lone participant through Part 3 alone.
    is_solo = models.BooleanField(initial=False)


class Player(BasePlayer):
    matrix_answer   = models.IntegerField(label="How many 0s did you count?")
    correct_zeros   = models.IntegerField(blank=True)
    # blank=True so easy-mode participants can submit with some sliders left
    # incorrect (they need only 3 of 5 correct); the JS still requires each
    # slider to be clicked at least once, but this makes the schema tolerant.
    slider1         = models.IntegerField(min=0, max=100, blank=True, label="Slider 1")
    slider2         = models.IntegerField(min=0, max=100, blank=True, label="Slider 2")
    slider3         = models.IntegerField(min=0, max=100, blank=True, label="Slider 3")
    slider4         = models.IntegerField(min=0, max=100, blank=True, label="Slider 4")
    slider5         = models.IntegerField(min=0, max=100, blank=True, label="Slider 5")
    task_difficulty = models.StringField()
    slider_exp1     = models.IntegerField(min=0, max=100, blank=True,
                                          label="Easy practice slider")
    slider_exp2     = models.IntegerField(min=0, max=100, blank=True,
                                          label="Hard practice slider")
    # Stores the randomised per-slider ranges as JSON so they are available
    # in before_next_page and Results without regenerating them
    slider_ranges   = models.StringField(blank=True)
    # Seconds the participant spent on the MatrixTask page
    task_duration   = models.FloatField(blank=True)
    # Per-slider click counts. Participants must keep clicking until each
    # slider lands within its valid range, so these capture effort.
    slider1_attempts = models.IntegerField(min=0, default=0)
    slider2_attempts = models.IntegerField(min=0, default=0)
    slider3_attempts = models.IntegerField(min=0, default=0)
    slider4_attempts = models.IntegerField(min=0, default=0)
    slider5_attempts = models.IntegerField(min=0, default=0)
    # Sum of the five per-slider attempt counts (computed in before_next_page)
    total_attempts   = models.IntegerField(blank=True)
    # Treatment code (t1-t5) set at session creation from session.config.
    treatment = models.StringField(blank=True)
    # How task_difficulty was assigned: 'random', 'spectator', 'none' (T3),
    # or 'random_fallback' (T2/T5 session where spectator CSV wasn't available).
    assignment_source = models.StringField(blank=True)
    # For T2/T5 participants: the spectator whose decision drove this
    # participant's assignment, and the specific scenario used.
    spectator_code_used     = models.StringField(blank=True)
    # The painting group of the independent participant whose decision drove
    # this participant's assignment. Only populated for T5 (identity +
    # spectator-exclusion), where this group is revealed to the stakeholder.
    spectator_group_used    = models.StringField(blank=True)
    spectator_scenario_used = models.StringField(blank=True)
    # Mirrored from participant.vars for direct data export convenience.
    painting_group_strictness = models.IntegerField(blank=True)
    # Realised pair-type at pair-formation: 'KK', 'KD', 'DD', or '' (solo).
    target_pair_type = models.StringField(blank=True)


# PAGES
class PairingWaitPage(WaitPage):
    """First page of Part 2. Pairs form here opportunistically, within
    treatment, aimed at the per-treatment pair-type targets declared in
    session.config['pairs_per_treatment']. See module-level
    `group_by_arrival_time_method` and `_assign_pair_tasks` for the rules.
    """
    group_by_arrival_time = True
    body_text = "Pairing you with another participant for the slider task…"

    @staticmethod
    def after_all_players_arrive(group):
        _assign_pair_tasks(group)


class Instructions(Page):
    @staticmethod
    def vars_for_template(player: 'Player'):
        # First visit for this participant: look up the treatment that was
        # randomly assigned at the end of Part 1 (stored in participant.vars)
        # and compute task_difficulty + bookkeeping. Subsequent visits are
        # idempotent — the Player's `treatment` field is already set so we
        # skip the work.
        if not player.field_maybe_none('treatment'):
            treatment = player.participant.vars.get('treatment') or \
                        random.choice(['t1', 't2', 't3', 't4', 't5'])
            player.treatment = treatment
            decisions = _load_spectator_decisions() if treatment in ('t2', 't5') else []
            _assign_task_difficulty(player, treatment, decisions)
            player.participant.vars['task_difficulty']         = player.task_difficulty
            player.participant.vars['assignment_source']       = player.assignment_source
            player.participant.vars['spectator_code_used']     = player.spectator_code_used
            player.participant.vars['spectator_scenario_used'] = player.spectator_scenario_used

        return dict(
            treatment = player.treatment,
            own_group = player.participant.vars.get('painting_group', ''),
        )

class SliderExample(Page):
    form_model  = 'player'
    form_fields = ['slider_exp1', 'slider_exp2']


class MatrixTask(Page):
    form_model  = 'player'
    form_fields = ['slider1', 'slider2', 'slider3', 'slider4', 'slider5',
                   'slider1_attempts', 'slider2_attempts', 'slider3_attempts',
                   'slider4_attempts', 'slider5_attempts']

    @staticmethod
    def vars_for_template(player: Player):
        difficulty = player.task_difficulty
        base_ranges = list(C.EASY_RANGES if difficulty == 'easy' else C.HARD_RANGES)
        random.shuffle(base_ranges)
        # Assignment-source phrase shown explicitly above the sliders. T5 names
        # the spectator's painting group; T2 keeps it generic (no identity).
        source_phrase = ''
        src = player.field_maybe_none('assignment_source') or ''
        t   = player.field_maybe_none('treatment') or ''
        if t in ('t1', 't4'):
            source_phrase = 'The computer randomly assigned you to this version of the task.'
        elif t == 't2':
            source_phrase = ('An independent participant, with no information '
                             'about either of you, assigned you to this '
                             'version of the task.')
        elif t == 't5':
            sgroup = player.field_maybe_none('spectator_group_used') or ''
            if sgroup:
                source_phrase = (f'An independent participant from the '
                                 f'<strong>{sgroup}</strong> group assigned '
                                 f'you to this version of the task.')
            else:
                source_phrase = ('An independent participant assigned you to '
                                 'this version of the task.')

        # Persist the shuffled ranges so before_next_page and Results can use them
        player.slider_ranges = json.dumps(base_ranges)

        # Record page-load time for duration tracking
        player.participant.vars['task_start'] = time.time()

        # Build a list of dicts for easy template access
        slider_ranges = [
            {'num': i + 1, 'min_val': r[0], 'max_val': r[1]}
            for i, r in enumerate(base_ranges)
        ]
        # Difficulty-specific parameters:
        #   pass_threshold : how many sliders must be within their valid range
        #                    for the participant to advance
        #   tick_positions : locations (0-100 scale) at which to render tick
        #                    marks on the track. Easy shows five labelled
        #                    reference ticks; hard shows no reference marks
        #                    at all (per Nov 2026 coauthor review).
        #   show_labels    : whether to render numeric labels under each tick.
        if difficulty == 'easy':
            pass_threshold = 3
            tick_positions = [0, 25, 50, 75, 100]
            show_labels    = True
        else:
            pass_threshold = 5
            tick_positions = []
            show_labels    = False
        # Pre-render the tick positions as a comma-joined string so the
        # template can drop it straight into a JavaScript array literal
        # without needing a forloop.last marker (oTree's templating does
        # not support that Django construct).
        tick_positions_js = ','.join(str(t) for t in tick_positions)
        return dict(
            slider_ranges     = slider_ranges,
            difficulty        = difficulty,
            treatment         = player.treatment,
            pass_threshold    = pass_threshold,
            tick_positions    = tick_positions,
            tick_positions_js = tick_positions_js,
            show_labels       = show_labels,
            source_phrase     = source_phrase,
        )

    @staticmethod
    def error_message(player: Player, values):
        # Server-side check: enforce the difficulty-specific pass threshold
        # (easy: 3 of 5, hard: 5 of 5). The client-side JS already prevents
        # submission until this holds; this is the definitive guard.
        ranges = json.loads(player.slider_ranges)
        threshold = 3 if player.task_difficulty == 'easy' else 5
        correct = 0
        for i, r in enumerate(ranges, start=1):
            v = values.get(f'slider{i}')
            if v is not None and r[0] <= v <= r[1]:
                correct += 1
        if correct < threshold:
            return (
                f"At least {threshold} of the 5 sliders must be positioned "
                f"within their valid ranges. Currently {correct} sliders are "
                "within range."
            )
        return None

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        ranges = json.loads(player.slider_ranges)
        sliders = [player.slider1, player.slider2, player.slider3,
                   player.slider4, player.slider5]
        # By the time the form submits, every slider is in range (enforced by
        # error_message), so correct_zeros should always be 5. We still record
        # it explicitly in case of edge cases (e.g. server-side data recovery).
        player.correct_zeros = sum(
            r[0] <= val <= r[1] for val, r in zip(sliders, ranges)
        )
        # Total effort exerted = sum of per-slider click counts.
        player.total_attempts = (
            (player.slider1_attempts or 0) + (player.slider2_attempts or 0) +
            (player.slider3_attempts or 0) + (player.slider4_attempts or 0) +
            (player.slider5_attempts or 0)
        )
        start = player.participant.vars.get('task_start', time.time())
        player.task_duration = round(time.time() - start, 2)
        # Persist slider-task summary fields to participant.vars so the
        # dictator totPayoffs page can render a full-study summary matrix
        # without needing to query another app's Player model.
        player.participant.vars['task_difficulty']    = player.task_difficulty
        player.participant.vars['treatment']          = player.treatment
        player.participant.vars['correct_zeros']      = int(player.correct_zeros or 0)
        player.participant.vars['total_attempts']     = int(player.total_attempts or 0)
        player.participant.vars['assignment_source']  = player.assignment_source
        player.participant.vars['spectator_code_used'] = player.spectator_code_used or ''
        player.participant.vars['spectator_scenario_used'] = player.spectator_scenario_used or ''


class ResultsWaitPage(WaitPage):
    pass


class Results(Page):
    @staticmethod
    def vars_for_template(player: Player):
        ranges = json.loads(player.slider_ranges)
        values = [player.slider1, player.slider2, player.slider3,
                  player.slider4, player.slider5]
        attempts = [player.slider1_attempts, player.slider2_attempts,
                    player.slider3_attempts, player.slider4_attempts,
                    player.slider5_attempts]
        slider_results = [
            dict(
                num      = i + 1,
                value    = val,
                min_val  = r[0],
                max_val  = r[1],
                attempts = att,
                correct  = r[0] <= val <= r[1],
            )
            for i, (val, r, att) in enumerate(zip(values, ranges, attempts))
        ]
        return dict(
            slider_results = slider_results,
            correct_count  = player.correct_zeros,
            total_attempts = player.total_attempts,
            difficulty     = player.task_difficulty,
            task_duration  = player.task_duration,
            treatment      = player.field_maybe_none('treatment') or '',
        )


page_sequence = [Instructions, SliderExample, MatrixTask, Results]
