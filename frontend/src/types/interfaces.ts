// User types
export interface User {
  id: string;
  name: string;
  email: string;
  join_date: string;
  elo_rating: number;
  is_active: boolean;
}

export interface UserProfile extends User {
  total_quizzes: number;
  total_questions_answered: number;
  average_score: number;
  badges_count: number;
}

// Auth types
export interface LoginCredentials {
  email: string;
  password: string;
}

export interface SignupData {
  name: string;
  email: string;
  password: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// Quiz types
export type QuestionType = 'mcq' | 'true_false' | 'short_answer' | 'fill_blank';

export interface Question {
  id: string;
  question_text: string;
  options?: string[];
  type: QuestionType;
  difficulty_level: number;
  time_limit: number;
  order_index: number;
}

export interface QuizCreate {
  topic?: string;
  content?: string;
  file_content?: string;
  num_questions: number;
  difficulty_level: number;
}

export interface QuizResponse {
  id: string;
  topic: string;
  difficulty_level: number;
  total_questions: number;
  current_question?: Question;
  progress: number;
  status: string;
}

export interface AnswerSubmit {
  question_id: string;
  user_answer: string;
  time_taken: number;
}

export interface QuestionResult {
  id: string;
  question_text: string;
  user_answer: string;
  correct_answer: string;
  is_correct: boolean;
  explanation?: string;
  time_taken: number;
}

export interface QuizResult {
  id: string;
  topic: string;
  score: number;
  total_questions: number;
  correct_answers: number;
  time_taken: number;
  difficulty_level: number;
  questions: QuestionResult[];
  completed_at: string;
}

export interface QuizHistory {
  id: string;
  topic: string;
  score: number;
  total_questions: number;
  correct_answers: number;
  time_taken: number;
  difficulty_level: number;
  completed_at: string;
}

// Analytics types
export interface PerformanceStats {
  total_quizzes: number;
  total_questions: number;
  average_score: number;
  average_time_per_question: number;
  accuracy_percentage: number;
  current_streak: number;
  best_streak: number;
}

export interface TopicMastery {
  topic: string;
  mastery_score: number;
  questions_attempted: number;
  correct_answers: number;
  average_time: number;
  last_updated: string;
}

export interface DifficultyTrend {
  date: string;
  difficulty_level: number;
  average_score: number;
  questions_count: number;
}

export interface Badge {
  id: string;
  badge_type: string;
  badge_name: string;
  badge_description?: string;
  earned_date: string;
}

export interface DashboardData {
  performance_stats: PerformanceStats;
  topic_mastery: TopicMastery[];
  difficulty_trends: DifficultyTrend[];
  recent_quizzes: QuizHistory[];
  badges: Badge[];
  recommendations: string[];
}

// Leaderboard types
export interface LeaderboardEntry {
  rank: number;
  user_id: string;
  user_name: string;
  score: number;
  elo_rating: number;
  total_quizzes: number;
}

export interface LeaderboardResponse {
  entries: LeaderboardEntry[];
  total_count: number;
  user_rank?: number;
}

// API Response types
export interface ApiResponse<T> {
  data?: T;
  error?: string;
  message?: string;
}

// Theme types
export type Theme = 'light' | 'dark';

// Component props types
export interface ProtectedRouteProps {
  children: React.ReactNode;
}

export interface QuestionCardProps {
  question: Question;
  onSubmit: (answer: string, timeTaken: number) => void;
  timeLimit?: number;
}

export interface ProgressBarProps {
  current: number;
  total: number;
  className?: string;
}

export interface AnalyticsChartProps {
  data: any[];
  type: 'line' | 'bar' | 'pie' | 'area';
  title?: string;
  xKey?: string;
  yKey?: string;
}
