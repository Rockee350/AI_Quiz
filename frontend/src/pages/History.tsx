import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { apiService } from '../services/api';
import { QuizHistory } from '../types/interfaces';
import { Clock, Target, Calendar, Eye } from 'lucide-react';

const History: React.FC = () => {
  const [quizzes, setQuizzes] = useState<QuizHistory[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(0);
  const [hasMore, setHasMore] = useState(true);

  useEffect(() => {
    loadQuizzes();
  }, []);

  const loadQuizzes = async (page: number = 0) => {
    try {
      const data = await apiService.getUserHistory(20, page * 20);
      if (page === 0) {
        setQuizzes(data);
      } else {
        setQuizzes(prev => [...prev, ...data]);
      }
      setHasMore(data.length === 20);
    } catch (error) {
      console.error('Failed to load quiz history:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const loadMore = () => {
    const nextPage = currentPage + 1;
    setCurrentPage(nextPage);
    loadQuizzes(nextPage);
  };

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

  if (isLoading && quizzes.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
          Quiz History
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          Review your past quiz performances and track your progress
        </p>
      </div>

      {/* Quiz List */}
      {quizzes.length > 0 ? (
        <div className="space-y-4">
          {quizzes.map((quiz) => (
            <div key={quiz.id} className="card">
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <div className="flex items-center space-x-3 mb-2">
                    <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                      {quiz.topic}
                    </h3>
                    <span className="px-2 py-1 bg-gray-100 dark:bg-dark-700 text-gray-700 dark:text-gray-300 text-sm font-medium rounded">
                      Level {quiz.difficulty_level}
                    </span>
                  </div>
                  
                  <div className="flex items-center space-x-6 text-sm text-gray-600 dark:text-gray-400">
                    <div className="flex items-center space-x-1">
                      <Target className="w-4 h-4" />
                      <span>{quiz.correct_answers}/{quiz.total_questions} correct</span>
                    </div>
                    <div className="flex items-center space-x-1">
                      <Clock className="w-4 h-4" />
                      <span>{Math.floor(quiz.time_taken / 60)}m {quiz.time_taken % 60}s</span>
                    </div>
                    <div className="flex items-center space-x-1">
                      <Calendar className="w-4 h-4" />
                      <span>{new Date(quiz.completed_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                </div>
                
                <div className="flex items-center space-x-4">
                  <div className="text-right">
                    <div className={`inline-flex items-center justify-center w-16 h-16 rounded-full ${getScoreBgColor(quiz.score)}`}>
                      <span className={`text-lg font-bold ${getScoreColor(quiz.score)}`}>
                        {quiz.score.toFixed(0)}%
                      </span>
                    </div>
                  </div>
                  
                  <Link
                    to={`/results/${quiz.id}`}
                    className="btn-secondary flex items-center space-x-2"
                  >
                    <Eye className="w-4 h-4" />
                    <span>View Details</span>
                  </Link>
                </div>
              </div>
            </div>
          ))}
          
          {/* Load More Button */}
          {hasMore && (
            <div className="text-center">
              <button
                onClick={loadMore}
                disabled={isLoading}
                className="btn-primary"
              >
                {isLoading ? 'Loading...' : 'Load More'}
              </button>
            </div>
          )}
        </div>
      ) : (
        <div className="text-center py-12">
          <div className="w-24 h-24 bg-gray-100 dark:bg-dark-700 rounded-full flex items-center justify-center mx-auto mb-4">
            <Target className="w-12 h-12 text-gray-400" />
          </div>
          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
            No quiz history yet
          </h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">
            Start taking quizzes to see your performance history here
          </p>
          <Link to="/generate" className="btn-primary">
            Take Your First Quiz
          </Link>
        </div>
      )}
    </div>
  );
};

export default History;
