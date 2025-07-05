// auth.js - Authentication Module
const API_BASE_URL = 'http://127.0.0.1:8000';
const ACCESS_TOKEN_KEY = 'pharmacy_chatbot_token';
const USER_INFO_KEY = 'pharmacy_user_info';

// DOM Elements
const authButtons = document.getElementById('authButtons');
const userHeader = document.getElementById('userHeader');
const userAvatar = document.getElementById('userAvatar');
const username = document.getElementById('username');
const authToken = document.getElementById('authToken');

// Check authentication status
function checkAuthStatus() {
    const token = localStorage.getItem(ACCESS_TOKEN_KEY);
    const userInfo = JSON.parse(localStorage.getItem(USER_INFO_KEY) || '{}');

    if (token && userInfo.username) {
        showAuthenticatedUI(userInfo, token);
        return true;
    } else {
        showUnauthenticatedUI();
        return false;
    }
}

// Show UI for authenticated user
function showAuthenticatedUI(userInfo, token) {
    authButtons.classList.add('hidden');
    userHeader.classList.remove('hidden');

    // Set user info
    username.textContent = userInfo.username;
    userAvatar.textContent = userInfo.username.charAt(0).toUpperCase();
    authToken.textContent = `Bearer ${token}`;
}

// Show UI for unauthenticated user
function showUnauthenticatedUI() {
    authButtons.classList.remove('hidden');
    userHeader.classList.add('hidden');
}

// Login handler
async function handleLogin(username, password) {
    try {
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);
        formData.append('grant_type', 'password');

        const response = await fetch(`${API_BASE_URL}/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Login failed');
        }

        const data = await response.json();

        // Save token and user info
        localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token);

        // Get user profile data
        const userResponse = await fetch(`${API_BASE_URL}/profile/me`, {
            headers: {
                'Authorization': `Bearer ${data.access_token}`
            }
        });

        if (!userResponse.ok) {
            throw new Error('Failed to fetch user profile');
        }

        const userData = await userResponse.json();

        // Save user info
        const userInfo = {
            id: userData.id,
            username: username,
            email: userData.email,
            name: userData.name,
            address: userData.address,
            phone: userData.phone
        };
        localStorage.setItem(USER_INFO_KEY, JSON.stringify(userInfo));

        // Update UI immediately
        showAuthenticatedUI(userInfo, data.access_token);

        return userInfo;
    } catch (error) {
        throw new Error(error.message || 'Login failed. Please check your credentials.');
    }
}

// Signup handler
async function handleSignup(username, email, phone, password) {
    try {
        const response = await fetch(`${API_BASE_URL}/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                username,
                email,
                phone,
                password
            })
        });

        if (!response.ok) {
            const errorData = await response.json();
            const errorMessage = errorData.detail || 'Signup failed';
            // Handle duplicate entry errors
            if (errorMessage.includes('Duplicate entry')) {
                if (errorMessage.includes('username')) {
                    throw new Error('Username already exists');
                } else if (errorMessage.includes('email')) {
                    throw new Error('Email already exists');
                } else if (errorMessage.includes('phone')) {
                    throw new Error('Phone number already exists');
                }
            }
            throw new Error(errorMessage);
        }

        const data = await response.json();
        return data;
    } catch (error) {
        throw new Error(error.message || 'Signup failed. Please try again.');
    }
}

// Logout user
function logout() {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(USER_INFO_KEY);
    showUnauthenticatedUI();
}

// Export authentication functions
export default {
    checkAuthStatus,
    handleLogin,
    handleSignup,
    logout
};