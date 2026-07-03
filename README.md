# Typing Speed Test Application

A web-based typing speed test application built with Flask, where users can register, login, take typing tests, and track their performance metrics.

## Features

- **User Authentication**: Secure registration and login with password hashing
- **Typing Test**: Real-time typing test with WPM and accuracy calculations
- **Performance Tracking**: Save and view historical typing test results
- **Dashboard**: Quick access to all main features
- **Results Management**: View all your previous test results

## Project Structure

```
Typing-Speed-Test/
├── app.py                 # Main Flask application
├── database.db           # SQLite database (auto-created)
├── instance/             # Flask instance folder
├── static/
│   ├── script.js         # JavaScript for typing test logic
│   ├── style.css         # CSS styling
│   └── chart.js          # Chart library for visualizations
└── templates/
    ├── login.html        # Login page
    ├── register.html     # Registration page
    ├── dashboard.html    # Main dashboard
    ├── test.html         # Typing test page
    └── result.html       # Results display page
```

## Setup Instructions

### Prerequisites
- Python 3.7+
- pip (Python package manager)

### Installation

1. **Navigate to the project directory**:
   ```bash
   cd "C:\Users\Abhishek\OneDrive\Desktop\Typing-Speed-Test"
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   ```

3. **Activate the virtual environment**:
   - On Windows (PowerShell):
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - On Windows (CMD):
     ```cmd
     .venv\Scripts\activate.bat
     ```
   - On Mac/Linux:
     ```bash
     source .venv/bin/activate
     ```

4. **Install dependencies**:
   ```bash
   pip install flask werkzeug
   ```

## Running the Application

1. **Ensure your virtual environment is activated** (see setup step 3)

2. **Run the Flask application**:
   ```bash
   python app.py
   ```

3. **Open your browser** and go to:
   ```
   http://localhost:5000
   ```

## Usage Guide

### 1. Registration
- Click on the **Register** link
- Enter a unique username and password
- Passwords are securely hashed and stored
- Submit to create your account

### 2. Login
- Enter your username and password
- Click **Login**
- You'll be redirected to the dashboard

### 3. Typing Test
- Click **Start Test** from the dashboard
- You'll see a passage to type
- Start typing - the timer begins automatically
- The app calculates:
  - **WPM**: Words per minute (calculated in real-time)
  - **Accuracy**: Percentage of correct characters typed

### 4. Save Results
- After typing the passage, click **Submit**
- Your WPM and accuracy are saved to your profile
- You can view all previous results in the **Results** section

### 5. View Results
- Click **Results** from the dashboard
- See all your historical typing test attempts
- Track your improvement over time

### 6. Logout
- Click **Logout** to exit your account
- Your session will be cleared

## Security Features

✅ **Password Hashing**: All passwords are hashed using industry-standard algorithms (werkzeug)  
✅ **Session Management**: Secure session handling to prevent unauthorized access  
✅ **Input Validation**: Username and password validation  
✅ **SQL Injection Prevention**: Parameterized queries protect against attacks  
✅ **Duplicate Prevention**: Usernames must be unique  
✅ **Session Verification**: Protected routes require active login

## Recent Improvements

- **Password Security**: Implemented cryptographic password hashing
- **Validation**: Added input validation and error checking
- **Error Handling**: Protected against edge cases (empty inputs, division by zero)
- **Session Protection**: Added session checks on protected routes
- **Improved Calculations**: Better WPM calculation with proper word splitting

## Database Structure

### Users Table
- `id`: Unique identifier
- `username`: Unique username
- `password`: Hashed password

### Results Table
- `id`: Unique identifier
- `username`: Username of test taker
- `wpm`: Words per minute score
- `accuracy`: Accuracy percentage

## Troubleshooting

### "ModuleNotFoundError: No module named 'flask'"
- Ensure virtual environment is activated
- Run: `pip install flask werkzeug`

### "Address already in use"
- Another application is using port 5000
- Change the port in app.py: `app.run(debug=True, port=5001)`

### Database errors
- Delete `database.db` to reset the database
- The app will automatically recreate it on startup

### Login fails
- Ensure your username and password are correct
- Check that your account was successfully registered

## Development Notes

- **Debug Mode**: Currently enabled in app.py (`debug=True`)
- **Database**: SQLite is used for simplicity; consider PostgreSQL for production
- **Secret Key**: Should be stored in environment variables for production
- **Port**: Default is 5000; change in app.py if needed

## Future Enhancements

- Graph visualization of typing progress
- Leaderboard rankings
- Different difficulty levels
- Practice mode vs. competition mode
- Email notifications
- Dark mode theme

## Support

For issues or questions, review the code comments or check the console output when running the application.

---

**Enjoy your typing speed test! 🚀**
