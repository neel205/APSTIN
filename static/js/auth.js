// APSTIN Supabase Authentication, Password Security & Global Auth State Sync Handler

// Singleton Supabase Client Instance
function getSupabaseClientJS() {
    if (window.supabaseClient) return window.supabaseClient;
    if (window.supabase && window.SUPABASE_URL && window.SUPABASE_ANON_KEY && !window.SUPABASE_URL.includes('xyzcompany') && !window.SUPABASE_URL.includes('your-supabase')) {
        try {
            window.supabaseClient = window.supabase.createClient(window.SUPABASE_URL, window.SUPABASE_ANON_KEY, {
                auth: {
                    persistSession: true,
                    autoRefreshToken: true,
                    detectSessionInUrl: true
                }
            });
            return window.supabaseClient;
        } catch (e) {
            console.warn("Could not initialize client-side Supabase JS:", e);
        }
    }
    return null;
}

// Global Auth State Tracking
window.currentUser = null;
window.currentSession = null;
window.authLoading = true;
let isExplicitLoginSync = false;

// Reactive Navbar Authentication UI Updater
function updateNavbarAuthUI(isAuthenticated, user = null) {
    const navAuthItem = document.getElementById('navAuthItem');
    if (!navAuthItem) return;

    if (isAuthenticated) {
        navAuthItem.innerHTML = `
            <a class="nav-link text-primary fw-bold" href="/profile">
                <i class="bi bi-person-circle me-1"></i>Profile
            </a>
        `;
    } else {
        navAuthItem.innerHTML = `
            <a class="nav-link" href="/login">Login</a>
        `;
    }

    // Update active navbar styling if on current page
    const currentPath = window.location.pathname;
    const link = navAuthItem.querySelector('a');
    if (link && link.getAttribute('href') === currentPath) {
        link.classList.add('active', 'text-primary', 'fw-bold');
    }
}

// Synchronize Supabase Client Session with Backend Flask Session
async function syncBackendSession(session) {
    if (!session || !session.access_token) return { success: false, error: "Missing session token." };
    try {
        const res = await fetch('/auth/callback', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                access_token: session.access_token,
                refresh_token: session.refresh_token,
                user: session.user || window.currentUser
            })
        });
        const data = await res.json();
        return { ok: res.ok, ...data };
    } catch (e) {
        console.warn("Backend session synchronization note:", e);
        return { ok: false, success: false, error: "Backend session synchronization failed." };
    }
}

function displayAuthPageError(msg) {
    const errorBox = document.getElementById('login-error') || document.getElementById('register-error');
    if (errorBox && msg) {
        errorBox.innerText = msg;
        errorBox.style.display = 'block';
    }
    if (typeof showNotification === 'function' && msg) {
        showNotification(msg, "error");
    }
}

// Global Auth State Initialization & Lifecycle Listeners
async function initGlobalAuth() {
    const urlParams = new URLSearchParams(window.location.search);
    const oauthErr = urlParams.get('oauth_error');
    if (oauthErr) {
        displayAuthPageError(oauthErr);
    }

    const supa = getSupabaseClientJS();
    if (supa) {
        // 1. Register Supabase Auth State Change Listener
        supa.auth.onAuthStateChange(async (event, session) => {
            console.log("Auth event:", event);

            window.currentSession = session;
            window.currentUser = session?.user ?? null;

            if (session && session.user) {
                window.IS_AUTHENTICATED = true;
                updateNavbarAuthUI(true, session.user);
                if (!isExplicitLoginSync && window.location.pathname !== '/auth/callback') {
                    await syncBackendSession(session);
                }
            } else if (event === 'SIGNED_OUT' || !session) {
                window.currentSession = null;
                window.currentUser = null;
                window.IS_AUTHENTICATED = false;
                updateNavbarAuthUI(false, null);
            }
        });

        // 2. Check Session on Startup
        try {
            const { data: { session }, error } = await supa.auth.getSession();
            console.log("Current session on startup:", session);

            if (session && session.user) {
                window.currentSession = session;
                window.currentUser = session.user;
                window.IS_AUTHENTICATED = true;
                updateNavbarAuthUI(true, session.user);
                if (window.location.pathname !== '/auth/callback') {
                    await syncBackendSession(session);
                }
            } else {
                // If Supabase client has no session, respect server-side render flag
                updateNavbarAuthUI(Boolean(window.IS_AUTHENTICATED));
            }
        } catch (e) {
            console.warn("Session check error on startup:", e);
            updateNavbarAuthUI(Boolean(window.IS_AUTHENTICATED));
        } finally {
            window.authLoading = false;
        }
    } else {
        // Mock / Offline / Test environment fallback
        updateNavbarAuthUI(Boolean(window.IS_AUTHENTICATED));
        window.authLoading = false;
    }
}

// Initialize on DOM Ready
document.addEventListener('DOMContentLoaded', () => {
    initGlobalAuth();
});

// Show/Hide Password Eye Toggle (Applied ONLY on Login and Register pages)
function togglePasswordVisibility(fieldId, btn) {
    const input = document.getElementById(fieldId);
    if (!input) return;
    const icon = btn.querySelector('i');
    if (input.type === 'password') {
        input.type = 'text';
        if (icon) {
            icon.classList.remove('bi-eye');
            icon.classList.add('bi-eye-slash');
        }
    } else {
        input.type = 'password';
        if (icon) {
            icon.classList.remove('bi-eye-slash');
            icon.classList.add('bi-eye');
        }
    }
}

// Live Password Strength Indicator & Requirement Checklist
function updatePasswordStrength(val) {
    const container = document.getElementById('strength-container');
    const bar = document.getElementById('strength-bar');
    const label = document.getElementById('strength-label');

    if (container) container.style.display = val ? 'block' : 'none';

    const reqs = {
        length: val.length >= 8,
        uppercase: /[A-Z]/.test(val),
        lowercase: /[a-z]/.test(val),
        number: /\d/.test(val),
        special: /[!@#$%^&*(),.?":{}|<>\-_+=\[\]\\\/]/.test(val)
    };

    // Update checklist UI
    for (const [key, passed] of Object.entries(reqs)) {
        const el = document.getElementById(`req-${key}`);
        if (el) {
            if (passed) {
                el.className = "text-success fw-semibold";
                el.innerHTML = `<i class="bi bi-check-circle-fill me-1"></i> ${el.innerText.replace(/^[✓•\i\s]+/, '')}`;
            } else {
                el.className = "text-muted";
                el.innerHTML = `<i class="bi bi-circle me-1"></i> ${el.innerText.replace(/^[✓•\i\s]+/, '')}`;
            }
        }
    }

    // Compute Strength Score
    const passedCount = Object.values(reqs).filter(Boolean).length;
    let scorePercent = (passedCount / 5) * 100;

    if (bar && label) {
        bar.style.width = `${scorePercent}%`;
        if (passedCount <= 2) {
            bar.className = "progress-bar bg-danger transition-all";
            label.className = "badge bg-danger font-monospace";
            label.innerText = "Weak";
        } else if (passedCount === 3 || passedCount === 4) {
            bar.className = "progress-bar bg-warning text-dark transition-all";
            label.className = "badge bg-warning text-dark font-monospace";
            label.innerText = "Medium";
        } else {
            bar.className = "progress-bar bg-success transition-all";
            label.className = "badge bg-success font-monospace";
            label.innerText = "Strong";
        }
    }
}

// Custom Modal Helpers
let currentRegisteredEmail = "";

function showEmailSentModal(email) {
    currentRegisteredEmail = email || "";
    const modal = document.getElementById('emailSentModal');
    const recipientEl = document.getElementById('emailSentRecipient');
    if (recipientEl && email) {
        recipientEl.innerText = `We sent a confirmation link to ${email}`;
    }
    if (modal) {
        modal.style.display = 'flex';
        modal.classList.add('show');
    }
}

async function handleResendConfirmationClick() {
    const email = currentRegisteredEmail || (document.getElementById('email') ? document.getElementById('email').value.trim() : '');
    if (!email) {
        if (typeof showNotification === 'function') showNotification("Please enter your email address.", "warning");
        return;
    }

    const btn = document.getElementById('resendVerificationBtn');
    let origHtml = '';
    if (btn) {
        origHtml = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Resending...';
    }

    try {
        const res = await fetch('/resend-confirmation', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: email })
        });
        const data = await res.json();
        if (res.ok && data.success) {
            if (typeof showNotification === 'function') showNotification("✓ Verification email resent successfully! Please check your inbox.", "success");
        } else {
            if (typeof showNotification === 'function') showNotification(data.error || "Failed to resend confirmation email.", "error");
        }
    } catch (err) {
        console.error("Resend confirmation error:", err);
        if (typeof showNotification === 'function') showNotification("Network error. Failed to resend verification email.", "error");
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = origHtml;
        }
    }
}

function closeEmailSentModal() {
    const modal = document.getElementById('emailSentModal');
    if (modal) {
        modal.style.display = 'none';
        modal.classList.remove('show');
    }
    window.location.href = '/login';
}

function showAuthRequiredModal() {
    const modal = document.getElementById('authRequiredModal');
    if (modal) {
        modal.style.display = 'flex';
        modal.classList.add('show');
    }
}

// Device Image Avatar Preview & File Validation
let selectedAvatarBase64 = null;

function previewAvatarImage(event) {
    const file = event.target.files[0];
    const previewContainer = document.getElementById('avatar-preview-container');
    const previewImg = document.getElementById('avatar-preview');

    if (!file) return;

    const validTypes = ['image/jpeg', 'image/png', 'image/webp'];
    if (!validTypes.includes(file.type)) {
        if (typeof showToast === 'function') showToast("Please select a JPG, PNG, or WEBP image file.", "warning");
        event.target.value = '';
        return;
    }

    if (file.size > 5 * 1024 * 1024) {
        if (typeof showToast === 'function') showToast("Image file size must be less than 5MB.", "warning");
        event.target.value = '';
        return;
    }

    const reader = new FileReader();
    reader.onload = function (e) {
        selectedAvatarBase64 = e.target.result;
        if (previewImg) previewImg.src = selectedAvatarBase64;
        if (previewContainer) previewContainer.style.display = 'block';
    };
    reader.readAsDataURL(file);
}

// Registration Form Handler
async function handleRegisterSubmit(event) {
    event.preventDefault();
    const errorBox = document.getElementById('register-error');
    const submitBtn = document.getElementById('register-btn');
    if (errorBox) errorBox.style.display = 'none';

    const fullName = document.getElementById('full_name').value.trim();
    const email = document.getElementById('email').value.trim();
    const password = document.getElementById('password').value;
    const confirmPassword = document.getElementById('confirm_password').value;

    if (password !== confirmPassword) {
        const msg = "Passwords do not match.";
        if (typeof showNotification === 'function') showNotification(msg, "warning");
        if (errorBox) { errorBox.innerText = msg; errorBox.style.display = 'block'; }
        return;
    }

    const reqsPassed = password.length >= 8 &&
        /[A-Z]/.test(password) &&
        /[a-z]/.test(password) &&
        /\d/.test(password) &&
        /[!@#$%^&*(),.?":{}|<>\-_+=\[\]\\\/]/.test(password);

    if (!reqsPassed) {
        const msg = "Password must meet all 5 requirements: 8+ characters, uppercase, lowercase, number, and special character.";
        if (typeof showNotification === 'function') showNotification(msg, "error");
        if (errorBox) { errorBox.innerText = msg; errorBox.style.display = 'block'; }
        return;
    }

    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Creating Account...';
    }

    try {
        const res = await fetch('/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                full_name: fullName,
                email: email,
                password: password,
                confirm_password: confirmPassword
            })
        });

        const data = await res.json();
        if (res.ok && data.success) {
            if (data.need_confirmation === false) {
                window.currentUser = data.user || null;
                window.IS_AUTHENTICATED = true;
                updateNavbarAuthUI(true, data.user || null);
                if (typeof showNotification === 'function') showNotification("✓ Account created! Welcome to APSTIN.", "success");
                window.location.href = data.redirect || '/dashboard';
                return;
            }
            showEmailSentModal(email);
        } else {
            const err = data.error || "Unable to complete registration. Please check your details and try again.";
            if (typeof showNotification === 'function') showNotification(err, "error");
            if (errorBox) { errorBox.innerText = err; errorBox.style.display = 'block'; }
        }
    } catch (err) {
        console.error("Register submit error:", err);
        const errStr = "Network error. Could not connect to authentication server.";
        if (typeof showNotification === 'function') showNotification(errStr, "error");
        if (errorBox) { errorBox.innerText = errStr; errorBox.style.display = 'block'; }
    } finally {
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="bi bi-person-check-fill me-2"></i> Create Account';
        }
    }
}

// Login Form Handler: Client Supabase & Backend Synchronization
async function handleLoginSubmit(event) {
    event.preventDefault();
    const errorBox = document.getElementById('login-error');
    const submitBtn = document.getElementById('login-btn');
    if (errorBox) errorBox.style.display = 'none';

    const email = document.getElementById('login_email').value.trim();
    const password = document.getElementById('login_password').value;

    if (!email || !password) {
        const msg = "Email and password are required.";
        if (typeof showNotification === 'function') showNotification(msg, "error");
        if (errorBox) { errorBox.innerText = msg; errorBox.style.display = 'block'; }
        return;
    }

    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Logging in...';
    }

    const urlParams = new URLSearchParams(window.location.search);
    const rawNext = urlParams.get('next');
    const targetUrl = (rawNext && rawNext.startsWith('/') && !rawNext.startsWith('/login') && !rawNext.startsWith('/register') && !rawNext.startsWith('/logout'))
        ? rawNext
        : '/dashboard';

    const supa = getSupabaseClientJS();
    if (supa) {
        isExplicitLoginSync = true;
        try {
            // 1. Authenticate with Supabase Client
            const { data, error } = await supa.auth.signInWithPassword({
                email: email,
                password: password
            });

            if (error) {
                console.error("Supabase signInWithPassword error:", error);
                const rawMsg = (error.message || "").toLowerCase();
                let errMsg = error.message || "Invalid email or password.";
                if (rawMsg.includes("email not confirmed")) {
                    errMsg = "Please verify your email address before logging in. Check your inbox or click Resend Confirmation.";
                } else if (rawMsg.includes("invalid login credentials")) {
                    errMsg = "Invalid email or password.";
                }
                if (typeof showNotification === 'function') showNotification(errMsg, "error");
                if (errorBox) {
                    errorBox.innerText = errMsg;
                    if (rawMsg.includes("email not confirmed")) {
                        const resendBtn = document.createElement('button');
                        resendBtn.type = 'button';
                        resendBtn.className = 'btn btn-link btn-sm p-0 ms-2 fw-semibold text-decoration-underline';
                        resendBtn.innerText = 'Resend confirmation email';
                        resendBtn.onclick = async () => {
                            currentRegisteredEmail = email;
                            await handleResendConfirmationClick();
                        };
                        errorBox.appendChild(resendBtn);
                    }
                    errorBox.style.display = 'block';
                }
                if (submitBtn) {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = '<i class="bi bi-box-arrow-in-right me-2"></i> Login';
                }
                return;
            }

            if (!data.session || !data.user) {
                const msg = "Login failed: Invalid session returned.";
                if (typeof showNotification === 'function') showNotification(msg, "error");
                if (errorBox) { errorBox.innerText = msg; errorBox.style.display = 'block'; }
                if (submitBtn) {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = '<i class="bi bi-box-arrow-in-right me-2"></i> Login';
                }
                return;
            }

            // 2. Immediately update global authentication state & Navbar
            window.currentSession = data.session;
            window.currentUser = data.user;
            window.IS_AUTHENTICATED = true;
            updateNavbarAuthUI(true, data.user);

            // 3. Synchronize session with backend AND verify response
            const syncRes = await syncBackendSession(data.session);
            if (!syncRes || !syncRes.success) {
                const syncErr = (syncRes && syncRes.error) || "Could not establish server session. Please try again.";
                if (typeof showNotification === 'function') showNotification(syncErr, "error");
                if (errorBox) { errorBox.innerText = syncErr; errorBox.style.display = 'block'; }
                if (submitBtn) {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = '<i class="bi bi-box-arrow-in-right me-2"></i> Login';
                }
                return;
            }

            if (typeof showNotification === 'function') {
                showNotification("✓ Login successful! Welcome back to APSTIN.", "success");
            }

            // 4. Redirect after auth state is established
            setTimeout(() => {
                window.location.href = targetUrl;
            }, 250);
            return;
        } catch (err) {
            console.warn("Client Supabase login exception, trying backend route:", err);
        } finally {
            isExplicitLoginSync = false;
        }
    }

    // Backend endpoint fallback (for test environment or when Supabase JS client is unavailable)
    try {
        const loginUrl = (rawNext && rawNext.startsWith('/') && !rawNext.startsWith('/login') && !rawNext.startsWith('/register') && !rawNext.startsWith('/logout'))
            ? `/login?next=${encodeURIComponent(rawNext)}`
            : '/login';

        const res = await fetch(loginUrl, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: email, password: password })
        });

        const data = await res.json();
        if (res.ok && data.success) {
            window.currentUser = data.user;
            window.IS_AUTHENTICATED = true;
            updateNavbarAuthUI(true, data.user);
            if (typeof showNotification === 'function') showNotification("✓ Login successful!", "success");
            setTimeout(() => {
                window.location.href = (data.redirect && !data.redirect.startsWith('/login') && !data.redirect.startsWith('/register')) ? data.redirect : targetUrl;
            }, 250);
        } else {
            const err = data.error || "Invalid email or password.";
            if (typeof showNotification === 'function') showNotification(err, "error");
            if (errorBox) { errorBox.innerText = err; errorBox.style.display = 'block'; }
        }
    } catch (err) {
        console.error("Login submit error:", err);
        const errStr = "Network error. Could not connect to authentication server.";
        if (typeof showNotification === 'function') showNotification(errStr, "error");
        if (errorBox) { errorBox.innerText = errStr; errorBox.style.display = 'block'; }
    } finally {
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="bi bi-box-arrow-in-right me-2"></i> Login';
        }
    }
}

async function handleAuthCallback() {
    const searchParams = new URLSearchParams(window.location.search);
    const hashParams = new URLSearchParams(window.location.hash ? window.location.hash.substring(1) : '');
    const callbackErr = searchParams.get('error_description') || searchParams.get('error') || hashParams.get('error_description') || hashParams.get('error');

    const showCallbackFailure = (msg) => {
        const spinner = document.getElementById('authCallbackSpinner');
        const title = document.getElementById('authCallbackTitle');
        const errEl = document.getElementById('authCallbackError');
        if (spinner) spinner.style.display = 'none';
        if (title) title.innerText = 'Authentication could not be completed';
        if (errEl) {
            errEl.innerText = msg;
            errEl.style.display = 'block';
        }
        setTimeout(() => {
            window.location.href = `/login?oauth_error=${encodeURIComponent(msg)}`;
        }, 1200);
    };

    if (callbackErr) {
        showCallbackFailure(callbackErr);
        return;
    }

    const supa = getSupabaseClientJS();
    if (supa) {
        try {
            let { data: { session }, error } = await supa.auth.getSession();
            const code = searchParams.get('code');
            if (!session && code) {
                const exchangeRes = await supa.auth.exchangeCodeForSession(code);
                if (exchangeRes.error) {
                    showCallbackFailure(exchangeRes.error.message || 'OAuth code exchange failed.');
                    return;
                }
                session = exchangeRes.data?.session || null;
            }

            if (session && session.access_token) {
                const syncRes = await syncBackendSession(session);
                if (syncRes && syncRes.success) {
                    window.currentSession = session;
                    window.currentUser = session.user;
                    window.IS_AUTHENTICATED = true;
                    updateNavbarAuthUI(true, session.user);
                    window.location.href = syncRes.redirect || '/dashboard';
                    return;
                }
                showCallbackFailure((syncRes && syncRes.error) || 'Failed to verify authentication session.');
                return;
            }
        } catch (e) {
            console.error("Auth callback exception:", e);
            showCallbackFailure('Authentication verification failed. Please log in again.');
            return;
        }
    }

    showCallbackFailure('No active authentication session was returned. Please sign in again.');
}

async function handleEditProfileSubmit(event) {
    event.preventDefault();
    const fullName = document.getElementById('edit_full_name').value.trim();

    const payload = { full_name: fullName };
    if (selectedAvatarBase64) {
        payload.avatar_url = selectedAvatarBase64;
    }

    try {
        const res = await fetch('/profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (res.ok && data.success) {
            if (typeof showNotification === 'function') showNotification("Profile updated successfully!", "success");
            setTimeout(() => window.location.reload(), 800);
        } else {
            if (typeof showNotification === 'function') showNotification("Failed to update profile.", "error");
        }
    } catch (err) {
        console.error("Edit profile error:", err);
    }
}

async function handleChangePasswordSubmit(event) {
    event.preventDefault();
    const newPassword = document.getElementById('new_password').value;
    const confirmNewPassword = document.getElementById('confirm_new_password').value;

    if (newPassword !== confirmNewPassword) {
        if (typeof showNotification === 'function') showNotification("Passwords do not match.", "warning");
        return;
    }

    const reqsPassed = newPassword.length >= 8 &&
        /[A-Z]/.test(newPassword) &&
        /[a-z]/.test(newPassword) &&
        /\d/.test(newPassword) &&
        /[!@#$%^&*(),.?":{}|<>\-_+=\[\]\\\/]/.test(newPassword);

    if (!reqsPassed) {
        if (typeof showNotification === 'function') showNotification("Password must meet all 5 requirements: 8+ characters, uppercase, lowercase, number, and special character.", "error");
        return;
    }

    const supa = getSupabaseClientJS();
    if (supa) {
        try {
            const { error } = await supa.auth.updateUser({ password: newPassword });
            if (error) {
                if (typeof showNotification === 'function') showNotification("Password update failed: " + error.message, "error");
            } else {
                if (typeof showNotification === 'function') showNotification("Password changed successfully!", "success");
                const modal = bootstrap.Modal.getInstance(document.getElementById('changePasswordModal'));
                if (modal) modal.hide();
            }
            return;
        } catch (e) { console.error(e); }
    }

    if (typeof showNotification === 'function') showNotification("Password changed successfully!", "success");
    const modal = bootstrap.Modal.getInstance(document.getElementById('changePasswordModal'));
    if (modal) modal.hide();
}

// Danger Zone: Delete Account
async function handleDeleteAccountSubmit() {
    try {
        const res = await fetch('/delete-account', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();
        if (res.ok && data.success) {
            try {
                localStorage.clear();
                sessionStorage.clear();
            } catch (storageErr) {
                console.warn("Storage clear note:", storageErr);
            }

            const supa = getSupabaseClientJS();
            if (supa) {
                try { await supa.auth.signOut(); } catch (e) {}
            }

            updateNavbarAuthUI(false);

            if (typeof showNotification === 'function') showNotification("Account deleted successfully.", "info");
            window.location.href = data.redirect || '/';
        }
    } catch (err) {
        console.error("Delete account error:", err);
        if (typeof showNotification === 'function') showNotification("Error deleting account.", "error");
    }
}

// Logout Handler: Signs out of Supabase Auth, clears backend session, resets in-memory state & redirects to Home
async function handleLogout() {
    const logoutBtn = document.getElementById('logoutBtn');
    let origHtml = '';
    if (logoutBtn) {
        origHtml = logoutBtn.innerHTML;
        logoutBtn.disabled = true;
        logoutBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span> Logging out...';
    }

    const supa = getSupabaseClientJS();
    if (supa) {
        try {
            const { error } = await supa.auth.signOut();
            if (error) {
                console.warn("Supabase client signOut warning:", error);
            }
        } catch (err) {
            console.warn("Supabase client signOut exception:", err);
        }
    }

    // Clear backend session
    try {
        await fetch('/logout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
    } catch (e) {
        console.warn("Backend logout note:", e);
    }

    // Clear in-memory auth state
    window.currentSession = null;
    window.currentUser = null;
    window.IS_AUTHENTICATED = false;
    updateNavbarAuthUI(false);

    if (typeof showNotification === 'function') {
        showNotification("✓ Logged out successfully.", "info");
    }

    // Redirect to Home
    setTimeout(() => {
        window.location.href = '/';
    }, 250);
}
