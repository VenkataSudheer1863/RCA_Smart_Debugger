# Digital Loan Origination System (LOS)

An enterprise-grade **Loan Origination System** for retail banking, featuring a comprehensive loan application, approval, and management platform. Built with **FastAPI** backend and **React** frontend.

## 🎯 Overview

This Proof of Concept (POC) demonstrates a complete digital banking solution that handles:
- Customer onboarding and account management
- Know Your Customer (KYC) verification
- Credit scoring and analysis
- Loan application and processing
- EMI (Equated Monthly Installment) calculation and tracking
- Payment management and processing
- Regulatory reporting and compliance

## ⚙️ Tech Stack

### Backend
- **Framework**: FastAPI 0.104.1
- **Server**: Uvicorn
- **Database**: SQLAlchemy 2.0.23 with SQLite
- **Authentication**: JWT (python-jose with cryptography)
- **Password Security**: bcrypt 4.0.1
- **Configuration**: python-dotenv

### Frontend
- **Framework**: React 18.2.0
- **Build Tool**: Vite 5.0.0
- **Routing**: React Router DOM 6.20.0
- **HTTP Client**: Axios 1.6.2
- **Styling**: CSS3

## 📁 Project Structure

```
RCA_Sample/
├── backend/                    # FastAPI backend application
│   ├── app/
│   │   ├── auth/              # Authentication & authorization
│   │   ├── core/              # Core business logic
│   │   ├── credit/            # Credit scoring module
│   │   ├── customers/         # Customer management
│   │   ├── database/          # Database configuration
│   │   ├── kyc/               # Know Your Customer verification
│   │   ├── loans/             # Loan processing
│   │   ├── notifications/     # Notification system
│   │   ├── payments/          # Payment management
│   │   ├── reporting/         # Regulatory reports
│   │   ├── shared/            # Shared utilities
│   │   └── main.py            # Application entry point
│   ├── requirements.txt        # Python dependencies
│   ├── seed_data.py           # Sample data for testing
│   ├── .env                   # Environment variables
│   └── los.db                 # SQLite database
├── frontend/                   # React frontend application
│   ├── src/
│   │   ├── components/        # Reusable UI components
│   │   ├── context/           # React context (Auth, etc.)
│   │   ├── pages/             # Page components
│   │   ├── services/          # API services
│   │   ├── App.jsx            # Main App component
│   │   ├── main.jsx           # Entry point
│   │   └── index.css          # Global styles
│   ├── package.json           # Node dependencies
│   ├── vite.config.js         # Vite configuration
│   └── index.html             # HTML template
├── debug_loans.py             # Debugging utility script
└── README.md                  # This file
```

## 🚀 Getting Started

### Prerequisites
- Python 3.8+ (for backend)
- Node.js 16+ (for frontend)
- SQLite (included with Python)

### Backend Setup

1. **Navigate to backend directory**
   ```bash
   cd backend
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   # Edit .env file with your settings
   # Example .env content:
   DATABASE_URL=sqlite:///los.db
   SECRET_KEY=your-secret-key-here
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   ```

5. **Load seed data (optional)**
   ```bash
   python seed_data.py
   ```

6. **Run the backend server**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   The API will be available at `http://localhost:8000`
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`

### Frontend Setup

1. **Open new terminal and navigate to frontend directory**
   ```bash
   cd frontend
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Start development server**
   ```bash
   npm run dev
   ```
   The application will be available at `http://localhost:5173` (or the port Vite specifies)

4. **Build for production**
   ```bash
   npm run build
   ```

## 🔑 Key Features

### 1. Authentication & Authorization
- User registration and login
- JWT-based token authentication
- Role-based access control (Admin, Officer, Customer)
- Secure password hashing with bcrypt

### 2. Customer Management
- Customer profile creation and updates
- Customer information verification
- Account status tracking

### 3. KYC (Know Your Customer)
- KYC document submission
- Verification workflow
- Compliance tracking

### 4. Credit Scoring
- Credit score calculation
- Credit analysis and assessment
- Risk evaluation

### 5. Loan Processing
- Loan application submission
- Loan approval workflow
- EMI schedule generation
- Loan status tracking

### 6. Payment Management
- Payment processing and recording
- Payment history tracking
- EMI payment management

### 7. Reporting
- Regulatory compliance reports
- Loan portfolio analysis
- Payment tracking reports

## 📊 Database Models

The system includes the following core entities:
- **User**: System users with authentication
- **Customer**: Retail banking customers
- **KYCRecord**: Customer verification records
- **CreditScore**: Credit assessment data
- **Loan**: Loan application and status
- **EMISchedule**: Monthly payment schedules
- **Payment**: Payment transactions
- **Report**: Regulatory and operational reports

## 🔧 API Endpoints

### Authentication
- `POST /auth/register` - Register new user
- `POST /auth/login` - Login user
- `POST /auth/refresh` - Refresh access token

### Customers
- `GET /customers/me` - Get current customer profile
- `POST /customers` - Create new customer
- `GET /customers/{id}` - Get customer details
- `PUT /customers/{id}` - Update customer

### KYC
- `POST /kyc/submit` - Submit KYC documents
- `GET /kyc/{customer_id}` - Get KYC status
- `POST /kyc/verify` - Verify KYC (admin)

### Loans
- `POST /loans/apply` - Apply for loan
- `GET /loans` - List customer loans
- `GET /loans/all` - List all loans (admin)
- `GET /loans/{id}` - Get loan details
- `POST /loans/{id}/approve` - Approve loan (officer)
- `POST /loans/{id}/reject` - Reject loan (officer)

### Payments
- `POST /payments/process` - Process payment
- `GET /payments/history` - Get payment history
- `GET /payments/schedule/{loan_id}` - Get EMI schedule

### Reporting
- `GET /reports` - Get available reports
- `POST /reports/generate` - Generate custom report

## 🧪 Debugging

### Debug Script
Use the provided `debug_loans.py` script to test API functionality:

```bash
python debug_loans.py
```

This script:
- Authenticates as admin
- Retrieves all loans
- Displays loan details and status

### API Documentation
Access interactive API documentation while the server is running:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📝 Configuration

### Environment Variables

Create a `.env` file in the `backend` directory:

```env
# Database
DATABASE_URL=sqlite:///los.db

# JWT Configuration
SECRET_KEY=your-super-secret-key-change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS Configuration
CORS_ORIGINS=["http://localhost:5173", "http://localhost:3000"]

# SMTP Configuration (for email notifications)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

## 🔐 Security Considerations

- Always use strong `SECRET_KEY` in production
- Use HTTPS in production environment
- Implement rate limiting for API endpoints
- Regularly update dependencies
- Use environment variables for sensitive data
- Implement proper CORS settings
- Validate and sanitize all user inputs

## 📦 Dependencies

### Backend Dependencies
- FastAPI - Modern web framework
- Uvicorn - ASGI server
- SQLAlchemy - ORM and SQL toolkit
- Python-Jose - JWT implementation
- Passlib + Bcrypt - Password hashing
- Pydantic - Data validation

### Frontend Dependencies
- React - UI library
- Vite - Build tool
- React Router - Client-side routing
- Axios - HTTP client

## 🤝 Contributing

1. Create a new branch for your feature
2. Make your changes
3. Test thoroughly
4. Submit a pull request

## 📄 License

This POC is provided as-is for demonstration purposes.

## 📞 Support

For issues or questions, please contact the development team.

---

**Last Updated**: April 2026  
**Version**: 1.0.0  
**Status**: Proof of Concept (POC)
