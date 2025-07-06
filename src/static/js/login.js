document.addEventListener('DOMContentLoaded', () => {
    const loginForm = document.getElementById('loginForm');

    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;

            try {
                const response = await fetch('http://127.0.0.1:8000/login', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded'
                    },
                    body: new URLSearchParams({
                        username: username,
                        password: password,
                        grant_type: 'password'
                    })
                });

                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.detail || 'Login failed');
                }

                const data = await response.json();
                localStorage.setItem('token', data.access_token);
  // Store customer ID from login response
                localStorage.setItem('customer_id', data.customer_id);

                // Extract username from token
                const payload = JSON.parse(atob(data.access_token.split('.')[1]));
                localStorage.setItem('username', payload.sub);

                window.location.href = 'index.html';
            } catch (error) {
                alert(`Login Error: ${error.message}`);
            }
        });
    }
});