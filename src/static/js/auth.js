// Utility functions
function escapeHTML(str) {
    return str.replace(/&/g, '&amp;')
             .replace(/</g, '&lt;')
             .replace(/>/g, '&gt;')
             .replace(/"/g, '&quot;')
             .replace(/'/g, '&#039;');
}

function truncateToken(token) {
    if (token && token.length > 20) {
        return token.substring(0, 10) + '...' + token.substring(token.length - 10);
    }
    return token;
}

/*function copyToken() {
    const token = localStorage.getItem('token');
    if (token) {
        navigator.clipboard.writeText(token).then(() => {
            alert('Token copied to clipboard!');
        }).catch(err => {
            console.error('Failed to copy token: ', err);
            alert('Failed to copy token. Please try again.');
        });
    }
}
*/
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    window.location.href = 'index.html';
}

// ... existing utility functions ...

function renderAuthSection() {
    const authSection = document.getElementById('authSection');
    if (!authSection) return;

    const username = localStorage.getItem('username');
    const customerId = localStorage.getItem('customer_id');

    if (username && customerId) {
        authSection.innerHTML = `
            <div class="user-info">
                <div class="user-icon">👤</div>
                <div class="user-details">
                    <span class="username">${escapeHTML(username)}</span>
                    <div class="customer-id-display">
                        <span class="id-text">Customer ID: ${escapeHTML(customerId)}</span>
                    </div>
                </div>
                <div class="dropdown">
                    <button class="dropdown-toggle">▼</button>
                    <div class="dropdown-menu">
                        <a href="profile.html?tab=view">View Profile</a>
                        <a href="profile.html?tab=update">Update Profile</a>
                        <a href="profile.html?tab=password">Change Password</a>
                        <a href="profile.html?tab=orders">Order History</a>
                        <a href="index.html">Home</a>
                        <a href="#" id="logoutLink">Logout</a>
                    </div>
                </div>
            </div>
        `;

        document.getElementById('logoutLink').addEventListener('click', logout);

    } else {
        authSection.innerHTML = `
            <div class="auth-buttons">
                <button class="btn btn-primary" id="loginBtn">Login</button>
                <button class="btn btn-secondary" id="signupBtn">Sign Up</button>
            </div>
        `;

        document.getElementById('loginBtn')?.addEventListener('click', () => {
            window.location.href = 'login.html';
        });

        document.getElementById('signupBtn')?.addEventListener('click', () => {
            window.location.href = 'signup.html';
        });
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', renderAuthSection);