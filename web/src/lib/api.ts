// Thin fetch wrapper. The browser calls /api/v1/*; next.config.ts forwards it to the API server.

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "same-origin",
    cache: "no-store",
  });
  if (res.status === 204) return undefined as T;
  let data: unknown = null;
  try {
    data = await res.json();
  } catch {
    /* non-JSON error body */
  }
  if (!res.ok) {
    const d = (data as { detail?: unknown } | null)?.detail;
    if (d && typeof d === "object" && "message" in d) {
      const o = d as { code?: string; message: string };
      throw new ApiError(res.status, o.code ?? "error", o.message);
    }
    if (Array.isArray(d)) throw new ApiError(res.status, "invalid", "Please check the highlighted fields.");
    throw new ApiError(res.status, "error", typeof d === "string" ? d : "Something went wrong. Try again.");
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => call<T>("GET", path),
  post: <T>(path: string, body?: unknown) => call<T>("POST", path, body ?? {}),
  patch: <T>(path: string, body: unknown) => call<T>("PATCH", path, body),
  del: <T = void>(path: string) => call<T>("DELETE", path),
};

// ---------------------------------------------------------------- types (mirror api/app/schemas.py)

export type Group = "A+" | "A-" | "B+" | "B-" | "AB+" | "AB-" | "O+" | "O-";
/** A request can accept any group ("Any"); a donor may not know theirs yet ("Unknown"). Neither is ever guessed. */
export type ShownGroup = Group | "Any" | "Unknown";
export const GROUPS: Group[] = ["O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"];
export type Urgency = "critical" | "urgent" | "planned";

export interface Field<T> {
  value: T | null;
  source: string | null;
  assumed: boolean;
}
export interface Hospital {
  id: string;
  name: string;
  short_name: string | null;
  city: string;
  area: string | null;
  lat: number;
  lng: number;
  type: string;
}
export interface HospitalMatch {
  hospital: Hospital;
  matched_text: string;
  method: string;
  ambiguous: boolean;
  alternatives: Hospital[];
  city_mismatch: boolean;
}
export interface Understanding {
  draft_id: string;
  patient_name: Field<string>;
  patient_age: Field<number>;
  patient_condition: Field<string>;
  attendant_phone: Field<string>;
  language: string;
  blood_group: Field<ShownGroup>;
  component: Field<"whole_blood" | "platelets">;
  units: Field<number>;
  hospital_text: Field<string>;
  hospital: HospitalMatch | null;
  hospital_listed: boolean;
  area_text: Field<string>;
  needed_by: Field<string>;
  urgency: Urgency;
  urgency_reason: string;
  patient_label: Field<string>;
  mentions_payment: boolean;
  recurring: boolean;
  missing: string[];
  follow_up: string | null;
  can_confirm: boolean;
  blocking: string[];
  used_fallback: boolean;
  note: string;
}
export interface BoardItem {
  blood_group: ShownGroup;
  component: string;
  units_needed: number;
  units_covered: number;
  urgency: Urgency;
  area: string | null;
  city: string | null;
  age_minutes: number;
  sample: boolean;
}
export interface Track {
  code: string;
  status: string;
  urgency: Urgency;
  urgency_reason: string | null;
  blood_group: ShownGroup;
  component: string;
  units_needed: number;
  units_covered: number;
  hospital: string | null;
  hospital_listed: boolean;
  area: string | null;
  city: string | null;
  needed_by: string | null;
  created_at: string;
  wave: number;
  donors: { first_name: string; eta_minutes: number | null; status: string }[];
  timeline: { ts: string; type: string; message: string }[];
  pending_review: boolean;
}
export interface Area {
  id: string;
  name: string;
  city: string;
  lat: number;
  lng: number;
}
export interface DonorProfile {
  id: string;
  name: string;
  phone: string;
  blood_group: ShownGroup;
  sex: string | null;
  dob: string;
  weight_band: string;
  area: string | null;
  city: string | null;
  last_donation_date: string | null;
  status: "available" | "unavailable" | "snoozed";
  snooze_until: string | null;
  eligibility: {
    eligible: boolean;
    reason: string | null;
    eligible_on: string | null;
    days_left: number | null;
    message: string;
    note: string;
  };
  stats: { offers_received: number; replied: number; accepted: number; showed_up: number; requests_helped?: number };
  sample: boolean;
}
export interface AdminRow {
  id: string;
  code: string;
  status: string;
  urgency: Urgency;
  urgency_reason: string | null;
  blood_group: ShownGroup;
  component: string;
  units_needed: number;
  units_covered: number;
  hospital: string | null;
  hospital_listed: boolean;
  area: string | null;
  city: string | null;
  needed_by: string | null;
  created_at: string;
  confirmed_at: string | null;
  wave: number;
  flags: string[];
  duplicate_of: string | null;
  source_channel: string;
  sample: boolean;
  on_the_way?: number;
}
export interface Candidate {
  rank: number;
  donor_id: string;
  name: string;
  blood_group: ShownGroup;
  area: string | null;
  distance_km: number;
  score: number;
  wave: number | null;
  reason: string;
  components: Record<string, number>;
  exact_kind: string;
  phone: string | null;
  sample: boolean;
}
export interface PatientCard {
  name: string | null;
  age: number | null;
  condition: string | null;
}
export interface AdminDetail extends AdminRow {
  patient: (PatientCard & { attendant_phone: string | null }) | null;
  raw_text: string;
  extraction: Record<string, unknown> | null;
  lat: number | null;
  lng: number | null;
  radius_km: number;
  wave_plan: { n: number; radius_km: number; wait_min: number }[];
  candidates: Candidate[];
  offers: AdminOffer[];
  risk_score: number;
  risk_explanation: string;
  alerted: boolean;
  committed: number;
  flag_items: { id: string; type: string; severity: string; detail: Record<string, unknown> | null; resolved: boolean }[];
  timeline: { ts: string; actor: string; type: string; message: string; rationale: string | null }[];
}

export interface MyDonor {
  offer_id: string;
  first_name: string;
  phone: string;
  eta_minutes: number | null;
  status: "accepted" | "donated" | "no_show";
  sample: boolean;
}
export interface OfferView {
  patient?: PatientCard | null; // only after this donor accepted
  id: string;
  status: string;
  sent_at: string | null;
  expires_at: string | null;
  eta_minutes: number | null;
  reason: string | null;
  blood_group: ShownGroup | null;
  urgency: Urgency | null;
  urgency_reason: string | null;
  needed_by: string | null;
  hospital: string | null;
  area: string | null;
  hospital_lat: number | null;
  hospital_lng: number | null;
  distance_km: number | null;
  requester_phone: string | null;
}
export interface MyOffers {
  open: OfferView[];
  history: OfferView[];
}
export interface AdminOffer {
  id: string;
  donor_id: string;
  name: string;
  blood_group: ShownGroup | null;
  status: string;
  wave: number;
  score: number;
  reason: string | null;
  sent_at: string | null;
  expires_at: string | null;
  responded_at: string | null;
  eta_minutes: number | null;
  decline_reason: string | null;
  phone: string | null;
  sample: boolean;
}
export interface SimMessage {
  id: string;
  direction: "in" | "out";
  kind: string;
  body: { text?: string; purpose?: string; buttons?: { id: string; title: string }[]; lat?: number; lng?: number; name?: string; button_id?: string };
  ts: string;
}
export interface SimPhone {
  role: "requester" | "donor";
  label: string;
  name: string;
  phone: string;
  blood_group?: Group;
}

// ---------------------------------------------------------------- analytics (api/app/services/analytics.py)

export interface GridCell {
  area: string;
  city: string;
  group: Group;
  donors: number;
  units: number;
  target: number;
  scarcity: number;
  level: 0 | 1 | 2 | 3 | 4;
}
export interface AnalyticsOverview {
  as_of: string;
  window_days: number;
  sample: boolean;
  headline: {
    open_requests: number;
    covered_today: number;
    median_first_accept_min: number | null;
    median_covered_min: number | null;
    offers_sent: number;
    acceptance_rate: number | null;
    donors: number;
    donors_available: number;
  };
  donors_by_group: { group: Group; total: number; available: number }[];
  donors_by_area: { area: string; total: number; available: number }[];
  supply_demand: { group: Group; available: number; units_requested: number }[];
  grid: { areas: string[]; groups: Group[]; cells: GridCell[] };
  time_to_covered: {
    points: { code: string; urgency: Urgency; minutes: number }[];
    median_by_urgency: Record<Urgency, number | null>;
  };
  recommendations: string[];
}
export interface ForecastDay {
  date: string;
  expected: number;
  low: number;
  high: number;
}
export interface DemandForecast {
  sample: true;
  label: string;
  group: Group | null;
  area: string | null;
  hospitals: string[];
  history: { date: string; units: number }[];
  forecast: ForecastDay[];
  expected_total: number;
  per_group: { group: Group; expected: number }[];
}
