export interface User {
  user_id: number;
  full_name: string;
  email: string;
  role: 'student' | 'teacher' | 'admin';
  avatar_url?: string | null;
  interface_lang: string;
  created_at: string;
}

export interface Material {
  material_id: number;
  file_name: string;
  file_type: string;
  file_size: number;
  uploaded_at: string;
  text_preview?: string;
  extracted_text?: string;
}

export interface AnswerOption {
  answer_id?: number;
  answer_text: string;
  is_correct: boolean;
}

export interface Question {
  question_id?: number;
  test_id?: number;
  question_text: string;
  question_type: 'single' | 'multiple' | 'true_false' | 'open';
  order_no: number;
  points: number;
  source_fragment?: string;
  source_page?: string;
  topic?: string;
  bloom_level?: string;
  key_terms?: string;
  explanation?: string;
  answers: AnswerOption[];
}

export interface TestSummary {
  test_id: number;
  material_id?: number | null;
  material_name?: string | null;
  title: string;
  difficulty: 'easy' | 'medium' | 'hard';
  language: 'kk' | 'ru' | 'en';
  question_count: number;
  time_limit_min: number;
  created_at: string;
  is_owner?: boolean;
  owner_name?: string | null;
  owner_email?: string | null;
  share_count?: number;
}

export interface TestShare {
  share_id: number;
  user_id: number;
  full_name: string;
  email: string;
  created_at: string;
}

export interface ParticipantResult {
  result_id: number;
  user_id: number;
  full_name: string;
  email: string;
  score: number;
  max_score: number;
  percent: number;
  duration_sec: number;
  finished_at: string;
}

export interface TestDetail extends TestSummary {
  topic?: string;
  questions: Question[];
}

export interface HistoryItem {
  history_id: number;
  action: string;
  details: string;
  created_at: string;
}

export interface DashboardData {
  total_tests: number;
  total_materials: number;
  completed_tests: number;
  average_percent: number;
  recent_tests: TestSummary[];
  recent_history: HistoryItem[];
}

export interface QuestionResultDetail {
  question_id: number;
  order_no: number;
  question_text: string;
  question_type: string;
  points: number;
  earned_points: number;
  is_correct: boolean;
  user_answer_text: string;
  correct_answer_text: string;
  explanation?: string;
  source_fragment?: string;
  source_page?: string;
  topic?: string;
  bloom_level?: string;
  similarity?: number | null;
}

export interface TopicStat {
  topic: string;
  correct: number;
  total: number;
}

export interface GenerationJob {
  job_id: string;
  status: 'queued' | 'running' | 'done' | 'failed';
  stage: number;
  progress: number;
  test_id?: number | null;
  error_code?: string | null;
  error_message?: string | null;
  warnings: { code: string; message: string }[];
}

export interface TestResultSummary {
  result_id: number;
  test_id: number;
  test_title: string;
  score: number;
  max_score: number;
  percent: number;
  duration_sec: number;
  finished_at: string;
}

export interface TestResultDetail extends TestResultSummary {
  correct_count: number;
  wrong_count: number;
  ai_recommendation: string;
  weak_topics: string[];
  topic_stats: TopicStat[];
  question_details: QuestionResultDetail[];
}

export interface StatisticsData {
  completed_tests: number;
  average_percent: number;
  highest_percent: number;
  results_history: TestResultSummary[];
}

export interface ProfileData {
  user: User;
  stats: {
    tests_created: number;
    materials_uploaded: number;
    tests_taken: number;
    average_percent: number;
  };
}
