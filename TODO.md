# TODO

- [x] Make the results page have a kind of "scrollable" from side to side to check the 3 parts, like a character selection screen, where you can see the other options lightly
    - A redesign of everything could be a later addition
- [x] Bill Inbox per month: current month by default, other months (and example bills) in a side menu
- Conectar com propostas reais dos países para testar e melhorar
- Passar a website para poder partilhar um link
- Make an actual Avatar, a little customizable character that is dynamic, could be an animal, a little monster.
- In the transversales, do gender, human rights, climate change parties

## Interface

- [ ] Export/import the profile as a file (it only lives in the browser now).

- [ ] Split the "Neutral / Unsure" answer into "Neutral" (a considered middle
  position, scored 0) and "Unsure" (no opinion, treated like a skip), so
  people who don't know a topic don't get pulled to the centre.

## Translation

- [ ] **Native review.** All translations are machine-drafted. Have a native
  speaker of each variant review them, starting with the quiz statements.
- [ ] **Keep statements equivalent across languages and countries.** Scores
  are only comparable if a statement means the same, and is equally mild or
  extreme, everywhere. Back-translate the quiz, check the Peruvian versions of
  the EU/NATO statements with Peruvian respondents, and re-run
  `scripts/evaluate_scoring.py` and the tests after any wording change.
- [ ] **Country data review.** Only Portugal and Spain have expert-survey
  positions (CHES 2024); every Peruvian, Brazilian and US party, and Spain's
  smaller parties, are hand estimates. A Latin American expert survey (e.g.
  PELA, V-Party) or the Global Party Survey would replace them. Uncertain
  current-law entries are listed in each baseline's "note". Brazil's party
  federations are one entry each; US seats are a projection with five races
  uncalled (November 2026).
- [ ] Brazilian Portuguese (pt-BR) and US-specific wording: Brazil currently
  uses the pt-PT translation.
- [ ] Later languages: French, German (the parties and baselines would need
  those countries too).
- Decided: party names, abbreviations and CHES "source" citations stay
  untranslated (proper nouns and citations).

## Bills from real legislation

- [ ] **Align party avatars with real votes.** Done for real bills in `bills.REAL_BILLS`: each party's avatar replays its party's real vote with the same learning used for users (`party_avatar(party, baseline)`), so it votes like the real party there and its estimates on those topics shift. Next: add many more real Portuguese bills with their votes (see votoavoto.pt below), report per party how often the unadjusted avatar already agreed, and watch that a few votes don't distort a party's other positions.
- [ ] **Use votoavoto.pt** (https://votoavoto.pt/) for Portugal: real votes per party on every bill. Use it to (a) show real parliament votes for more bills, (b) score how often each party's avatar votes like the real party, and (c) calibrate party positions from voting records instead of only expert surveys.

- [ ] **LLM bill mapping.** Translate real legislation into the `Bill` format
  in `bills.py` (a list of moves: law group, target option, strength), e.g.
  "moves 20% towards Private Health Insurance". The data model and the
  status-quo voting maths already exist; what's missing is the LLM step,
  a prompt that knows the law catalog, and a human review step for the
  mapping.
- [ ] Find a source of live bills. For Portugal, the Assembleia da
  República publishes open data on initiatives and votes.

### Real bills drive the catalogue
- [ ] Collect 15-20 recent parliamentary votes per country (Portugal and Spain first) and add them to `REAL_BILLS` with the real party votes.
- [ ] Every bill that can't be modelled as moves between existing options gets a new topic or an in-between option (done so far: *Working Hours*, for Spain's 37.5-hour week).
- [ ] Bills that only change how protected or how enforced a law is (e.g. putting abortion in Spain's Constitution) are flagged rather than forced into a topic.
- [ ] Track how many real party votes the avatars predict before learning (now 47/67, 70%, across the 6 PT/ES bills).

### More topics
- [x] Every slider is now the main slider of at least one topic (added Budget Rules, Minimum Wage, Pension System, Innovation Policy, Asylum Policy).
- [ ] Candidates: Gun Control, Voting System, Privatisation of Utilities, Wealth and Inheritance Tax, Rent and Housing Subsidies, Public Broadcasting, Military Alliances (NATO), Foreign Investment Screening, Car and Combustion-Engine Policy, Regional Languages.
- [ ] Internal Security and Policing overlap (both mainly law and order); consider merging.

### Law progress and enforcement
- [x] Baselines can say a law sits part of the way to another option (`progress`, e.g. Brazil's 44-hour week) and how fully it is applied in practice (`enforcement`, e.g. informal work in Peru and Brazil, Spanish rent caps only in declared areas).
- [ ] Passing a bill should move the country's law in the simulation, so small bills add up over time.
- [ ] More enforcement data, with sources, for the other countries.

## Learning from the user


- [ ] Calibrate FLIP_MARGIN, DRIFT_STEP and the confidence formula on real
  users' vote histories (all hand-set now).
- [ ] Withdrawing an old vote doesn't re-evaluate the drift decisions of
  later votes that depended on it.

## Aggregation

- [ ] **Shadow parliament with real users.** Aggregate real users' avatar
  votes on real bills and show "citizens vs. actual parliament". Needs many
  users, a backend that stores votes (with consent) and the live bill feed.

## Data quality

- [ ] Verify `baselines/portugal.json` against current Portuguese law.
  Unsure ones: Governance Principles (Portugal is semi-presidential),
  Church and State (the Concordat with the Holy See), Climate Policy
  (EU ETS pricing plus the 2021 climate framework law), Free Speech,
  Housing Policy, Defence Spending (2% pledge for 2025 vs. ~1.5% in 2024),
  Assisted Dying (2023 law, regulation still pending), Nationality Law
  (2025 reform), Criminal Justice.
- [ ] Technology positions of parties are hand estimates (2025 programmes, the
  2016 GMO vote) for the 10 sourced parties and unknown for the rest. Replace
  with an expert survey or voting records when available.
- [ ] Add more country baselines (Switzerland, generic EU, ...).
- [ ] Verify the vanilla Victoria 3 law list against the game files; recent
  patches/DLC may have added options (e.g. Extraction Economy, Anarchy).
- [ ] Calibrate law option positions and preset vectors with real data
  (e.g. smartvote candidate answers, party manifestos) instead of hand-tuning.

## Scoring calibration

- [ ] **Fit on real answers.** On synthetic data the fit recovers extremities
  better (error 0.151 -> 0.093 with 400 respondents) but doesn't place people
  better yet (0.130 vs 0.123 hand-set), so no calibration ships. Needs a few
  hundred real, consented answer sets; the app stores nothing, so add an
  opt-in "donate my answers" export first.
- [ ] Adaptive quiz (now Bayesian, 126 statements, error 0.088 vs 0.069 for
  all 516): scoring the full extended quiz the same way (posterior mean after
  removing yes-saying) also helps it (0.068 -> 0.064 in a test); consider
  switching once checked against the bias test.

## Known data limitations (found by the test suite)

Run the checks with `python3 -m pytest tests`. Expected outcomes live in
`tests/expectations.py`; they are judgement calls, change them with a reason.

- [ ] CHES can't tell EU federalists apart: it rates PSD (7.0) more pro-EU than
  Livre (6.5), so Livre votes NO on deeper EU integration. Only Volt has an
  explicit Federal Union position. Check Livre's programme and add it if so.
- [ ] Chega's avatar picks Censorship, Licensed Press, Mass Surveillance and
  "death penalty for gravest crimes". This comes from CHES (executive power
  7.6, law and order 10), not from Chega's programme; the death penalty is not
  something Chega proposes. Expression and Power have no direct CHES question.
- [ ] Party "Positions" scores are almost all inferred from party sliders; real
  voting records would make that column independent and much more useful.
- [ ] Hand-estimated parties (marked ~) keep unknown axes at the national
  average. JPP still ranks high for centrists because its estimate is moderate.
- [ ] A fully neutral user's match reflects the national average (e.g. neutral
  on the EU reads as eurosceptic relative to pro-EU Portugal); the quiz warns
  when fewer than 10 opinions were given.

## Ideas for later

- [ ] **Consequence cards** (Democracy 4 / Victoria 3): show a bill's expected
  fiscal and social effects before you approve it. Needs data on effects.
- [ ] **Delegate to a trusted person** (LiquidFeedback): per topic, let
  someone else's avatar vote for you. Needs accounts and a backend.
- [ ] **AI compromise amendments** (Habermas Machine): when a bill fails,
  draft an amendment most groups could accept. Needs an LLM step.


- Importance scale is backwards

- Bad questions:
    - Combatir el cambio climático debe tener prioridad sobre el crecimiento económico.