"""
Firebase Authentication module for the Rural Health-Camp Logistics Agent.
Uses Firebase Auth REST API for email/password authentication.
"""

import requests
import streamlit as st

# ── Firebase Configuration ──────────────────────────────────────────
FIREBASE_CONFIG = {
    "apiKey": "AIzaSyAwcBbXMc-Way_AeGzG4WXlwz44f5r8P_o",
    "authDomain": "rural-health-camp-logistics.firebaseapp.com",
    "projectId": "rural-health-camp-logistics",
    "storageBucket": "rural-health-camp-logistics.firebasestorage.app",
    "messagingSenderId": "359660723953",
    "appId": "1:359660723953:web:d9d836ccfb8b90f192d350",
    "measurementId": "G-7493TY56P6",
}

FIREBASE_AUTH_URL = "https://identitytoolkit.googleapis.com/v1/accounts"


def sign_up(email: str, password: str) -> dict:
    """
    Create a new user with email and password.
    Returns dict with 'idToken', 'email', 'localId' on success,
    or dict with 'error' key on failure.
    """
    url = f"{FIREBASE_AUTH_URL}:signUp?key={FIREBASE_CONFIG['apiKey']}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        data = resp.json()
        if "error" in data:
            return {"error": data["error"]["message"]}
        return data
    except requests.RequestException as e:
        return {"error": str(e)}


def sign_in(email: str, password: str) -> dict:
    """
    Sign in with email and password.
    Returns dict with 'idToken', 'email', 'localId', 'displayName' on success,
    or dict with 'error' key on failure.
    """
    url = f"{FIREBASE_AUTH_URL}:signInWithPassword?key={FIREBASE_CONFIG['apiKey']}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        data = resp.json()
        if "error" in data:
            return {"error": data["error"]["message"]}
        return data
    except requests.RequestException as e:
        return {"error": str(e)}


def reset_password(email: str) -> dict:
    """
    Send a password reset email.
    Returns dict with 'email' on success, or dict with 'error' key on failure.
    """
    url = f"{FIREBASE_AUTH_URL}:sendOobCode?key={FIREBASE_CONFIG['apiKey']}"
    payload = {
        "requestType": "PASSWORD_RESET",
        "email": email,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        data = resp.json()
        if "error" in data:
            return {"error": data["error"]["message"]}
        return data
    except requests.RequestException as e:
        return {"error": str(e)}


def get_user_info(id_token: str) -> dict:
    """
    Get user account info from the ID token.
    """
    url = f"{FIREBASE_AUTH_URL}:lookup?key={FIREBASE_CONFIG['apiKey']}"
    payload = {"idToken": id_token}
    try:
        resp = requests.post(url, json=payload, timeout=10)
        data = resp.json()
        if "error" in data:
            return {"error": data["error"]["message"]}
        if "users" in data and len(data["users"]) > 0:
            return data["users"][0]
        return {"error": "No user data found"}
    except requests.RequestException as e:
        return {"error": str(e)}


# ── Error Message Mapping ───────────────────────────────────────────
ERROR_MESSAGES = {
    "EMAIL_NOT_FOUND": "No account found with this email address.",
    "INVALID_PASSWORD": "Incorrect password. Please try again.",
    "INVALID_LOGIN_CREDENTIALS": "Invalid email or password. Please try again.",
    "USER_DISABLED": "This account has been disabled.",
    "EMAIL_EXISTS": "An account with this email already exists.",
    "WEAK_PASSWORD": "Password must be at least 6 characters.",
    "INVALID_EMAIL": "Please enter a valid email address.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many failed attempts. Please try again later.",
    "MISSING_PASSWORD": "Please enter a password.",
    "MISSING_EMAIL": "Please enter an email address.",
}


def friendly_error(error_code: str) -> str:
    """Convert Firebase error codes to user-friendly messages."""
    # Firebase errors sometimes have extra details after ":"
    code = error_code.split(":")[0].strip() if ":" in error_code else error_code.strip()
    return ERROR_MESSAGES.get(code, f"Authentication error: {error_code}")
