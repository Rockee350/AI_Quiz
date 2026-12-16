import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { QuizResult } from '../types/interfaces';
import { CheckCircle, XCircle, Clock, Trophy, RotateCcw, Home } from 'lucide-react';
import toast from 'react-hot-toast';

const Results: React.FC = () => {
  const { quizId } = useParams<{ quizId: string }>();
  const navigate = useNavigate();
  const [results, setResults] = useState<QuizResult | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (quizId) {
      loadResults();
    }
  }, [quizId]);

  const loadResults = async () => {
    if (!quizId) return;
    
    try {
      const data = await apiService.getQuizResults(quizId);
      setResults(data);
    } catch (error) {
      toast.error('Failed to load quiz results');
      navigate('/dashboard');
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (!results) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500 dark:text-gray-400">No results found</p>
      </div>
    );
  }

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600 dark:text-green-400';
    if (score >= 60) return 'text-yellow-600 dark:text-yellow-400';
    return 'text-red-600 dark:text-red-400';
  };

  const getScoreBgColor = (score: number) => {
    if (score >= 80) return 'bg-green-100 dark:bg-green-900';
    if (score >= 60) return 'bg-yellow-100 dark:bg-yellow-900';
    return 'bg-red-100 dark:bg-red-900';
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="text-center">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
          Quiz Complete!
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          Here are your results for "{results.topic}"
        </p>
      </div>

      {/* Score Summary */}
      <div className="card text-center">
        <div className={`inline-flex items-center justify-center w-24 h-24 rounded-full ${getScoreBgColor(results.score)} mb-4`}>
          <span className={`text-3xl font-bold ${getScoreColor(results.score)}`}>
            {results.score.toFixed(0)}%
          </span>
        </div>
        
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {results.score >= 80 ? 'Excellent!' : results.score >= 60 ? 'Good Job!' : 'Keep Practicing!'}
        </h2>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">
          <div className="flex items-center justify-center space-x-2">
            <CheckCircle className="w-5 h-5 text-green-600 dark:text-green-400" />
            <span className="text-gray-700 dark:text-gray-300">
              {results.correct_answers} Correct
            </span>
          </div>
          <div className="flex items-center justify-center space-x-2">
            <XCircle className="w-5 h-5 text-red-600 dark:text-red-400" />
            <span className="text-gray-700 dark:text-gray-300">
              {results.total_questions - results.correct_answers} Incorrect
            </span>
          </div>
          <div className="flex items-center justify-center space-x-2">
            <Clock className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            <span className="text-gray-700 dark:text-gray-300">
              {Math.floor(results.time_taken / 60)}m {results.time_taken % 60}s
            </span>
          </div>
        </div>
      </div>

      {/* Question Results */}
      <div className="card">
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
          Question Review
        </h3>
        
        <div className="space-y-6">
          {results.questions.map((question, index) => (
            <div key={question.id} className="border border-gray-200 dark:border-dark-600 rounded-lg p-6">
              <div className="flex items-start space-x-4">
                <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
                  question.is_correct 
                    ? 'bg-green-100 dark:bg-green-900' 
                    : 'bg-red-100 dark:bg-red-900'
                }`}>
                  {question.is_correct ? (
                    <CheckCircle className="w-5 h-5 text-green-600 dark:text-green-400" />
                  ) : (
                    <XCircle className="w-5 h-5 text-red-600 dark:text-red-400" />
                  )}
                </div>
                
                <div className="flex-1">
                  <div className="flex items-center space-x-2 mb-2">
                    <span className="text-sm font-medium text-gray-500 dark:text-gray-400">
                      Question {index + 1}
                    </span>
                    <span className="text-sm text-gray-500 dark:text-gray-400">
                      • {question.time_taken}s
                    </span>
                  </div>
                  
                  <h4 className="text-lg font-medium text-gray-900 dark:text-white mb-3">
                    {question.question_text}
                  </h4>
                  
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <span className="text-sm font-medium text-gray-600 dark:text-gray-400">
                        Your answer:
                      </span>
                      <span className={`text-sm ${
                        question.is_correct 
                          ? 'text-green-700 dark:text-green-300' 
                          : 'text-red-700 dark:text-red-300'
                      }`}>
                        {question.user_answer || 'No answer provided'}
                      </span>
                    </div>
                    
                    {!question.is_correct && (
                      <div className="flex items-center space-x-2">
                        <span className="text-sm font-medium text-gray-600 dark:text-gray-400">
                          Correct answer:
                        </span>
                        <span className="text-sm text-green-700 dark:text-green-300">
                          {question.correct_answer}
                        </span>
                      </div>
                    )}
                    
                    {question.explanation && (
                      <div className="mt-3 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                        <p className="text-sm text-blue-800 dark:text-blue-200">
                          <strong>Explanation:</strong> {question.explanation}
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-col sm:flex-row gap-4 justify-center">
        <button
          onClick={() => navigate('/generate')}
          className="btn-primary flex items-center space-x-2"
        >
          <RotateCcw className="w-4 h-4" />
          <span>Take Another Quiz</span>
        </button>
        
        <button
          onClick={() => navigate('/dashboard')}
          className="btn-secondary flex items-center space-x-2"
        >
          <Home className="w-4 h-4" />
          <span>Back to Dashboard</span>
        </button>
      </div>
    </div>
  );
};

export default Results;
