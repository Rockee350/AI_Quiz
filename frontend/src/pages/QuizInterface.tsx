import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { Question, AnswerSubmit } from '../types/interfaces';
import { Clock, CheckCircle, XCircle, ArrowRight } from 'lucide-react';
import toast from 'react-hot-toast';

const QuizInterface: React.FC = () => {
  const { quizId } = useParams<{ quizId: string }>();
  const navigate = useNavigate();
  
  const [currentQuestion, setCurrentQuestion] = useState<Question | null>(null);
  const [userAnswer, setUserAnswer] = useState('');
  const [timeLeft, setTimeLeft] = useState(60);
  const [timeStarted, setTimeStarted] = useState<number | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [progress, setProgress] = useState({ current: 0, total: 0, remaining: 0 });

  useEffect(() => {
    if (quizId) {
      loadNextQuestion();
      loadProgress();
    }
  }, [quizId]);

  useEffect(() => {
    if (currentQuestion && timeLeft > 0) {
      const timer = setTimeout(() => setTimeLeft(timeLeft - 1), 1000);
      return () => clearTimeout(timer);
    } else if (timeLeft === 0) {
      handleSubmit();
    }
  }, [timeLeft, currentQuestion]);

  const loadNextQuestion = async () => {
    if (!quizId) return;
    
    try {
      const question = await apiService.getNextQuestion(quizId);
      setCurrentQuestion(question);
      if (question.progress) {
        setProgress(question.progress);
      }
      setTimeLeft(question.time_limit || 60);
      setTimeStarted(Date.now());
      setUserAnswer('');
    } catch (error: any) {
      if (error.response?.status === 404) {
        // No more questions, quiz complete
        navigate(`/results/${quizId}`);
      } else {
        toast.error('Failed to load question');
      }
    }
  };

  const loadProgress = async () => {
    if (!quizId) return;
    
    try {
      const progressData = await apiService.getQuizProgress(quizId);
      setProgress(progressData);
    } catch (error) {
      console.error('Failed to load progress:', error);
    }
  };

  const handleSubmit = async () => {
    if (!currentQuestion || !quizId || isSubmitting) return;
    
    setIsSubmitting(true);
    const timeTaken = timeStarted ? Math.floor((Date.now() - timeStarted) / 1000) : 0;
    
    try {
      const answerData: AnswerSubmit = {
        question_id: currentQuestion.id,
        user_answer: userAnswer,
        time_taken: timeTaken,
      };

      const result = await apiService.submitAnswer(quizId, answerData);
      
      if (result.is_complete) {
        navigate(`/results/${quizId}`);
      } else {
        // Load next question
        await loadNextQuestion();
        await loadProgress();
      }
    } catch (error: any) {
      toast.error('Failed to submit answer');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleAnswerChange = (answer: string) => {
    setUserAnswer(answer);
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  if (!currentQuestion) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  const progressPercentage = progress.total > 0 ? (progress.current / progress.total) * 100 : 0;

  return (
    <div className="max-w-4xl mx-auto">
      {/* Progress Bar */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Question {progress.current} of {progress.total}
          </span>
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            {progress.remaining} remaining
          </span>
        </div>
        <div className="w-full bg-gray-200 dark:bg-dark-700 rounded-full h-2">
          <div
            className="bg-primary-600 h-2 rounded-full transition-all duration-300"
            style={{ width: `${progressPercentage}%` }}
          ></div>
        </div>
      </div>

      {/* Timer */}
      <div className="flex items-center justify-center mb-8">
        <div className={`flex items-center space-x-2 px-4 py-2 rounded-lg ${
          timeLeft <= 10 ? 'bg-red-100 dark:bg-red-900 text-red-700 dark:text-red-300' :
          timeLeft <= 30 ? 'bg-yellow-100 dark:bg-yellow-900 text-yellow-700 dark:text-yellow-300' :
          'bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300'
        }`}>
          <Clock className="w-5 h-5" />
          <span className="font-mono text-lg font-bold">{formatTime(timeLeft)}</span>
        </div>
      </div>

      {/* Question Card */}
      <div className="card">
        <div className="mb-6">
          <div className="flex items-center space-x-2 mb-4">
            <span className="px-2 py-1 bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-300 text-sm font-medium rounded">
              {currentQuestion.type.replace('_', ' ').toUpperCase()}
            </span>
            <span className="px-2 py-1 bg-gray-100 dark:bg-dark-700 text-gray-700 dark:text-gray-300 text-sm font-medium rounded">
              Level {currentQuestion.difficulty_level}
            </span>
          </div>
          
          <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
            {currentQuestion.question_text}
          </h2>
        </div>

        {/* Answer Options */}
        <div className="space-y-4">
          {currentQuestion.type === 'mcq' && currentQuestion.options && (
            <div className="space-y-3">
              {currentQuestion.options.map((option, index) => (
                <label
                  key={index}
                  className="flex items-center space-x-3 p-4 border border-gray-200 dark:border-dark-600 rounded-lg cursor-pointer hover:bg-gray-50 dark:hover:bg-dark-700 transition-colors"
                >
                  <input
                    type="radio"
                    name="answer"
                    value={option}
                    checked={userAnswer === option}
                    onChange={(e) => handleAnswerChange(e.target.value)}
                    className="w-4 h-4 text-primary-600 focus:ring-primary-500"
                  />
                  <span className="text-gray-900 dark:text-white">{option}</span>
                </label>
              ))}
            </div>
          )}

          {currentQuestion.type === 'true_false' && (
            <div className="space-y-3">
              {['True', 'False'].map((option) => (
                <label
                  key={option}
                  className="flex items-center space-x-3 p-4 border border-gray-200 dark:border-dark-600 rounded-lg cursor-pointer hover:bg-gray-50 dark:hover:bg-dark-700 transition-colors"
                >
                  <input
                    type="radio"
                    name="answer"
                    value={option}
                    checked={userAnswer === option}
                    onChange={(e) => handleAnswerChange(e.target.value)}
                    className="w-4 h-4 text-primary-600 focus:ring-primary-500"
                  />
                  <span className="text-gray-900 dark:text-white">{option}</span>
                </label>
              ))}
            </div>
          )}

          {(currentQuestion.type === 'short_answer' || currentQuestion.type === 'fill_blank') && (
            <div>
              <textarea
                value={userAnswer}
                onChange={(e) => handleAnswerChange(e.target.value)}
                placeholder="Enter your answer here..."
                rows={4}
                className="w-full px-3 py-2 border border-gray-300 dark:border-dark-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-dark-800 text-gray-900 dark:text-white resize-none"
              />
            </div>
          )}
        </div>

        {/* Submit Button */}
        <div className="flex justify-end mt-8">
          <button
            onClick={handleSubmit}
            disabled={!userAnswer.trim() || isSubmitting}
            className="btn-primary flex items-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isSubmitting ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                <span>Submitting...</span>
              </>
            ) : (
              <>
                <span>Submit Answer</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default QuizInterface;
