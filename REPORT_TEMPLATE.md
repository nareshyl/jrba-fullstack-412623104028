# FS_<RegisterNumber>_Report

> Complete this with your own repository/live links and actual screenshots. Keep the final report between 250 and 500 words, excluding the AI declaration.

## 1. Project Summary
I built Aadukalam Sports Arena, a full-stack sports court booking application using Flask, SQLite, HTML, CSS and JavaScript. Repository: [add your public GitHub URL]. Live application: [add your deployed URL].

## 2. Database Design
The database contains users, courts and bookings. The users and courts tables have one-to-many relationships with bookings. I used primary keys, foreign keys, UNIQUE constraints and CHECK constraints to protect data integrity.

[Insert your ER diagram and screenshot of SQL Q3 output.]

## 3. Login and Security
Passwords are stored as Werkzeug hashes, not plain text. Flask sessions use HttpOnly and SameSite=Lax cookies. Booking prices are calculated by the server so a customer cannot alter the amount by editing browser requests.

[Insert actual 401, 403 and 409 response screenshots.]

## 4. Deployment
The application reads APP_ENV, SECRET_KEY and DATABASE_PATH from environment variables. In production, the session cookie is Secure and the application refuses to start with the development secret.

[Insert host environment settings screenshot with SECRET_KEY hidden and live /api/health screenshot. Explain your host's database persistence behaviour.]

## 5. Bug Fix Summary
[Write 2–4 lines about the hardest bug you personally investigated, how you reproduced it, and which test proved the fix.]

[Insert screenshot of your passing GitHub Actions run.]

## 6. Next Improvements
I would add a persistent production database and email booking confirmations. I would also add payment integration and staff reporting.

## 7. AI Use Declaration
I used [name the AI assistant] to explain concepts, review selected code and suggest tests. I tested the suggestions locally and changed [describe one real change you made after testing].
