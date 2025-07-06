document.addEventListener('DOMContentLoaded', () => {
    // Utility function to escape HTML
    function escapeHTML(str) {
        if (!str) return '';
        return str.replace(/&/g, '&amp;')
                 .replace(/</g, '&lt;')
                 .replace(/>/g, '&gt;')
                 .replace(/"/g, '&quot;')
                 .replace(/'/g, '&#039;');
    }

    // Get token from localStorage
    const token = localStorage.getItem('token');
    if (!token) {
        window.location.href = 'login.html';
        return;
    }

    // Tab functionality
    const tablinks = document.querySelectorAll('.tablinks');
    const tabcontents = document.querySelectorAll('.tabcontent');

    // Activate tab based on URL parameter
    const urlParams = new URLSearchParams(window.location.search);
    const activeTab = urlParams.get('tab') || 'view';

    // Activate the requested tab
    tablinks.forEach(tab => {
        if (tab.dataset.tab === activeTab) {
            tab.classList.add('active');
        }
    });

    tabcontents.forEach(content => {
        if (content.id === activeTab) {
            content.classList.add('active');
        }
    });

    // Tab switching
    tablinks.forEach(tab => {
        tab.addEventListener('click', () => {
            // Remove active class from all tabs
            tablinks.forEach(t => t.classList.remove('active'));
            tabcontents.forEach(c => c.classList.remove('active'));

            // Add active class to clicked tab
            tab.classList.add('active');
            const tabId = tab.dataset.tab;
            document.getElementById(tabId).classList.add('active');

            // Update URL without reloading
            const newUrl = new URL(window.location);
            newUrl.searchParams.set('tab', tabId);
            window.history.replaceState({}, '', newUrl);

            // Load data for the tab if needed
            if (tabId === 'view') {
                fetchProfileView();
            } else if (tabId === 'orders') {
                fetchOrderHistory();
            } else if (tabId === 'update') {
                fetchProfileForUpdate();
            }
        });
    });

    // Fetch and display data based on active tab
    if (activeTab === 'view') {
        fetchProfileView();
    } else if (activeTab === 'orders') {
        fetchOrderHistory();
    } else if (activeTab === 'update') {
        fetchProfileForUpdate();
    }

    // Handle profile update form
    const profileForm = document.getElementById('profileForm');
    if (profileForm) {
        profileForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const name = document.getElementById('profileName').value;
            const address = document.getElementById('profileAddress').value;
            const email = document.getElementById('profileEmail').value;

            try {
                const response = await fetch('http://127.0.0.1:8000/profile/update', {
                    method: 'PATCH',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${token}`
                    },
                    body: JSON.stringify({
                        name: name,
                        delivery_address: address,
                        email: email
                    })
                });

                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.detail || 'Profile update failed');
                }

                alert('Profile updated successfully!');

                // Update the view profile tab
                fetchProfileView();
            } catch (error) {
                alert(`Error: ${error.message}`);
            }
        });
    }

    // Handle password change form
    const passwordForm = document.getElementById('passwordForm');
    if (passwordForm) {
        passwordForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const currentPassword = document.getElementById('currentPassword').value;
            const newPassword = document.getElementById('newPassword').value;
            const confirmNewPassword = document.getElementById('confirmNewPassword').value;

            if (newPassword !== confirmNewPassword) {
                alert('New passwords do not match');
                return;
            }

            try {
                const response = await fetch(' http://127.0.0.1:8000/profile/password', {
                    method: 'PATCH',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${token}`
                    },
                    body: JSON.stringify({
                        current_password: currentPassword,
                        new_password: newPassword
                    })
                });

                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.detail || 'Password change failed');
                }

                alert('Password changed successfully!');
                passwordForm.reset();
            } catch (error) {
                alert(`Error: ${error.message}`);
            }
        });
    }

    // Fetch profile data for viewing
    async function fetchProfileView() {
        try {
            const response = await fetch(' http://127.0.0.1:8000/profile/view', {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            if (!response.ok) {
                throw new Error('Failed to fetch profile data');
            }

            const profile = await response.json();
            renderProfileView(profile);
        } catch (error) {
            document.getElementById('profileView').innerHTML = `
                <div class="error">Error loading profile: ${escapeHTML(error.message)}</div>
            `;
        }
    }

    // Render profile view data
    function renderProfileView(profile) {
        const createdAt = new Date(profile.created_at).toLocaleDateString();

        document.getElementById('profileView').innerHTML = `
            <div class="profile-field">
                <strong>Name:</strong> ${escapeHTML(profile.name || 'N/A')}
            </div>
            <div class="profile-field">
                <strong>Email:</strong> ${escapeHTML(profile.email || 'N/A')}
            </div>
            <div class="profile-field">
                <strong>Address:</strong> ${escapeHTML(profile.address || 'N/A')}
            </div>
            <div class="profile-field">
                <strong>Member Since:</strong> ${escapeHTML(createdAt)}
            </div>
        `;
    }

    // Fetch profile data for update form
    async function fetchProfileForUpdate() {
        try {
            const response = await fetch('http://127.0.0.1:8000/profile/view', {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            if (!response.ok) {
                throw new Error('Failed to fetch profile data');
            }

            const profile = await response.json();
            document.getElementById('profileName').value = profile.name || '';
            document.getElementById('profileAddress').value = profile.address || '';
            document.getElementById('profileEmail').value = profile.email || '';
        } catch (error) {
            console.error('Profile fetch error:', error);
            alert('Failed to load profile data for editing');
        }
    }

    // Fetch order history
    async function fetchOrderHistory() {
        try {
            const response = await fetch('http://127.0.0.1:8000/profile/view_orders', {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            if (!response.ok) {
                throw new Error('Failed to fetch order history');
            }

            const orders = await response.json();
            renderOrderHistory(orders);
        } catch (error) {
            document.getElementById('ordersList').innerHTML = `
                <div class="error">Error loading orders: ${escapeHTML(error.message)}</div>
            `;
        }
    }

    // Render order history
    function renderOrderHistory(orders) {
        if (!orders || orders.length === 0) {
            document.getElementById('ordersList').innerHTML = '<p>No orders found.</p>';
            return;
        }

        let ordersHTML = '';
        orders.forEach(order => {
            const orderDate = new Date(order.created_at).toLocaleString();
            let itemsHTML = '';

            if (order.items && order.items.length > 0) {
                order.items.forEach(item => {
                    itemsHTML += `
                        <div class="order-item">
                            <span>${item.quantity}x ${escapeHTML(item.medicine_name)}</span>
                            <span>${escapeHTML(item.dosage || '')}</span>
                        </div>
                    `;
                });
            } else {
                itemsHTML = '<p>No items found for this order</p>';
            }

            ordersHTML += `
                <div class="order-card">
                    <div class="order-header">
                        <span>Order #${order.id}</span>
                        <span class="order-status ${order.status.toLowerCase()}">${order.status}</span>
                    </div>
                    <div class="order-details">
                        <div><strong>Date:</strong> ${orderDate}</div>
                        <div><strong>Receiver:</strong> ${escapeHTML(order.receiver_name)}</div>
                        <div><strong>Phone:</strong> ${escapeHTML(order.phone_number)}</div>
                        <div><strong>Address:</strong> ${escapeHTML(order.delivery_address)}</div>
                        <div><strong>Items Total:</strong> $${(order.total_price - order.delivery_charges).toFixed(2)}</div>
                        <div><strong>Delivery:</strong> $${order.delivery_charges.toFixed(2)}</div>
                        <div><strong>Total:</strong> $${order.total_price.toFixed(2)}</div>
                    </div>
                    <div class="order-items">
                        <strong>Items:</strong>
                        ${itemsHTML}
                    </div>
                </div>
            `;
        });

        document.getElementById('ordersList').innerHTML = ordersHTML;
    }
});