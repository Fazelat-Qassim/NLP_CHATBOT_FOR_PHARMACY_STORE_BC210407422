// profile.js - Profile Management Module
const API_BASE_URL = 'http://127.0.0.1:8000';

// DOM Elements
const profileAvatar = document.getElementById('profileAvatar');
const profileName = document.getElementById('profileName');
const profileEmail = document.getElementById('profileEmail');
const profileSince = document.getElementById('profileSince');
const viewUsername = document.getElementById('viewUsername');
const viewEmail = document.getElementById('viewEmail');
const viewPhone = document.getElementById('viewPhone');
const viewAddress = document.getElementById('viewAddress');
const viewSince = document.getElementById('viewSince');
const viewLastLogin = document.getElementById('viewLastLogin');
const viewOrders = document.getElementById('viewOrders');
const profileUsername = document.getElementById('profileUsername');
const profileEmailInput = document.getElementById('profileEmailInput');
const profilePhone = document.getElementById('profilePhone');
const profileAddress = document.getElementById('profileAddress');

// Get auth token
function getAuthToken() {
    return localStorage.getItem('pharmacy_chatbot_token');
}

// Load profile data
async function loadProfileData() {
    try {
        const token = getAuthToken();
        if (!token) throw new Error('No authentication token found');

        // Fetch profile data
        const response = await fetch(`${API_BASE_URL}/profile/me`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error('Failed to load profile data');
        }

        const profileData = await response.json();

        // Set profile info
        const userInfo = JSON.parse(localStorage.getItem('pharmacy_user_info') || '{}');
        profileName.textContent = profileData.name || userInfo.username || 'User Name';
        profileEmail.textContent = profileData.email || userInfo.email || 'user@example.com';
        profileAvatar.textContent = profileData.name?.charAt(0).toUpperCase() || userInfo.username?.charAt(0).toUpperCase() || 'U';

        // Set member since date
        const memberSince = new Date(profileData.created_at).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });
        profileSince.textContent = `Member since ${memberSince}`;

        // Set view tab info
        viewUsername.textContent = userInfo.username || 'johndoe';
        viewEmail.textContent = profileData.email || userInfo.email || 'john.doe@example.com';
        viewPhone.textContent = profileData.phone || '+1 (555) 123-4567';
        viewAddress.textContent = profileData.address || '123 Pharmacy St, Health City';
        viewSince.textContent = memberSince || 'January 15, 2023';
        viewLastLogin.textContent = 'Today at 10:30 AM'; // This would come from backend in a real app
        viewOrders.textContent = '8 orders'; // This would come from backend in a real app

        // Set form values
        profileUsername.value = userInfo.username || '';
        profileEmailInput.value = profileData.email || userInfo.email || '';
        profilePhone.value = profileData.phone || '+1 (555) 123-4567';
        profileAddress.value = profileData.address || '123 Pharmacy St, Health City';

        return profileData;
    } catch (error) {
        console.error('Profile load error:', error);
        throw error;
    }
}

// Handle profile update
async function handleProfileUpdate(e) {
    e.preventDefault();

    try {
        const token = getAuthToken();
        if (!token) throw new Error('No authentication token found');

        const formData = {
            email: document.getElementById('profileEmailInput').value,
            delivery_address: document.getElementById('profileAddress').value
        };

        // Add phone if it exists in the form
        if (document.getElementById('profilePhone')) {
            formData.phone = document.getElementById('profilePhone').value;
        }

        const response = await fetch(`${API_BASE_URL}/profile/`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(formData)
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Profile update failed');
        }

        const data = await response.json();

        // Update local storage with new info
        const userInfo = JSON.parse(localStorage.getItem('pharmacy_user_info') || '{}');
        if (formData.email) userInfo.email = formData.email;
        if (formData.phone) userInfo.phone = formData.phone;
        if (formData.delivery_address) userInfo.address = formData.delivery_address;
        localStorage.setItem('pharmacy_user_info', JSON.stringify(userInfo));

        // Update view
        viewEmail.textContent = formData.email;
        if (formData.phone) viewPhone.textContent = formData.phone;
        viewAddress.textContent = formData.delivery_address;

        return data;
    } catch (error) {
        throw new Error(error.message || 'Profile update failed');
    }
}

// Handle password change
async function handlePasswordChange(e) {
    e.preventDefault();

    try {
        const token = getAuthToken();
        if (!token) throw new Error('No authentication token found');

        const formData = {
            current_password: document.getElementById('currentPassword').value,
            new_password: document.getElementById('newPassword').value
        };

        const response = await fetch(`${API_BASE_URL}/profile/password`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(formData)
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Password change failed');
        }

        return await response.json();
    } catch (error) {
        throw new Error(error.message || 'Password change failed');
    }
}

// Load order history
async function loadOrderHistory() {
    try {
        const token = getAuthToken();
        if (!token) throw new Error('No authentication token found');

        const response = await fetch(`${API_BASE_URL}/profile/view_orders`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error('Failed to load order history');
        }

        return await response.json();
    } catch (error) {
        console.error('Order history error:', error);
        return [];
    }
}

// Setup profile tabs
function setupProfileTabs() {
    const tabs = document.querySelectorAll('.tab');
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const tabId = tab.dataset.tab;
            switchTab(tabId);
        });
    });
}

// Switch between profile tabs
function switchTab(tabId) {
    // Update active tab
    const tabs = document.querySelectorAll('.tab');
    tabs.forEach(tab => {
        if (tab.dataset.tab === tabId) {
            tab.classList.add('active');
        } else {
            tab.classList.remove('active');
        }
    });

    // Show active tab content
    const tabContents = document.querySelectorAll('.tab-content');
    tabContents.forEach(content => {
        if (content.id === `${tabId}Tab`) {
            content.classList.add('active');
        } else {
            content.classList.remove('active');
        }
    });

    // Load order history if orders tab is selected
    if (tabId === 'orders') {
        loadAndRenderOrderHistory();
    }
}

// Load and render order history
async function loadAndRenderOrderHistory() {
    const ordersContainer = document.querySelector('#ordersTab .order-history');
    if (!ordersContainer) return;

    // Show loading state
    ordersContainer.innerHTML = '<p class="text-center">Loading orders...</p>';

    try {
        const orders = await loadOrderHistory();

        if (orders.length === 0) {
            ordersContainer.innerHTML = '<div class="no-orders">No orders found</div>';
            return;
        }

        // Render orders
        ordersContainer.innerHTML = '<h3><i class="fas fa-shopping-bag"></i> Recent Orders</h3>';

        orders.forEach(order => {
            const orderCard = document.createElement('div');
            orderCard.className = 'order-card';

            // Format order date
            const orderDate = new Date(order.created_at).toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });

            // Format order status
            const statusClass = order.status === 'completed' ? 'status-completed' :
                              order.status === 'processing' ? 'status-pending' : '';

            orderCard.innerHTML = `
                <div class="order-header">
                    <div>
                        <div class="order-id">Order #${order.id}</div>
                        <div class="order-date">Placed on ${orderDate}</div>
                    </div>
                    <div class="order-status ${statusClass}">${order.status}</div>
                </div>
                <div class="order-items"></div>
                <div class="order-total">
                    <div>Total</div>
                    <div>Rs: ${order.total_price.toFixed(2)}</div>
                </div>
            `;

            // Add order items
            const itemsContainer = orderCard.querySelector('.order-items');
            order.items.forEach(item => {
                const itemElement = document.createElement('div');
                itemElement.className = 'order-item';
                itemElement.innerHTML = `
                    <div>${item.medicine_name} ${item.dosage}</div>
                    <div>${item.quantity} </div>
                `;
                itemsContainer.appendChild(itemElement);
            });

            ordersContainer.appendChild(orderCard);
        });
    } catch (error) {
        ordersContainer.innerHTML = `<div class="text-center text-danger">Error loading orders: ${error.message}</div>`;
    }
}

// Export profile functions
export default {
    loadProfileData,
    handleProfileUpdate,
    handlePasswordChange,
    setupProfileTabs,
    switchTab
};