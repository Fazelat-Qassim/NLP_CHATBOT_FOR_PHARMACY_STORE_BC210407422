// main.js - Main Application Entry Point
import auth from './auth.js';
import profile from './profile.js';

// DOM Elements
const loginBtn = document.getElementById('loginBtn');
const signupBtn = document.getElementById('signupBtn');
const showLogin = document.getElementById('showLogin');
const showSignup = document.getElementById('showSignup');
const loginForm = document.getElementById('loginForm');
const signupForm = document.getElementById('signupForm');
const profileForm = document.getElementById('profileForm');
const passwordForm = document.getElementById('passwordForm');
const startChatBtn = document.getElementById('startChatBtn');
const cancelUpdate = document.getElementById('cancelUpdate');
const dropdownMenuButton = document.getElementById('dropdownMenuButton');
const dropdownMenu = document.getElementById('dropdownMenu');
const profileLink = document.getElementById('profileLink');
const passwordLink = document.getElementById('passwordLink');
const historyLink = document.getElementById('historyLink');
const logoutLink = document.getElementById('logoutLink');
const copyTokenBtn = document.getElementById('copyTokenBtn');
const notification = document.getElementById('notification');
const notificationMessage = document.getElementById('notificationMessage');

// Pages
const pages = {
    homePage: document.getElementById('homePage'),
    loginPage: document.getElementById('loginPage'),
    signupPage: document.getElementById('signupPage'),
    profilePage: document.getElementById('profilePage'),
    passwordPage: document.getElementById('passwordPage'),
    historyPage: document.getElementById('historyPage')
};

// Initialize application
document.addEventListener('DOMContentLoaded', async () => {
    try {
        // Initialize authentication
        const isAuthenticated = auth.checkAuthStatus();

        // Show appropriate page based on auth status
        if (isAuthenticated) {
            showPage(pages.homePage);
        } else {
            showPage(pages.loginPage);
        }

        // Setup event listeners
        setupEventListeners();
        profile.setupProfileTabs();
    } catch (error) {
        console.error('Initialization error:', error);
        showNotification('Failed to initialize application', 'error');
    }
});

// Setup event listeners
function setupEventListeners() {
    // Navigation
    loginBtn.addEventListener('click', () => showPage(pages.loginPage));
    signupBtn.addEventListener('click', () => showPage(pages.signupPage));
    showLogin.addEventListener('click', (e) => {
        e.preventDefault();
        showPage(pages.loginPage);
    });
    showSignup.addEventListener('click', (e) => {
        e.preventDefault();
        showPage(pages.signupPage);
    });

    // Profile dropdown
    dropdownMenuButton.addEventListener('click', toggleDropdown);
    profileLink.addEventListener('click', (e) => {
        e.preventDefault();
        showPage(pages.profilePage);
        closeDropdown();
    });
    passwordLink.addEventListener('click', (e) => {
        e.preventDefault();
        showPage(pages.passwordPage);
        closeDropdown();
    });
    historyLink.addEventListener('click', (e) => {
        e.preventDefault();
        showPage(pages.historyPage);
        closeDropdown();
    });
    logoutLink.addEventListener('click', (e) => {
        e.preventDefault();
        auth.logout();
        showPage(pages.loginPage);
        closeDropdown();
        showNotification('You have been logged out');
    });

    // Token copy
    copyTokenBtn.addEventListener('click', copyTokenToClipboard);

    // Forms
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('loginUsername').value;
        const password = document.getElementById('loginPassword').value;

        try {
            await auth.handleLogin(username, password);
            showNotification('Login successful!');
            showPage(pages.homePage);
        } catch (error) {
            showNotification(error.message, 'error');
        }
    });

    signupForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('signupUsername').value;
        const email = document.getElementById('signupEmail').value;
        const phone = document.getElementById('signupPhone').value;
        const password = document.getElementById('signupPassword').value;
        const confirmPassword = document.getElementById('signupConfirmPassword').value;

        try {
            // Validate passwords match
            if (password !== confirmPassword) {
                throw new Error('Passwords do not match');
            }

            await auth.handleSignup(username, email, phone, password);
            showNotification('Registration successful! Please login');

            // Pre-fill login form
            document.getElementById('loginUsername').value = username;
            document.getElementById('loginPassword').value = '';
            showPage(pages.loginPage);
        } catch (error) {
            showNotification(error.message, 'error');
        }
    });

    profileForm.addEventListener('submit', async (e) => {
        try {
            await profile.handleProfileUpdate(e);
            showNotification('Profile updated successfully!');
        } catch (error) {
            showNotification(error.message, 'error');
        }
    });

    passwordForm.addEventListener('submit', async (e) => {
        try {
            await profile.handlePasswordChange(e);
            showNotification('Password changed successfully!');
            passwordForm.reset();
        } catch (error) {
            showNotification(error.message, 'error');
        }
    });

    // Start chat button
    startChatBtn.addEventListener('click', () => {
        document.querySelector('df-messenger').shadowRoot.querySelector('button').click();
    });

    // Cancel update button
    cancelUpdate.addEventListener('click', () => {
        profile.switchTab('view');
    });
}

// Show specific page and hide others
function showPage(page) {
    Object.values(pages).forEach(p => p.classList.add('hidden'));
    page.classList.remove('hidden');

    // Load profile data when showing profile page
    if (page === pages.profilePage) {
        try {
            profile.loadProfileData();
        } catch (error) {
            console.error('Profile load error:', error);
            showNotification('Failed to load profile data', 'error');
        }
    }
}

// Toggle profile dropdown
function toggleDropdown() {
    dropdownMenu.classList.toggle('show');
}

// Close profile dropdown
function closeDropdown() {
    dropdownMenu.classList.remove('show');
}

// Copy token to clipboard
function copyTokenToClipboard() {
    const token = localStorage.getItem('pharmacy_chatbot_token');
    if (token) {
        navigator.clipboard.writeText(token)
            .then(() => {
                showNotification('Token copied to clipboard!');
            })
            .catch(err => {
                console.error('Failed to copy token:', err);
                showNotification('Failed to copy token', 'error');
            });
    }
}

// Show notification
function showNotification(message, type = 'success') {
    notificationMessage.textContent = message;
    notification.className = 'notification';
    notification.classList.add(type === 'error' ? 'error' : 'success');
    notification.classList.add('show');

    setTimeout(() => {
        notification.classList.remove('show');
    }, 3000);
}