# ITE370 Secure System - XAMPP Setup

## 1. Database Setup (XAMPP MySQL)

1. Start **XAMPP** → Start **Apache** and **MySQL**
2. Open **phpMyAdmin** (http://localhost/phpmyadmin)
3. Click **Import** tab
4. Choose file: `database.sql` from this project folder
5. Click **Go** to run the SQL

**Or** copy-paste the contents of `database.sql` into the **SQL** tab and execute.

## 2. Default Credentials (Encrypted in DB)

| Role | Username/Email | Password |
|------|----------------|----------|
| **Admin** | `admin` | `admin123` |
| **User** | `user@example.com` | `user123` |

**Change these after first login!**

### Reset admin (if you can't login after changing credentials)

Run this in phpMyAdmin SQL tab to reset admin to default and remove duplicates:

```sql
USE flask_secure_system;
DELETE FROM admins;
INSERT INTO admins (username, password) VALUES (
    'gAAAAABps_xawzBFtJOAWFlXcyH3TUmo5CX9S6zu60EgJb3cHYPz9NX4EzZnb56l7nEeMfkJuAZeOrhkeIpFrSbqhMSiKGJy3A==',
    'scrypt:32768:8:1$qk9BD1nSs9q0Yvbw$614dfcb7c79c17beb24b907960073639ec87d1bf51eef369c9a225cae97c53ac6a17bd19e957c3a1937f95a780deab7dc52c920245ed8eec2889e80327cb2f53'
);
```

Then login with `admin` / `admin123`. Keep only one admin row to avoid conflicts.

## 3. Python Dependencies

```bash
pip install -r requirements.txt
```

## 4. Run the Application

```bash
python main.py
```

Then open: **http://127.0.0.1:5000**

## 5. Security Features Implemented

- **Input sanitization**: All form inputs sanitized (html.escape)
- **Prepared statements**: All SQL uses parameterized queries (%s)
- **Passwords**: 8+ chars, alphanumeric, hashed (scrypt)
- **Email**: Unique per user
- **Data encryption**: User/admin names, emails encrypted at rest
- **Default credentials**: Stored encrypted in DB, decrypted on login
