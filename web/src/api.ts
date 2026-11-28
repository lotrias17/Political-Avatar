// Types and calls for the Python API (server.py).

export interface SubAxisMeta { key: string; name: string; negative: string; positive: string }
export interface AxisMeta extends SubAxisMeta { subAxes: SubAxisMeta[]; tiers: string[] }
export interface LawOptionMeta { key: string; name: string; description: string; modern: boolean; inferable: boolean; position: Record<string, number> }
export interface LawGroupMeta {
  key: string; name: string; category: string; modern: boolean; options: LawOptionMeta[];
  // One track per slider the topic depends on, main slider first.
  tracks: { slider: string; negative: string; positive: string; axis: string; weight: number }[];
}

export interface Meta {
  country: string;
  countryKey: string;
  countries: Record<string, string>;
  language: string;
  languages: Record<string, string>;
  axes: AxisMeta[];
  families: string[];
  familyColors: Record<string, string>;
  ideologies: { key: string; name: string; family: string }[];
  likert: { label: string; value: number }[];
  questionSets: Record<QuestionSet, number>;
  adaptiveLength: number;
  salienceBudget: number;
  stanceLabels: Record<string, string>;
  delegationModes: { key: Delegation; label: string }[];
  categories: string[];
  lawGroups: LawGroupMeta[];
}

export type QuestionSet = "core" | "extended";
// What a profile was scored as: a question set, or the adaptive quiz.
export type ScoredSet = QuestionSet | "adaptive";
// "adaptive" asks extended statements in the order the server picks (adaptive.py).
export type QuizMode = QuestionSet | "adaptive";
export type Delegation = "auto" | "copilot" | "manual";
export type Answer = number | null;

// The profile as stored by avatar.PoliticalProfile.to_json (plus derived fields).
export interface Profile {
  scores: Record<string, number>;
  answers: Answer[];
  ideology: string | null;
  question_set: ScoredSet;
  law_stances: Record<string, Record<string, number>>;
  salience: Record<string, number>;
  delegation: Record<string, Delegation>;
  learned: Record<string, Record<string, number>>;
  dealbreakers: string[];
  vote_log: Record<string, unknown>[];
  created_at: string;
  [derived: string]: unknown;
}

export interface Results {
  profile: Profile;
  ideologyName: string | null;
  compass: {
    you: Point & { development: number };
    parties: (Point & {
      abbreviation: string; seats: number; cohesion: number | null; development: number; color: string | null;
      broad: Record<string, number>; scores: Record<string, number>;
      half: Record<string, number>;  // how far members spread either side, per slider
      range: [number, number][]; rangeEstimated: boolean;
    })[];
  };
  axes: { key: string; score: number; label: string; subAxes: { key: string; score: number }[];
    // Topics where this axis decides your preferred law: the option you prefer over the one at the other end.
    examples: { group: string; topic: string; prefer: string; over: string; stated: boolean }[] }[];
  ideologies: { name: string; family: string; match: number }[];
  parties: PartyMatch[];
  laws: LawPosition[];
  votes: Vote[];
  answered: number;
  opinions: number;
}

export interface Point { x: number; y: number }
export interface RandomRespondent {
  ideology: string; acquiescence: number; meanError: number;
  axes: { key: string; true: number; estimated: number }[];
}
export interface PartyMatch {
  abbreviation: string; name: string; seats: number; ideologies: string[]; color: string | null;
  estimated: boolean; total: number; values: number; laws: number; redLines: string[];
}
export interface LawPosition {
  group: string; preferred: string; current: string; stated: boolean;
  progress: { towards: string; share: number } | null;
  enforcement: { level: number; fallback: string; note: string; source: string } | null;
  track: Record<string, { paper: number; practice: number }>;  // the law on each slider
  scores: Record<string, number>;  // your value on each slider this topic depends on
  salience: number; delegation: Delegation;
  confidence: { value: number; level: "low" | "medium" | "high" };
  dealbreaker: boolean;
  suggestedDelegation: Delegation;
  // inferred: the avatar's own estimate (continuous), shown even when you rated the option.
  stances: { option: string; value: number; source: "you" | "learned" | "inferred"; inferred: number }[];
}
export type Choice = "YES" | "NO" | "ABSTAIN";
export interface Vote {
  key: string; title: string; choice: Choice; score: number; mode: Delegation; redLines: string[];
  // Your own recorded vote, and what the avatar learned from it.
  you: { choice: Choice; avatar: Choice; date: string; learnedTopics: string[]; sliders: Record<string, number> } | null;
  details: {
    reference: string; summary: string; changes: string; pros: string[]; cons: string[]; examples: string[];
    realVote: { result: string; date: string; YES: string[]; NO: string[]; ABSTAIN: string[] } | null;
    sources: string[];
  } | null;
  partyVotes: { abbreviation: string; seats: number; color: string | null; choice: Choice }[];
  cost: { gdp: number; level: string; effect: number };
  moves: { group: string; strength: number; from: string; fromStance: number; to: string; toStance: number }[];
}

// Content (statements, topics, ideologies...) comes back in this language,
// compared against this country's parties, laws and bills.
let language = "en";
export const setApiLanguage = (lang: string) => { language = lang; };

const COUNTRY_KEY = "political-avatar.country";
function initialCountry(): string {
  try {
    const saved = localStorage.getItem(COUNTRY_KEY);
    if (saved) return saved;
  } catch { /* storage unavailable */ }
  return navigator.language.toLowerCase().startsWith("es") ? "peru" : "portugal";
}
let country = initialCountry();
export const getApiCountry = () => country;
export const setApiCountry = (next: string) => {
  country = next;
  try { localStorage.setItem(COUNTRY_KEY, next); } catch { /* storage unavailable */ }
};

async function call<T>(path: string, body?: unknown): Promise<T> {
  const url = `${path}${path.includes("?") ? "&" : "?"}lang=${encodeURIComponent(language)}&country=${encodeURIComponent(country)}`;
  const response = await fetch(url, body === undefined ? undefined : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error ?? response.statusText);
  return data as T;
}

export interface Methodology {
  country: string;
  questionSets: Record<QuestionSet, number>;
  scoring: { slope: number; minLevelsForModel: number };
  matching: { strengthShare: number; convictionFloor: number; abstainThreshold: number };
  learning: { driftStep: number; flipMargin: number };
  ideologies: { name: string; family: string; aliases: string[]; broad: Record<string, number>; laws: Record<string, string> }[];
  parties: {
    abbreviation: string; name: string; position: string; ideologies: string[]; seats: number; votes: number;
    confidence: "medium" | "low"; cohesion: number | null; source: string; broad: Record<string, number>;
    unknown: string[]; laws: Record<string, string>;
  }[];
  currentLaws: Record<string, string>;
}

export interface SimulationSettings {
  n: number; seed: number; archetypes: number; cohesion: number; polarisation: number; bias: Record<string, number>;
}
export interface SimulationResult {
  n: number; seed: number; separation: number;
  axisKeys: string[];  // order of the slider values in "v" arrays
  partyColors: Record<string, string>;
  partyCounts: Record<string, number>;  // simulated citizens by closest party
  parties: { abbreviation: string; color: string | null; seats: number; v: number[]; half: number[] }[];  // seated
  avatars: { v: number[]; cluster: number }[];
  clusters: { id: number; size: number; parties: [string, number][] }[];
  you: { v: number[]; cluster: number } | null;
  bills: {
    key: string; title: string;
    citizens: Record<Choice, number>; citizensPass: boolean;
    parliament: Record<Choice, number>; parliamentPass: boolean;
    byParty: { abbreviation: string; seats: number; choice: Choice }[];
    byCluster: Record<Choice, number>[];
    bridging: boolean;
  }[];
}

export const api = {
  meta: () => call<Meta>("/api/meta"),
  questions: (set: QuestionSet) => call<{ id: number; text: string }[]>(`/api/questions?set=${set}`),
  score: (set: ScoredSet, answers: Answer[]) => call<Profile>("/api/score", { set, answers }),
  simulation: (settings: SimulationSettings, profile: Profile | null) =>
    call<SimulationResult>("/api/simulation", { ...settings, profile }),
  next: (answers: Answer[], asked: number[]) =>
    call<{ next: number | null; total: number }>("/api/next", { answers, asked }),
  ideology: (name: string) => call<Profile>("/api/ideology", { name }),
  results: (profile: Profile) => call<Results>("/api/results", { profile }),
  methodology: () => call<Methodology>("/api/methodology"),
  random: () => call<{ profile: Profile; respondent: RandomRespondent }>("/api/random", {}),
  vote: (profile: Profile, bill: string, choice: Choice | null) =>
    call<Profile>("/api/vote", { profile, bill, choice }),
};
