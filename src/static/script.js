document.addEventListener("DOMContentLoaded", function() {

  // ---------- Global API Base URL ----------
  const API_BASE = "https://quagga-key-weekly.ngrok-free.app"; // Replace with your actual API base URL

  // ---------- Authentication Page Code (For auth.html) ----------
  const loginContainer = document.getElementById("loginFormContainer");
  const regContainer = document.getElementById("regFormContainer");

  if (loginContainer && regContainer) {
    // Show login form by default
    loginContainer.style.display = "block";
    regContainer.style.display = "none";

    document.getElementById("switchToRegister").addEventListener("click", function(e) {
      e.preventDefault();
      loginContainer.style.display = "none";
      regContainer.style.display = "block";
    });

    document.getElementById("switchToLogin").addEventListener("click", function(e) {
      e.preventDefault();
      regContainer.style.display = "none";
      loginContainer.style.display = "block";
    });

    // Handle Login Form Submission
    const loginForm = document.getElementById("loginForm");
    loginForm.addEventListener("submit", async function(e) {
      e.preventDefault();
      const username = document.getElementById("loginUsername").value;
      const password = document.getElementById("loginPassword").value;
      try {
        const response = await fetch(API_BASE + "/login", {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({ username, password })
        });
        const data = await response.json();
        if (response.ok) {
          localStorage.setItem("access_token", data["access_token"]);
          document.getElementById("loginMessage").innerText = "Sign In successful!";
          window.location.href = "dashboard.html";
        } else {
          document.getElementById("loginMessage").innerText = data.detail || "Sign In failed.";
        }
      } catch (error) {
        document.getElementById("loginMessage").innerText = "Error: " + error;
      }
    });

    // Handle Registration Form Submission
    const regForm = document.getElementById("regForm");
    regForm.addEventListener("submit", async function(e) {
      e.preventDefault();
      const username = document.getElementById("regUsername").value;
      const email = document.getElementById("regEmail").value;
      const phone = document.getElementById("regPhone").value;
      const password = document.getElementById("regPassword").value;
      const confirmPassword = document.getElementById("regConfirmPassword").value;
      if (password !== confirmPassword) {
        document.getElementById("regMessage").innerText = "Passwords do not match.";
        return;
      }
      const regPayload = { username, email, phone, password };
      try {
        const response = await fetch(API_BASE + "/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(regPayload)
        });
        const data = await response.json();
        if (response.ok) {
          document.getElementById("regMessage").innerText = "Registration successful. Your customer ID: " + data["customer_id"];
        } else {
          document.getElementById("regMessage").innerText = data.detail || "Registration failed.";
        }
      } catch (error) {
        document.getElementById("regMessage").innerText = "Error: " + error;
      }
    });
  }
  // ---------- End Authentication Code ----------


  // ---------- Dashboard Page Code (For dashboard.html) ----------
  if (document.body.contains(document.getElementById("logoutDashboard"))) {

    // Dashboard Navigation
    const dashboardLinks = document.querySelectorAll("[data-section]");
    dashboardLinks.forEach(link => {
      link.addEventListener("click", function(e) {
        e.preventDefault();
        const sectionID = link.getAttribute("data-section");
        document.querySelectorAll(".dashboard-section").forEach(sec => {
          sec.style.display = (sec.id === sectionID) ? "block" : "none";
        });
      });
    });

    // Logout handler for Dashboard
    document.getElementById("logoutDashboard").addEventListener("click", function() {
      localStorage.removeItem("access_token");
      window.location.href = "auth.html";
    });

    // Helper function for API Requests
    async function apiRequest(url, options = {}) {
      try {
        const token = localStorage.getItem("access_token");
        const headers = options.headers || {};
        if (token) {
          headers["Authorization"] = `Bearer ${token}`;
        }
        headers["Content-Type"] = "application/json";
        options.headers = headers;
        const response = await fetch(API_BASE + url, options);
        if (!response.ok) {
          const errorData = await response.json();
          throw new Error(errorData.detail || "API error");
        }
        return await response.json();
      } catch (err) {
        console.error("API Request Error:", err);
        throw err;
      }
    }

    // Load Profile Data into Dashboard (View and Update Sections)
    async function loadProfile() {
      try {
        const data = await apiRequest("/profile/me", { method: "GET" });
        // Fill the view-only profile section
        document.getElementById("profileCustomerID").innerText = data.id || "N/A";
        document.getElementById("profileName").innerText = data.name || "N/A";
        document.getElementById("profileEmail").innerText = data.email || "N/A";
        document.getElementById("profilePhone").innerText = data.phone || "N/A";
        document.getElementById("profileAddress").innerText = data.address || "N/A";
        // Fill the update form fields
        document.getElementById("updName").value = data.name || "";
        document.getElementById("updPhone").value = data.phone || "";
        document.getElementById("updAddress").value = data.address || "";
        // Update top nav name
        document.getElementById("customerName").innerText = data.name || "Customer";
      } catch (err) {
        console.error("Failed to load profile:", err);
      }
    }

    // Handle Profile Update Submission
    const profileUpdateForm = document.getElementById("profileUpdateForm");
    profileUpdateForm.addEventListener("submit", async function(e) {
      e.preventDefault();
      const name = document.getElementById("updName").value;
      const phone = document.getElementById("updPhone").value;
      const address = document.getElementById("updAddress").value;
      try {
        await apiRequest("/profile", {
          method: "PATCH",
          body: JSON.stringify({ name, phone, delivery_address: address })
        });
        document.getElementById("profileUpdateMessage").innerText = "Profile updated successfully.";
        loadProfile();
      } catch (err) {
        document.getElementById("profileUpdateMessage").innerText = "Update failed: " + err.message;
      }
    });

    // Load Order Details into Orders Section
    async function loadOrders() {
      try {
        const ordersData = await apiRequest("/order/orders", { method: "GET" });
        const tbody = document.querySelector("#ordersTable tbody");
        tbody.innerHTML = "";
        if (ordersData.length === 0) {
          document.getElementById("ordersMessage").innerText = "No orders found.";
        } else {
          ordersData.forEach(order => {
            const row = document.createElement("tr");
            row.innerHTML = `<td>${order.id}</td>
                             <td>${order.date || "N/A"}</td>
                             <td>${order.status}</td>
                             <td>${order.total_payment}</td>`;
            tbody.appendChild(row);
          });
        }
      } catch (err) {
        document.getElementById("ordersMessage").innerText = "Failed to load orders: " + err.message;
      }
    }

    // Handle Password Change Submission
    const passwordChangeForm = document.getElementById("passwordChangeForm");
    passwordChangeForm.addEventListener("submit", async function(e) {
      e.preventDefault();
      const currentPassword = document.getElementById("currentPassword").value;
      const newPassword = document.getElementById("newPassword").value;
      const confirmNewPassword = document.getElementById("confirmNewPassword").value;
      if (newPassword !== confirmNewPassword) {
        document.getElementById("passwordMessage").innerText = "New passwords do not match.";
        return;
      }
      try {
        await apiRequest("/profile/password", {
          method: "PATCH",
          body: JSON.stringify({ current_password: currentPassword, new_password: newPassword })
        });
        document.getElementById("passwordMessage").innerText = "Password updated successfully.";
      } catch (err) {
        document.getElementById("passwordMessage").innerText = "Password update failed: " + err.message;
      }
    });

    // Load dashboard data on page load
    loadProfile();
    loadOrders();
  }
});
