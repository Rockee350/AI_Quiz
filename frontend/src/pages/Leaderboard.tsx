import React, { useState, useEffect } from 'react';
import { apiService } from '../services/api';
import { LeaderboardResponse } from '../types/interfaces';
import { Trophy, Medal, Award, Crown } from 'lucide-react';

const Leaderboard: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'global' | 'topic'>('global');
  const [globalLeaderboard, setGlobalLeaderboard] = useState<LeaderboardResponse | null>(null);
  const [topicLeaderboard, setTopicLeaderboard] = useState<LeaderboardResponse | null>(null);
  const [selectedTopic, setSelectedTopic] = useState('Mathematics');
  const [isLoading, setIsLoading] = useState(true);

  const topics = [
    'Mathematics', 'Computer Science', 'Science', 'History', 
    'Literature', 'Physics', 'Chemistry', 'Biology'
  ];

  useEffect(() => {
    loadGlobalLeaderboard();
  }, []);

  useEffect(() => {
    if (activeTab === 'topic') {
      loadTopicLeaderboard();
    }
  }, [activeTab, selectedTopic]);

  const loadGlobalLeaderboard = async () => {
    try {
      setIsLoading(true);
      const data = await apiService.getGlobalLeaderboard(50);
      setGlobalLeaderboard(data);
    } catch (error) {
      console.error('Failed to load global leaderboard:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const loadTopicLeaderboard = async () => {
    try {
      setIsLoading(true);
      const data = await apiService.getTopicLeaderboard(selectedTopic, 50);
      setTopicLeaderboard(data);
    } catch (error) {
      console.error('Failed to load topic leaderboard:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const getRankIcon = (rank: number) => {
    switch (rank) {
      case 1:
        return <Crown className="w-6 h-6 text-yellow-500" />;
      case 2:
        return <Medal className="w-6 h-6 text-gray-400" />;
      case 3:
        return <Award className="w-6 h-6 text-amber-600" />;
      default:
        return <span className="w-6 h-6 flex items-center justify-center text-sm font-bold text-gray-500">
          {rank}
        </span>;
    }
  };

  const getRankBgColor = (rank: number) => {
    switch (rank) {
      case 1:
        return 'bg-yellow-50 dark:bg-yellow-900/20 border-yellow-200 dark:border-yellow-800';
      case 2:
        return 'bg-gray-50 dark:bg-gray-800 border-gray-200 dark:border-gray-700';
      case 3:
        return 'bg-amber-50 dark:bg-amber-900/20 border-amber-200 dark:border-amber-800';
      default:
        return 'bg-white dark:bg-dark-800 border-gray-200 dark:border-dark-700';
    }
  };

  const currentLeaderboard = activeTab === 'global' ? globalLeaderboard : topicLeaderboard;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
          Leaderboard
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          See how you rank against other learners
        </p>
      </div>

      {/* Tab Navigation */}
      <div className="border-b border-gray-200 dark:border-dark-700">
        <nav className="-mb-px flex space-x-8">
          <button
            onClick={() => setActiveTab('global')}
            className={`py-2 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'global'
                ? 'border-primary-500 text-primary-600 dark:text-primary-400'
                : 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:border-gray-300 dark:hover:border-dark-600'
            }`}
          >
            <Trophy className="w-4 h-4 inline mr-2" />
            Global
          </button>
          <button
            onClick={() => setActiveTab('topic')}
            className={`py-2 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'topic'
                ? 'border-primary-500 text-primary-600 dark:text-primary-400'
                : 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:border-gray-300 dark:hover:border-dark-600'
            }`}
          >
            <Award className="w-4 h-4 inline mr-2" />
            By Topic
          </button>
        </nav>
      </div>

      {/* Topic Selector */}
      {activeTab === 'topic' && (
        <div className="flex flex-wrap gap-2">
          {topics.map((topic) => (
            <button
              key={topic}
              onClick={() => setSelectedTopic(topic)}
              className={`px-3 py-1 rounded-full text-sm font-medium transition-colors ${
                selectedTopic === topic
                  ? 'bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-300'
                  : 'bg-gray-100 dark:bg-dark-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-dark-600'
              }`}
            >
              {topic}
            </button>
          ))}
        </div>
      )}

      {/* Leaderboard Content */}
      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
        </div>
      ) : currentLeaderboard && currentLeaderboard.entries.length > 0 ? (
        <div className="space-y-4">
          {/* User's Rank */}
          {currentLeaderboard.user_rank && (
            <div className="card bg-primary-50 dark:bg-primary-900/20 border-primary-200 dark:border-primary-800">
              <div className="flex items-center space-x-3">
                <Trophy className="w-6 h-6 text-primary-600 dark:text-primary-400" />
                <div>
                  <h3 className="font-semibold text-primary-900 dark:text-primary-100">
                    Your Rank: #{currentLeaderboard.user_rank}
                  </h3>
                  <p className="text-sm text-primary-700 dark:text-primary-300">
                    {activeTab === 'global' ? 'Global leaderboard' : `${selectedTopic} leaderboard`}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Leaderboard Entries */}
          <div className="space-y-3">
            {currentLeaderboard.entries.map((entry) => (
              <div
                key={entry.user_id}
                className={`card border-2 ${getRankBgColor(entry.rank)}`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4">
                    <div className="flex items-center justify-center w-10 h-10">
                      {getRankIcon(entry.rank)}
                    </div>
                    
                    <div>
                      <h3 className="font-semibold text-gray-900 dark:text-white">
                        {entry.user_name}
                      </h3>
                      <div className="flex items-center space-x-4 text-sm text-gray-600 dark:text-gray-400">
                        <span>ELO: {entry.elo_rating}</span>
                        <span>Quizzes: {entry.total_quizzes}</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="text-right">
                    <div className="text-2xl font-bold text-gray-900 dark:text-white">
                      {entry.score.toFixed(1)}
                    </div>
                    <div className="text-sm text-gray-600 dark:text-gray-400">
                      {activeTab === 'global' ? 'ELO Rating' : 'Average Score'}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Total Count */}
          <div className="text-center text-sm text-gray-500 dark:text-gray-400">
            Showing {currentLeaderboard.entries.length} of {currentLeaderboard.total_count} users
          </div>
        </div>
      ) : (
        <div className="text-center py-12">
          <div className="w-24 h-24 bg-gray-100 dark:bg-dark-700 rounded-full flex items-center justify-center mx-auto mb-4">
            <Trophy className="w-12 h-12 text-gray-400" />
          </div>
          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
            No leaderboard data available
          </h3>
          <p className="text-gray-500 dark:text-gray-400">
            {activeTab === 'global' 
              ? 'Complete some quizzes to appear on the leaderboard'
              : `No data available for ${selectedTopic}`
            }
          </p>
        </div>
      )}
    </div>
  );
};

export default Leaderboard;
