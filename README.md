
# Lab Equipment Inventory Manager

## Project Overview
The Lab Equipment Inventory Manager is a web-based application developed to manage laboratory equipment efficiently. It helps an administrator maintain equipment records, monitor equipment conditions, manage borrowers, and track equipment issues and returns.

## Technologies Used
- Frontend: HTML, CSS
- Backend: Python Flask
- Database: MySQL
- Development Environment: Visual Studio Code

## Main Features
1. Admin Login
2. Dashboard with inventory statistics
3. Laboratory Management
4. Equipment Management
5. Equipment Search and Filtering
6. Borrower Management
7. Equipment Issue and Return Management
8. Equipment Condition Tracking
9. Inventory Reports
10. Overdue Equipment Tracking

## User Role
The application provides access to a single administrator who manages all inventory operations.

## Database
The application uses MySQL with the following tables:
- admin
- laboratories
- equipment
- borrowers
- issue_records

## How to Run the Project

1. Install Python and MySQL.
2. Install the required packages:

   pip install -r requirements.txt

3. Configure the database credentials in the .env file.
4. Create the database and required tables in MySQL.
5. Run the application:

   python app.py

6. Open the browser and visit:

   http://127.0.0.1:5000
