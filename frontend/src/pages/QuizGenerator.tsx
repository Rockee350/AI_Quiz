import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { Upload, FileText, BookOpen, Loader2, AlertCircle } from 'lucide-react';
import toast from 'react-hot-toast';

const QuizGenerator: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'topic' | 'content' | 'file'>('topic');
  const [isLoading, setIsLoading] = useState(false);
  const [formData, setFormData] = useState({
    topic: '',
    content: '',
    numQuestions: 5,
    difficultyLevel: 1,
    questionTypes: ['mix'] as string[],
    timePerQuestion: 60,
  });
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const navigate = useNavigate();

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: name === 'numQuestions' || name === 'difficultyLevel' ? parseInt(value) : value
    }));
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      if (file.size > 10 * 1024 * 1024) { // 10MB limit
        toast.error('File size must be less than 10MB');
        return;
      }
      setSelectedFile(file);
    }
  };

  const handleQuestionTypeChange = (type: string) => {
    setFormData(prev => {
      if (type === 'mix') {
        return { ...prev, questionTypes: ['mix'] };
      } else {
        const newTypes = prev.questionTypes.includes(type)
          ? prev.questionTypes.filter(t => t !== type)
          : [...prev.questionTypes.filter(t => t !== 'mix'), type];
        return { ...prev, questionTypes: newTypes.length > 0 ? newTypes : ['mix'] };
      }
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      let quizResponse;

      if (activeTab === 'file' && selectedFile) {
        quizResponse = await apiService.generateQuizFromFile(
          selectedFile,
          formData.numQuestions,
          formData.difficultyLevel,
          formData.questionTypes,
          formData.timePerQuestion
        );
      } else {
        const quizData = {
          topic: activeTab === 'topic' ? formData.topic : undefined,
          content: activeTab === 'content' ? formData.content : undefined,
          num_questions: formData.numQuestions,
          difficulty_level: formData.difficultyLevel,
          question_types: formData.questionTypes,
          time_per_question: formData.timePerQuestion,
        };

        quizResponse = await apiService.generateQuiz(quizData);
      }

      toast.success('Quiz generated successfully!');
      navigate(`/quiz/${quizResponse.id}`);
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Failed to generate quiz';
      toast.error(message);
    } finally {
      setIsLoading(false);
    }
  };

  const isFormValid = () => {
    switch (activeTab) {
      case 'topic':
        return formData.topic.trim().length > 0;
      case 'content':
        return formData.content.trim().length > 0;
      case 'file':
        return selectedFile !== null;
      default:
        return false;
    }
  };

  return (
    <div className="max-w-4xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
          Generate AI Quiz
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          Create personalized quizzes using AI. Choose from topic, content, or file upload.
        </p>
      </div>

      {/* Tab Navigation */}
      <div className="mb-6">
        <div className="border-b border-gray-200 dark:border-dark-700">
          <nav className="-mb-px flex space-x-8">
            {[
              { id: 'topic', label: 'Topic', icon: BookOpen },
              { id: 'content', label: 'Content', icon: FileText },
              { id: 'file', label: 'File Upload', icon: Upload },
            ].map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`flex items-center space-x-2 py-2 px-1 border-b-2 font-medium text-sm ${
                    activeTab === tab.id
                      ? 'border-primary-500 text-primary-600 dark:text-primary-400'
                      : 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:border-gray-300 dark:hover:border-dark-600'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </nav>
        </div>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="card">
          {/* Topic Tab */}
          {activeTab === 'topic' && (
            <div className="space-y-4">
              <div>
                <label htmlFor="topic" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Quiz Topic
                </label>
                <input
                  type="text"
                  id="topic"
                  name="topic"
                  value={formData.topic}
                  onChange={handleInputChange}
                  placeholder="e.g., Machine Learning, World History, Python Programming"
                  className="input-field"
                  required
                />
                <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
                  Enter a topic and AI will generate relevant questions
                </p>
              </div>
            </div>
          )}

          {/* Content Tab */}
          {activeTab === 'content' && (
            <div className="space-y-4">
              <div>
                <label htmlFor="content" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Content Text
                </label>
                <textarea
                  id="content"
                  name="content"
                  value={formData.content}
                  onChange={handleInputChange}
                  placeholder="Paste your content here. AI will generate questions based on this text..."
                  rows={8}
                  className="input-field resize-none"
                  required
                />
                <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
                  Paste any text content and AI will create questions from it
                </p>
              </div>
            </div>
          )}

          {/* File Upload Tab */}
          {activeTab === 'file' && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Upload File
                </label>
                <div className="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-gray-300 dark:border-dark-600 border-dashed rounded-md hover:border-primary-400 dark:hover:border-primary-500 transition-colors">
                  <div className="space-y-1 text-center">
                    <Upload className="mx-auto h-12 w-12 text-gray-400" />
                    <div className="flex text-sm text-gray-600 dark:text-gray-400">
                      <label
                        htmlFor="file-upload"
                        className="relative cursor-pointer bg-white dark:bg-dark-800 rounded-md font-medium text-primary-600 hover:text-primary-500 focus-within:outline-none focus-within:ring-2 focus-within:ring-offset-2 focus-within:ring-primary-500"
                      >
                        <span>Upload a file</span>
                        <input
                          id="file-upload"
                          name="file-upload"
                          type="file"
                          className="sr-only"
                          accept=".pdf,.txt"
                          onChange={handleFileChange}
                        />
                      </label>
                      <p className="pl-1">or drag and drop</p>
                    </div>
                    <p className="text-xs text-gray-500 dark:text-gray-400">
                      PDF, TXT up to 10MB
                    </p>
                  </div>
                </div>
                {selectedFile && (
                  <div className="mt-2 flex items-center space-x-2 text-sm text-gray-600 dark:text-gray-400">
                    <FileText className="w-4 h-4" />
                    <span>{selectedFile.name}</span>
                    <span className="text-gray-400">({(selectedFile.size / 1024 / 1024).toFixed(2)} MB)</span>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Common Options */}
          <div className="space-y-4 pt-4 border-t border-gray-200 dark:border-dark-700">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label htmlFor="numQuestions" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Number of Questions
                </label>
                <select
                  id="numQuestions"
                  name="numQuestions"
                  value={formData.numQuestions}
                  onChange={handleInputChange}
                  className="input-field"
                >
                  <option value={3}>3 Questions</option>
                  <option value={5}>5 Questions</option>
                  <option value={10}>10 Questions</option>
                  <option value={15}>15 Questions</option>
                  <option value={20}>20 Questions</option>
                </select>
              </div>
              <div>
                <label htmlFor="difficultyLevel" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Difficulty Level
                </label>
                <select
                  id="difficultyLevel"
                  name="difficultyLevel"
                  value={formData.difficultyLevel}
                  onChange={handleInputChange}
                  className="input-field"
                >
                  <option value={1}>Beginner</option>
                  <option value={2}>Easy</option>
                  <option value={3}>Intermediate</option>
                  <option value={4}>Advanced</option>
                  <option value={5}>Expert</option>
                </select>
              </div>
            </div>
            
            {/* Question Types */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
                Question Types
              </label>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                {[
                  { id: 'mix', label: 'Mix of All', description: 'All types' },
                  { id: 'mcq', label: 'Multiple Choice', description: 'MCQ only' },
                  { id: 'true_false', label: 'True/False', description: 'T/F only' },
                  { id: 'short_answer', label: 'Short Answer', description: 'Text answers' },
                  { id: 'fill_blank', label: 'Fill in Blank', description: 'Complete sentences' },
                ].map((type) => (
                  <button
                    key={type.id}
                    type="button"
                    onClick={() => handleQuestionTypeChange(type.id)}
                    className={`p-3 rounded-lg border-2 text-left transition-all duration-200 ${
                      formData.questionTypes.includes(type.id)
                        ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                        : 'border-gray-200 dark:border-dark-600 hover:border-gray-300 dark:hover:border-dark-500 text-gray-700 dark:text-gray-300'
                    }`}
                  >
                    <div className="font-medium text-sm">{type.label}</div>
                    <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">{type.description}</div>
                  </button>
                ))}
              </div>
              <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                Select specific question types or choose "Mix of All" for variety
              </p>
            </div>

            {/* Time per Question */}
            <div>
              <label htmlFor="timePerQuestion" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Time per Question
              </label>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {[30, 60, 90, 120].map((sec) => (
                  <button
                    key={sec}
                    type="button"
                    onClick={() => setFormData(prev => ({ ...prev, timePerQuestion: sec }))}
                    className={`p-3 rounded-lg border-2 text-left transition-all duration-200 ${
                      formData.timePerQuestion === sec
                        ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                        : 'border-gray-200 dark:border-dark-600 hover:border-gray-300 dark:hover:border-dark-500 text-gray-700 dark:text-gray-300'
                    }`}
                  >
                    <div className="font-medium text-sm">{sec} seconds</div>
                  </button>
                ))}
              </div>
              <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">Choose how much time is allowed for each question.</p>
            </div>
          </div>
        </div>

        {/* Submit Button */}
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={!isFormValid() || isLoading}
            className="btn-primary flex items-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Generating Quiz...</span>
              </>
            ) : (
              <>
                <BookOpen className="w-4 h-4" />
                <span>Generate Quiz</span>
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
};

export default QuizGenerator;
