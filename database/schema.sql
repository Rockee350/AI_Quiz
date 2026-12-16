-- AI-Enhanced Quiz Generator Database Schema

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    join_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    elo_rating INTEGER DEFAULT 1200,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Quizzes table
CREATE TABLE quizzes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    topic VARCHAR(255) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    difficulty_level INTEGER DEFAULT 1 CHECK (difficulty_level >= 1 AND difficulty_level <= 5),
    score DECIMAL(5,2) DEFAULT 0.0,
    time_taken INTEGER DEFAULT 0, -- in seconds
    total_questions INTEGER DEFAULT 0,
    correct_answers INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed', 'abandoned')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Questions table
CREATE TABLE questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    quiz_id UUID NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    question_text TEXT NOT NULL,
    options JSONB, -- For MCQ options, null for other types
    correct_answer TEXT NOT NULL,
    explanation TEXT,
    type VARCHAR(20) NOT NULL CHECK (type IN ('mcq', 'true_false', 'short_answer', 'fill_blank')),
    difficulty_level INTEGER DEFAULT 1 CHECK (difficulty_level >= 1 AND difficulty_level <= 5),
    concept_node_id UUID, -- For tree structure
    order_index INTEGER NOT NULL,
    time_limit INTEGER DEFAULT 60, -- in seconds
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- User answers table
CREATE TABLE user_answers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    quiz_id UUID NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    user_answer TEXT,
    is_correct BOOLEAN DEFAULT FALSE,
    time_taken INTEGER DEFAULT 0, -- in seconds
    submitted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Topic mastery table
CREATE TABLE topic_mastery (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    topic VARCHAR(255) NOT NULL,
    mastery_score DECIMAL(5,2) DEFAULT 0.0 CHECK (mastery_score >= 0.0 AND mastery_score <= 100.0),
    questions_attempted INTEGER DEFAULT 0,
    correct_answers INTEGER DEFAULT 0,
    average_time DECIMAL(8,2) DEFAULT 0.0,
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, topic)
);

-- Badges table
CREATE TABLE badges (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    badge_type VARCHAR(50) NOT NULL,
    badge_name VARCHAR(100) NOT NULL,
    badge_description TEXT,
    earned_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, badge_type)
);

-- Leaderboard cache table
CREATE TABLE leaderboard_cache (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    global_rank INTEGER,
    global_score DECIMAL(10,2) DEFAULT 0.0,
    topic VARCHAR(255), -- NULL for global leaderboard
    topic_rank INTEGER,
    topic_score DECIMAL(10,2) DEFAULT 0.0,
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, topic)
);

-- Refresh tokens table
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_revoked BOOLEAN DEFAULT FALSE
);

-- Concept tree table for hierarchical question organization
CREATE TABLE concept_nodes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    topic VARCHAR(255) NOT NULL,
    parent_id UUID REFERENCES concept_nodes(id) ON DELETE CASCADE,
    difficulty_level INTEGER DEFAULT 1 CHECK (difficulty_level >= 1 AND difficulty_level <= 5),
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Add foreign key constraint for concept_node_id in questions table
ALTER TABLE questions ADD CONSTRAINT fk_questions_concept_node 
    FOREIGN KEY (concept_node_id) REFERENCES concept_nodes(id) ON DELETE SET NULL;

-- Indexes for performance
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_quizzes_user_id ON quizzes(user_id);
CREATE INDEX idx_quizzes_timestamp ON quizzes(timestamp);
CREATE INDEX idx_questions_quiz_id ON questions(quiz_id);
CREATE INDEX idx_questions_concept_node_id ON questions(concept_node_id);
CREATE INDEX idx_user_answers_user_id ON user_answers(user_id);
CREATE INDEX idx_user_answers_quiz_id ON user_answers(quiz_id);
CREATE INDEX idx_topic_mastery_user_id ON topic_mastery(user_id);
CREATE INDEX idx_topic_mastery_topic ON topic_mastery(topic);
CREATE INDEX idx_badges_user_id ON badges(user_id);
CREATE INDEX idx_leaderboard_cache_user_id ON leaderboard_cache(user_id);
CREATE INDEX idx_leaderboard_cache_global_rank ON leaderboard_cache(global_rank);
CREATE INDEX idx_leaderboard_cache_topic_rank ON leaderboard_cache(topic_rank);
CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_token_hash ON refresh_tokens(token_hash);
CREATE INDEX idx_concept_nodes_parent_id ON concept_nodes(parent_id);
CREATE INDEX idx_concept_nodes_topic ON concept_nodes(topic);

-- Triggers for updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_quizzes_updated_at BEFORE UPDATE ON quizzes
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert some default concept nodes
INSERT INTO concept_nodes (topic, difficulty_level, description) VALUES
('Mathematics', 1, 'Basic mathematical concepts'),
('Algebra', 2, 'Algebraic expressions and equations'),
('Calculus', 3, 'Differential and integral calculus'),
('Linear Algebra', 4, 'Vector spaces and linear transformations'),
('Statistics', 2, 'Descriptive and inferential statistics'),
('Computer Science', 1, 'Fundamental computer science concepts'),
('Programming', 2, 'Programming languages and concepts'),
('Data Structures', 3, 'Arrays, linked lists, trees, graphs'),
('Algorithms', 4, 'Sorting, searching, and optimization algorithms'),
('Machine Learning', 5, 'AI and machine learning concepts'),
('Science', 1, 'General science topics'),
('Physics', 3, 'Mechanics, thermodynamics, and quantum physics'),
('Chemistry', 2, 'Chemical reactions and molecular structures'),
('Biology', 2, 'Living organisms and biological processes');

-- Update concept hierarchy
UPDATE concept_nodes SET parent_id = (SELECT id FROM concept_nodes WHERE topic = 'Mathematics') WHERE topic IN ('Algebra', 'Calculus', 'Linear Algebra', 'Statistics');
UPDATE concept_nodes SET parent_id = (SELECT id FROM concept_nodes WHERE topic = 'Computer Science') WHERE topic IN ('Programming', 'Data Structures', 'Algorithms', 'Machine Learning');
UPDATE concept_nodes SET parent_id = (SELECT id FROM concept_nodes WHERE topic = 'Science') WHERE topic IN ('Physics', 'Chemistry', 'Biology');
