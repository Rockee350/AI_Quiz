# AI-Enhanced Quiz Generator

A modern, full-stack web platform that allows students to generate AI-powered quizzes, take them, and track their learning progress with comprehensive analytics.

## 🚀 Features

### Core Functionality
- **AI-Powered Quiz Generation**: Create quizzes from topics, text content, or uploaded files using Google Gemini AI
- **Multiple Question Types**: Support for MCQ, True/False, Short Answer, and Fill in the Blank questions
- **Adaptive Difficulty**: Dynamic programming-based algorithm that adjusts difficulty based on performance
- **Real-time Quiz Interface**: One question at a time with timer and progress tracking
- **Comprehensive Analytics**: Performance tracking, topic mastery, and learning recommendations

### User Experience
- **Modern UI/UX**: Clean, responsive design with dark/light mode toggle
- **Gamification**: Badge system, leaderboards, and streak tracking
- **Personalized Learning**: AI-generated recommendations based on performance
- **Progress Tracking**: Detailed analytics with charts and trends

### Technical Features
- **Secure Authentication**: JWT with refresh tokens
- **File Upload Support**: PDF and text file processing
- **Real-time Updates**: Live progress tracking and notifications
- **Responsive Design**: Works on desktop and mobile devices

## 🏗️ Architecture

### Backend (FastAPI + Python)
- **Framework**: FastAPI with async/await support
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: JWT with refresh token rotation
- **AI Integration**: Google Gemini API for question generation
- **File Processing**: PyMuPDF for PDF text extraction
- **Algorithms**: Tree structures, queues, and dynamic programming for quiz flow

### Frontend (React + TypeScript)
- **Framework**: React 18 with TypeScript
- **Styling**: Tailwind CSS with custom dark mode
- **Charts**: Recharts for analytics visualization
- **State Management**: React Context for auth and theme
- **HTTP Client**: Axios with automatic token refresh

### Database Schema
- **Users**: Authentication and profile data
- **Quizzes**: Quiz metadata and results
- **Questions**: Individual questions with options and explanations
- **User Answers**: Answer tracking and performance data
- **Topic Mastery**: Learning progress by topic
- **Badges**: Gamification system
- **Leaderboards**: Global and topic-specific rankings

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.10+
- Node.js 16+
- PostgreSQL 12+
- Google Gemini API key

### Backend Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd AI-Quiz
   ```

2. **Create virtual environment**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Setup environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Setup database**
   ```bash
   # Create PostgreSQL database
   createdb ai_quiz
   
   # Run database migrations
   psql -d ai_quiz -f ../database/schema.sql
   ```

6. **Start the backend server**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

### Frontend Setup

1. **Install dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Start the development server**
   ```bash
   npm start
   ```

3. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the backend directory:

```env
# Database
DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@localhost:5432/ai_quiz

# JWT Secrets (generate strong secrets for production)
JWT_SECRET_KEY=your-super-secret-jwt-key
JWT_REFRESH_SECRET_KEY=your-super-secret-refresh-key

# Google Gemini AI
GEMINI_API_KEY=your-google-gemini-api-key

# CORS
FRONTEND_URL=http://localhost:3000

# App Settings
APP_NAME=AI-Enhanced Quiz Generator
DEBUG=true
```

### Google Gemini API Setup

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Add the key to your `.env` file

## 📊 Key Algorithms

### Adaptive Difficulty Algorithm
Uses dynamic programming with multi-factor scoring:
- **Accuracy (40%)**: Recent performance on questions
- **Time Efficiency (20%)**: Speed of answering
- **Topic Mastery (25%)**: Historical performance in topic
- **Streak Bonus (15%)**: Consecutive correct answers

### Quiz Flow Management
- **Tree Structure**: Hierarchical concept organization
- **Queue System**: Question sequencing with deque
- **One-at-a-time**: Progressive question delivery

### Analytics Engine
- **Performance Tracking**: Accuracy, time, and difficulty trends
- **Topic Mastery**: Learning progress by subject
- **Recommendations**: AI-powered learning suggestions

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/ -v
```

### Frontend Tests
```bash
cd frontend
npm test
```

## 📱 Usage

### For Students

1. **Sign Up**: Create an account with email and password
2. **Generate Quiz**: Choose from topic, content, or file upload
3. **Take Quiz**: Answer questions one at a time with timer
4. **Review Results**: See explanations and performance breakdown
5. **Track Progress**: View analytics and learning recommendations
6. **Compete**: Check leaderboards and earn badges

### For Educators

1. **Content Upload**: Upload educational materials as PDFs
2. **Topic-Based Quizzes**: Generate quizzes on specific subjects
3. **Performance Monitoring**: Track student progress and analytics
4. **Adaptive Learning**: System adjusts difficulty automatically

## 🎯 API Endpoints

### Authentication
- `POST /api/auth/signup` - User registration
- `POST /api/auth/login` - User login
- `POST /api/auth/refresh` - Token refresh
- `POST /api/auth/logout` - User logout

### Quiz Management
- `POST /api/quiz/generate` - Generate new quiz
- `POST /api/quiz/generate-from-file` - Generate from file upload
- `GET /api/quiz/{id}/next` - Get next question
- `POST /api/quiz/{id}/submit` - Submit answer
- `GET /api/quiz/{id}/results` - Get quiz results

### Analytics
- `GET /api/analytics/dashboard` - Dashboard data
- `GET /api/analytics/recommendations` - Learning recommendations
- `GET /api/analytics/topic-mastery` - Topic performance

### User Management
- `GET /api/user/profile` - User profile
- `GET /api/user/history` - Quiz history
- `GET /api/user/badges` - Earned badges

### Leaderboards
- `GET /api/leaderboard/global` - Global leaderboard
- `GET /api/leaderboard/topic/{topic}` - Topic leaderboard

## 🚀 Deployment

### Backend Deployment
1. Set up PostgreSQL database
2. Configure environment variables
3. Deploy using Docker or cloud platform
4. Run database migrations

### Frontend Deployment
1. Build the React app: `npm run build`
2. Deploy to static hosting (Vercel, Netlify, etc.)
3. Configure API endpoints

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the API documentation at `/docs`
- Review the test files for usage examples

## 🔮 Future Enhancements

- **Multi-language Support**: Internationalization
- **Advanced Analytics**: Machine learning insights
- **Collaborative Features**: Group quizzes and competitions
- **Mobile App**: React Native version
- **Integration**: LMS and educational platform integration
- **Advanced AI**: More sophisticated question generation
- **Real-time Features**: Live quiz sessions
- **Content Management**: Rich text editor for content creation
