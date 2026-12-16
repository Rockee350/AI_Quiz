import axios, { AxiosInstance, AxiosResponse } from 'axios';
import { AuthTokens, LoginCredentials, SignupData, User, QuizCreate, QuizResponse, AnswerSubmit, QuizResult, UserProfile, QuizHistory, Badge, DashboardData, LeaderboardResponse } from '../types/interfaces';

class ApiService {
  private api: AxiosInstance;
  private refreshPromise: Promise<string> | null = null;

  constructor() {
    this.api = axios.create({
      baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor to add auth token
    this.api.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem('access_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor to handle token refresh
    this.api.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error.config;

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;

          try {
            const newToken = await this.refreshAccessToken();
            originalRequest.headers.Authorization = `Bearer ${newToken}`;
            return this.api(originalRequest);
          } catch (refreshError) {
            this.clearTokens();
            window.location.href = '/login';
            return Promise.reject(refreshError);
          }
        }

        return Promise.reject(error);
      }
    );
  }

  private async refreshAccessToken(): Promise<string> {
    if (this.refreshPromise) {
      return this.refreshPromise;
    }

    this.refreshPromise = this.performTokenRefresh();
    
    try {
      const token = await this.refreshPromise;
      return token;
    } finally {
      this.refreshPromise = null;
    }
  }

  private async performTokenRefresh(): Promise<string> {
    const refreshToken = localStorage.getItem('refresh_token');
    if (!refreshToken) {
      throw new Error('No refresh token available');
    }

    try {
      const response = await axios.post(`${this.api.defaults.baseURL}/api/auth/refresh`, {
        refresh_token: refreshToken,
      });

      const { access_token } = response.data;
      localStorage.setItem('access_token', access_token);
      return access_token;
    } catch (error) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      throw error;
    }
  }

  private clearTokens() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  }

  // Auth endpoints
  async signup(userData: SignupData): Promise<{ user: User; tokens: AuthTokens }> {
    const response: AxiosResponse<User> = await this.api.post('/api/auth/signup', userData);
    return { user: response.data, tokens: {} as AuthTokens };
  }

  async login(credentials: LoginCredentials): Promise<AuthTokens> {
    const response: AxiosResponse<AuthTokens> = await this.api.post('/api/auth/login', credentials);
    const tokens = response.data;
    
    localStorage.setItem('access_token', tokens.access_token);
    localStorage.setItem('refresh_token', tokens.refresh_token);
    
    return tokens;
  }

  async logout(): Promise<void> {
    try {
      await this.api.post('/api/auth/logout');
    } finally {
      this.clearTokens();
    }
  }

  async getCurrentUser(): Promise<User> {
    const response: AxiosResponse<User> = await this.api.get('/api/auth/me');
    return response.data;
  }

  // Quiz endpoints
  async generateQuiz(quizData: QuizCreate): Promise<QuizResponse> {
    const response: AxiosResponse<QuizResponse> = await this.api.post('/api/quiz/generate', quizData);
    return response.data;
  }

  async generateQuizFromFile(file: File, numQuestions: number = 5, difficultyLevel: number = 1, questionTypes: string[] = ['mix'], timePerQuestion: number = 60): Promise<QuizResponse> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('num_questions', numQuestions.toString());
    formData.append('difficulty_level', difficultyLevel.toString());
    formData.append('question_types', JSON.stringify(questionTypes));
    formData.append('time_per_question', timePerQuestion.toString());

    const response: AxiosResponse<QuizResponse> = await this.api.post('/api/quiz/generate-from-file', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async getNextQuestion(quizId: string): Promise<any> {
    const response = await this.api.get(`/api/quiz/${quizId}/next`);
    return response.data;
  }

  async submitAnswer(quizId: string, answerData: AnswerSubmit): Promise<any> {
    const response = await this.api.post(`/api/quiz/${quizId}/submit`, answerData);
    return response.data;
  }

  async getQuizResults(quizId: string): Promise<QuizResult> {
    const response: AxiosResponse<QuizResult> = await this.api.get(`/api/quiz/${quizId}/results`);
    return response.data;
  }

  async getQuizProgress(quizId: string): Promise<any> {
    const response = await this.api.get(`/api/quiz/${quizId}/progress`);
    return response.data;
  }

  // User endpoints
  async getUserProfile(): Promise<UserProfile> {
    const response: AxiosResponse<UserProfile> = await this.api.get('/api/user/profile');
    return response.data;
  }

  async getUserHistory(limit: number = 20, offset: number = 0): Promise<QuizHistory[]> {
    const response: AxiosResponse<QuizHistory[]> = await this.api.get(`/api/user/history?limit=${limit}&offset=${offset}`);
    return response.data;
  }

  async getUserBadges(): Promise<Badge[]> {
    const response: AxiosResponse<Badge[]> = await this.api.get('/api/user/badges');
    return response.data;
  }

  // Analytics endpoints
  async getDashboardData(): Promise<DashboardData> {
    const response: AxiosResponse<DashboardData> = await this.api.get('/api/analytics/dashboard');
    return response.data;
  }

  async getLearningRecommendations(): Promise<string[]> {
    const response: AxiosResponse<string[]> = await this.api.get('/api/analytics/recommendations');
    return response.data;
  }

  async getTopicMastery(): Promise<any[]> {
    const response = await this.api.get('/api/analytics/topic-mastery');
    return response.data;
  }

  // Leaderboard endpoints
  async getGlobalLeaderboard(limit: number = 50): Promise<LeaderboardResponse> {
    const response: AxiosResponse<LeaderboardResponse> = await this.api.get(`/api/leaderboard/global?limit=${limit}`);
    return response.data;
  }

  async getTopicLeaderboard(topic: string, limit: number = 50): Promise<LeaderboardResponse> {
    const response: AxiosResponse<LeaderboardResponse> = await this.api.get(`/api/leaderboard/topic/${topic}?limit=${limit}`);
    return response.data;
  }
}

export const apiService = new ApiService();
