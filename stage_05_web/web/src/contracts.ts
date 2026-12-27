export type Locale = "en" | "hi";
export type Theme = "system" | "light" | "dark";
export type StarterId = "explore_topic" | "review_document" | "draft_followups";

export interface FeatureFlags {
  new_chat: boolean;
  starting_points: boolean;
  attachments: boolean;
  dictation: boolean;
  live_voice: boolean;
  patient_linking: boolean;
  source_viewer: boolean;
  theme_switcher: boolean;
  language_switcher: boolean;
}

export interface UILabels {
  app_name: string;
  workspace: string;
  personal_workspace: string;
  new_chat: string;
  recent_chats: string;
  patients: string;
  general_chat: string;
  patient_linked: string;
  heading: string;
  subtitle: string;
  input_placeholder: string;
  attach: string;
  dictate: string;
  live_voice: string;
  send: string;
  starting_points: string;
  appearance: string;
  language: string;
  light: string;
  dark: string;
  system: string;
  no_recent_chats: string;
  no_patients: string;
  draft_for_review: string;
  view_source: string;
  unavailable: string;
  loading: string;
  close: string;
  menu: string;
  cancel: string;
  jump_to_latest: string;
  assistant: string;
  doctor: string;
  demo_notice: string;
  source_title: string;
  source_page: string;
  source_missing: string;
  source_error: string;
  source_loading: string;
  source_close: string;
  source_resize: string;
  retry: string;
  demo_sign_in: string;
  demo_sign_out: string;
  choose_doctor: string;
  demo_identity_notice: string;
  workspace_label: string;
  sign_in_error: string;
  sign_out_error: string;
  signout_confirm_title: string;
  signout_confirm_message: string;
  signout_confirm_action: string;
  session_expired: string;
  case_custom_answer: string;
  case_change_answer: string;
  case_answer_label: string;
  case_apply_answer: string;
}

export interface DemoDoctor { id: string; display_name: string }
export interface Session {
  doctor: DemoDoctor;
  workspace: { id: string; name: string };
}
export interface DemoSession extends Session {
  access_token: string;
  token_type: "bearer";
}

export interface StartingPoint {
  id: StarterId;
  label: string;
  prompt: string;
  action: "prefill" | "select_file";
}

export interface UIConfig {
  version: string;
  locale: Locale;
  default_locale: Locale;
  locales: { code: Locale; label: string }[];
  themes: Theme[];
  default_theme: Theme;
  features: FeatureFlags;
  labels: UILabels;
  starting_points: StartingPoint[];
}

export interface ChatSummary {
  id: string;
  title: string;
  context: "general";
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  role: "doctor" | "assistant";
  text: string;
  created_at: string;
  is_mock: boolean;
  suggested_questions?: string[];
  sources: SourceReference[];
  case_reply?: { question_id: string; selected_id: string; options: { id: string; label: string }[] } | null;
}

export interface SourceReference {
  source_id: string;
  page_number: number;
  label: string;
}

export interface SourcePreview {
  id: string;
  title: string;
  pages: { page_number: number; text: string }[];
}

export interface ChatDetail extends ChatSummary {
  messages: ChatMessage[];
}

export interface ErrorResponse {
  error: { code: string; message: string; details: { field: string; message: string }[] };
}
