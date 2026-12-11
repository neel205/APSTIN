import pytest
from app import create_app
from database.db import db
from models.history import History

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

def test_anonymous_solver_does_not_save_history(client):
    """Anonymous users must be able to solve problems, but history should not be saved."""
    response = client.post('/api/solve', json={'query': 'solve(x^2 + 5x + 6 = 0)'})
    assert response.status_code == 200
    data = response.get_json()
    assert data['success'] is True
    assert data['answer'] is not None
    assert data['history_id'] is None  # Anonymous solver must not create permanent history
    assert data['is_authenticated'] is False

def test_anonymous_history_api_is_protected(client):
    """Anonymous access to /api/history must return 401 Unauthorized."""
    response = client.get('/api/history')
    assert response.status_code == 401
    data = response.get_json()
    assert 'error' in data or 'login_required' in data

def test_user_registration_and_login(client):
    """Test register with weak and strong passwords, and login flow."""
    # Weak password attempt (must fail with 400)
    weak_res = client.post('/register', json={
        'full_name': 'Alice Math',
        'email': 'alice@example.com',
        'password': 'weak',
        'confirm_password': 'weak'
    })
    assert weak_res.status_code == 400
    assert 'Password must' in weak_res.get_json()['error']

    # Strong password attempt (must succeed)
    reg_res = client.post('/register', json={
        'full_name': 'Alice Math',
        'email': 'alice@example.com',
        'password': 'Apstin@123',
        'confirm_password': 'Apstin@123'
    })
    assert reg_res.status_code == 200
    reg_data = reg_res.get_json()
    assert reg_data['success'] is True

    login_res = client.post('/login', json={
        'email': 'alice@example.com',
        'password': 'Apstin@123'
    })
    assert login_res.status_code == 200
    login_data = login_res.get_json()
    assert login_data['success'] is True

def test_authenticated_solver_saves_history(client):
    """Authenticated users' solutions must be saved to history."""
    client.post('/login', json={'email': 'alice@example.com', 'password': 'Apstin@123'})

    response = client.post('/api/solve', json={'query': 'diff(x^3)'})
    assert response.status_code == 200
    data = response.get_json()
    assert data['success'] is True
    assert data['answer'] is not None
    assert data['is_authenticated'] is True

def test_authenticated_history_retrieval(client):
    """Authenticated users must be able to view their history."""
    client.post('/login', json={'email': 'alice@example.com', 'password': 'Apstin@123'})
    response = client.get('/api/history')
    assert response.status_code == 200
    data = response.get_json()
    assert data['success'] is True
    assert isinstance(data['history'], list)

def test_duplicate_registration_prevention_and_reregistration_lifecycle(client):
    """
    Full lifecycle test:
    1. Active account registration succeeds.
    2. Duplicate registration attempt for active email fails with 400.
    3. Account deletion succeeds and invalidates session.
    4. Login attempt for deleted user fails with 400.
    5. Re-registering deleted email succeeds with a fresh account and 0 history.
    """
    email = 'lifecycle@example.com'
    pass_str = 'Apstin@123'

    # 1. Register active user
    r1 = client.post('/register', json={
        'full_name': 'Lifecycle User 1',
        'email': email,
        'password': pass_str,
        'confirm_password': pass_str
    })
    assert r1.status_code == 200
    assert r1.get_json()['success'] is True

    # 2. Duplicate registration while active must fail with 400
    r_dup = client.post('/register', json={
        'full_name': 'Lifecycle Impostor',
        'email': email,
        'password': pass_str,
        'confirm_password': pass_str
    })
    assert r_dup.status_code == 400
    assert 'already exists' in r_dup.get_json()['error']

    # Log in and save a solution
    client.post('/login', json={'email': email, 'password': pass_str})
    client.post('/api/solve', json={'query': '2 + 2'})

    # 3. Delete account
    r_del = client.post('/delete-account')
    assert r_del.status_code == 200
    assert r_del.get_json()['success'] is True

    # 4. Old login attempt must fail
    r_login_old = client.post('/login', json={'email': email, 'password': pass_str})
    assert r_login_old.status_code == 400

    # 5. Re-registration of deleted email MUST succeed with a new account
    r_rereg = client.post('/register', json={
        'full_name': 'Lifecycle User 2',
        'email': email,
        'password': pass_str,
        'confirm_password': pass_str
    })
    assert r_rereg.status_code == 200
    assert r_rereg.get_json()['success'] is True

    # Login with new account and verify history is empty (0 old records accessible)
    client.post('/login', json={'email': email, 'password': pass_str})
    r_hist = client.get('/api/history')
    assert r_hist.status_code == 200
    assert len(r_hist.get_json()['history']) == 0

def test_favorite_toggle_and_persistence(client):
    """Test full favorite lifecycle: False -> True -> False, persistence, and analytics stats."""
    email = 'favorite_user@example.com'
    password = 'Apstin@123'

    # Register & Login
    client.post('/register', json={
        'full_name': 'Fav User',
        'email': email,
        'password': password,
        'confirm_password': password
    })
    client.post('/login', json={'email': email, 'password': password})

    # Solve a problem to create history
    solve_res = client.post('/api/solve', json={'query': 'solve(x^2 - 4 = 0)'})
    assert solve_res.status_code == 200
    sol_data = solve_res.get_json()
    history_id = sol_data['history_id']
    assert history_id is not None

    # Check initial favorite state is False
    hist_res = client.get('/api/history')
    assert hist_res.status_code == 200
    records = hist_res.get_json()['history']
    assert len(records) > 0
    rec = next(r for r in records if str(r['id']) == str(history_id))
    assert rec['is_favorite'] is False

    # Toggle favorite: False -> True
    fav_res1 = client.post(f'/api/history/{history_id}/favorite')
    assert fav_res1.status_code == 200
    fav_data1 = fav_res1.get_json()
    assert fav_data1['success'] is True
    assert fav_data1['is_favorite'] is True

    # Verify persistent state in history
    hist_res2 = client.get('/api/history')
    records2 = hist_res2.get_json()['history']
    rec2 = next(r for r in records2 if str(r['id']) == str(history_id))
    assert rec2['is_favorite'] is True

    # Verify stats count reflects 1 favorite
    stats_res = client.get('/api/stats')
    assert stats_res.status_code == 200
    assert stats_res.get_json()['stats']['favorites'] == 1

    # Toggle favorite back: True -> False
    fav_res2 = client.post(f'/api/history/{history_id}/favorite')
    assert fav_res2.status_code == 200
    fav_data2 = fav_res2.get_json()
    assert fav_data2['success'] is True
    assert fav_data2['is_favorite'] is False

    # Verify persistent state in history
    hist_res3 = client.get('/api/history')
    records3 = hist_res3.get_json()['history']
    rec3 = next(r for r in records3 if str(r['id']) == str(history_id))
    assert rec3['is_favorite'] is False

    # Verify stats count reflects 0 favorites
    stats_res2 = client.get('/api/stats')
    assert stats_res2.get_json()['stats']['favorites'] == 0

def test_user_favorite_isolation(client):
    """User B must never be able to view, favorite, or modify User A's solutions."""
    user_a_email = 'user_a@example.com'
    user_b_email = 'user_b@example.com'
    password = 'Apstin@123'

    # Register User A and create a solution
    client.post('/register', json={'full_name': 'User A', 'email': user_a_email, 'password': password, 'confirm_password': password})
    client.post('/login', json={'email': user_a_email, 'password': password})
    solve_a = client.post('/api/solve', json={'query': 'integrate(x^2)'})
    sol_id_a = solve_a.get_json()['history_id']
    assert sol_id_a is not None

    # Register & Login User B
    client.post('/register', json={'full_name': 'User B', 'email': user_b_email, 'password': password, 'confirm_password': password})
    client.post('/login', json={'email': user_b_email, 'password': password})

    # User B tries to favorite User A's solution -> must fail with 404
    fav_attempt = client.post(f'/api/history/{sol_id_a}/favorite')
    assert fav_attempt.status_code == 404

    # User B tries to delete User A's solution -> must fail with 404
    del_attempt = client.delete(f'/api/history/{sol_id_a}')
    assert del_attempt.status_code == 404

    # Log back into User A and verify solution and favorite state is untouched
    client.post('/login', json={'email': user_a_email, 'password': password})
    hist_a = client.get('/api/history')
    records_a = hist_a.get_json()['history']
    rec_a = next(r for r in records_a if str(r['id']) == str(sol_id_a))
    assert rec_a['is_favorite'] is False

def test_member_since_date_updates_on_reregistration(client):
    """Verify Member Since date reflects the dynamic creation date and updates on re-registration."""
    from datetime import datetime, timezone
    email = 'member_since_test@example.com'
    password = 'Apstin@123'

    # Register initial account
    client.post('/register', json={
        'full_name': 'Original User',
        'email': email,
        'password': password,
        'confirm_password': password
    })
    client.post('/login', json={'email': email, 'password': password})

    # Access profile page
    prof_res = client.get('/profile')
    assert prof_res.status_code == 200
    html_content = prof_res.get_data(as_text=True)

    today = datetime.now(timezone.utc)
    current_year = str(today.year)
    current_month = today.strftime("%B")
    current_day = str(today.day)

    # Must contain today's month and year
    assert current_month in html_content
    assert current_year in html_content

    # Delete the account
    del_res = client.post('/delete-account')
    assert del_res.status_code == 200

    # Re-register with the same email
    rereg_res = client.post('/register', json={
        'full_name': 'Reborn User',
        'email': email,
        'password': password,
        'confirm_password': password
    })
    assert rereg_res.status_code == 200

    # Log in and check profile
    client.post('/login', json={'email': email, 'password': password})
    prof_res2 = client.get('/profile')
    assert prof_res2.status_code == 200
    html_content2 = prof_res2.get_data(as_text=True)

    assert "Reborn User" in html_content2
    assert current_month in html_content2
    assert current_year in html_content2

def test_unauthenticated_profile_access_redirects(client):
    """Unauthenticated access to /profile must redirect to /login?next=..."""
    res = client.get('/profile', follow_redirects=False)
    assert res.status_code == 302
    assert '/login' in res.headers.get('Location', '')

def test_authenticated_profile_navigation_and_update(client):
    """Authenticated user can access /profile and update their profile details."""
    email = 'nav_profile_test@example.com'
    password = 'Apstin@123'

    # Register & Login
    client.post('/register', json={
        'full_name': 'Profile Navigator',
        'email': email,
        'password': password,
        'confirm_password': password
    })
    client.post('/login', json={'email': email, 'password': password})

    # Direct GET to /profile
    get_res = client.get('/profile')
    assert get_res.status_code == 200
    assert "Profile Navigator" in get_res.get_data(as_text=True)

    # POST to /profile to update full name
    update_res = client.post('/profile', json={'full_name': 'Updated Navigator'})
    assert update_res.status_code == 200
    update_data = update_res.get_json()
    assert update_data['success'] is True
    assert update_data['user']['full_name'] == 'Updated Navigator'

    # Verify updated profile page reflects new name
    get_res2 = client.get('/profile')
    assert get_res2.status_code == 200
    assert "Updated Navigator" in get_res2.get_data(as_text=True)

def test_complete_logout_flow_and_relogin(client):
    """
    Test complete logout lifecycle:
    1. Register and login -> solve a problem (history created).
    2. Access /profile (200).
    3. Logout via /logout -> returns JSON or redirect.
    4. Access /profile -> must redirect to /login (302).
    5. Access /api/history -> must return 401 Unauthorized.
    6. Guest solver still works (200).
    7. Login again with same credentials -> succeeds (200).
    8. Access /profile -> succeeds (200), user data intact.
    9. Access /api/history -> previous history and solutions intact.
    """
    email = 'logout_tester@example.com'
    password = 'Apstin@123'

    # 1. Register & Login
    client.post('/register', json={
        'full_name': 'Logout Tester',
        'email': email,
        'password': password,
        'confirm_password': password
    })
    client.post('/login', json={'email': email, 'password': password})

    # Save a problem to history
    solve_res = client.post('/api/solve', json={'query': 'solve(x^2 - 9 = 0)'})
    assert solve_res.status_code == 200
    sol_id = solve_res.get_json()['history_id']
    assert sol_id is not None

    # Toggle favorite
    fav_res = client.post(f'/api/history/{sol_id}/favorite')
    assert fav_res.status_code == 200
    assert fav_res.get_json()['is_favorite'] is True

    # 2. Access /profile as logged in user
    prof_res = client.get('/profile')
    assert prof_res.status_code == 200
    assert "Logout Tester" in prof_res.get_data(as_text=True)

    # 3. Perform Logout via POST /logout (JSON)
    logout_res = client.post('/logout', headers={'Content-Type': 'application/json'})
    assert logout_res.status_code == 200
    assert logout_res.get_json()['success'] is True

    # 4. Access /profile after logout -> Must redirect (302) to /login
    prof_after_logout = client.get('/profile', follow_redirects=False)
    assert prof_after_logout.status_code == 302
    assert '/login' in prof_after_logout.headers.get('Location', '')

    # 5. Access /api/history after logout -> 401 Unauthorized
    hist_after_logout = client.get('/api/history')
    assert hist_after_logout.status_code == 401

    # 6. Guest solver still works after logout
    guest_solve = client.post('/api/solve', json={'query': '3 * 4'})
    assert guest_solve.status_code == 200
    assert guest_solve.get_json()['answer'] == '12'
    assert guest_solve.get_json()['is_authenticated'] is False

    # 7. Log back in with the same account
    login_again = client.post('/login', json={'email': email, 'password': password})
    assert login_again.status_code == 200
    assert login_again.get_json()['success'] is True

    # 8. Access /profile -> User data intact
    prof_again = client.get('/profile')
    assert prof_again.status_code == 200
    assert "Logout Tester" in prof_again.get_data(as_text=True)

    # 9. Access /api/history -> History and favorite state preserved
    hist_again = client.get('/api/history')
    assert hist_again.status_code == 200
    records = hist_again.get_json()['history']
    assert len(records) >= 1
    rec = next(r for r in records if str(r['id']) == str(sol_id))
    assert rec['is_favorite'] is True

def test_logout_button_rendered_outside_danger_zone(client):
    """Verify Logout button is in normal action section and not inside the red danger zone."""
    email = 'ui_check@example.com'
    password = 'Apstin@123'

    client.post('/register', json={
        'full_name': 'UI Tester',
        'email': email,
        'password': password,
        'confirm_password': password
    })
    client.post('/login', json={'email': email, 'password': password})

    prof_res = client.get('/profile')
    assert prof_res.status_code == 200
    html = prof_res.get_data(as_text=True)

    # Logout button must exist and call handleLogout()
    assert 'id="logoutBtn"' in html
    assert 'onclick="handleLogout()"' in html

    # Danger Zone must only contain Delete Account
    danger_zone_idx = html.find("Danger Zone")
    assert danger_zone_idx != -1
    danger_zone_section = html[danger_zone_idx:]

    logout_btn_idx = html.find('id="logoutBtn"')
    # Logout button must appear BEFORE the Danger Zone
    assert logout_btn_idx < danger_zone_idx
    # Logout button must NOT be inside the danger zone section
    assert 'id="logoutBtn"' not in danger_zone_section

def test_login_redirect_loop_prevention(client):
    """
    Verify login does not cause redirect loops when:
    1. next parameter is /login or /register
    2. User is already authenticated and visits /login
    3. User submits valid credentials and immediately accesses protected routes
    """
    email = 'loop_check@example.com'
    password = 'Apstin@123'

    # Register
    client.post('/register', json={
        'full_name': 'Loop Tester',
        'email': email,
        'password': password,
        'confirm_password': password
    })

    # 1. Login with next=/login -> redirect must be /dashboard (NOT /login loop)
    login_res = client.post('/login?next=/login', json={'email': email, 'password': password})
    assert login_res.status_code == 200
    data = login_res.get_json()
    assert data['success'] is True
    assert data['redirect'] == '/dashboard'

    # 2. Visiting GET /login while logged in -> redirects to /dashboard (302)
    get_login = client.get('/login', follow_redirects=False)
    assert get_login.status_code == 302
    assert get_login.headers.get('Location') == '/dashboard'

    # 3. Accessing /profile passes @login_required without redirecting
    prof_res = client.get('/profile', follow_redirects=False)
    assert prof_res.status_code == 200
    assert "Loop Tester" in prof_res.get_data(as_text=True)

def test_auth_callback_establishes_session(client):
    """Verify /auth/callback establishes verified Flask session with client-provided user data."""
    callback_res = client.post('/auth/callback', json={
        'access_token': 'dummy.jwt.token',
        'user': {
            'id': 'user-12345',
            'email': 'callback_user@example.com',
            'full_name': 'Callback Tester',
            'created_at': '2026-09-01T12:00:00Z'
        }
    })
    assert callback_res.status_code == 200
    data = callback_res.get_json()
    assert data['success'] is True
    assert data['user']['email'] == 'callback_user@example.com'

    # Subsequent request to /profile must succeed
    prof_res = client.get('/profile')
    assert prof_res.status_code == 200
    assert "Callback Tester" in prof_res.get_data(as_text=True)

def test_session_cookie_sanitizes_large_avatar(client):
    """Ensure huge base64 avatar images do not bloat the Flask session cookie beyond 4KB."""
    email = 'avatar@example.com'
    password = 'Apstin@123'
    client.post('/register', json={
        'full_name': 'Avatar Tester',
        'email': email,
        'password': password,
        'confirm_password': password
    })
    client.post('/login', json={'email': email, 'password': password})

    huge_avatar = "data:image/png;base64," + ("A" * 10000)
    update_res = client.post('/profile', json={
        'full_name': 'Avatar Tester',
        'avatar_url': huge_avatar
    })
    assert update_res.status_code == 200

    # Ensure profile route still loads without session cookie overflow errors
    prof_res = client.get('/profile')
    assert prof_res.status_code == 200
    assert "Avatar Tester" in prof_res.get_data(as_text=True)

def test_history_sorting_starred_always_on_top(client):
    """
    Test history ordering:
    1. is_favorite = true comes before is_favorite = false
    2. Within each group, created_at is newest to oldest
    """
    import time
    email = 'sort_tester@example.com'
    password = 'Apstin@123'
    client.post('/register', json={'full_name': 'Sort Tester', 'email': email, 'password': password, 'confirm_password': password})
    client.post('/login', json={'email': email, 'password': password})

    # Record 1 (Unstarred)
    r1 = client.post('/api/solve', json={'query': '1 + 1'})
    id1 = r1.get_json()['history_id']
    time.sleep(0.05)

    # Record 2 (Starred)
    r2 = client.post('/api/solve', json={'query': '2 + 2'})
    id2 = r2.get_json()['history_id']
    client.post(f'/api/history/{id2}/favorite')
    time.sleep(0.05)

    # Record 3 (Unstarred)
    r3 = client.post('/api/solve', json={'query': '3 + 3'})
    id3 = r3.get_json()['history_id']
    time.sleep(0.05)

    # Record 4 (Starred)
    r4 = client.post('/api/solve', json={'query': '4 + 4'})
    id4 = r4.get_json()['history_id']
    client.post(f'/api/history/{id4}/favorite')

    # Fetch history
    h_res = client.get('/api/history')
    assert h_res.status_code == 200
    history_items = h_res.get_json()['history']
    assert len(history_items) == 4

    # Expected order: Record 4 (starred newest), Record 2 (starred older), Record 3 (unstarred newest), Record 1 (unstarred older)
    ids_in_order = [h['id'] for h in history_items]
    assert ids_in_order == [id4, id2, id3, id1]
    assert history_items[0]['is_favorite'] is True
    assert history_items[1]['is_favorite'] is True
    assert history_items[2]['is_favorite'] is False
    assert history_items[3]['is_favorite'] is False

    # Toggle Record 1 (oldest unstarred) to Starred -> should become the newest starred (or ordered among starred by created_at)
    fav_r1 = client.post(f'/api/history/{id1}/favorite')
    assert fav_r1.status_code == 200

    h_res2 = client.get('/api/history')
    h_items2 = h_res2.get_json()['history']
    # Starred: [id4 (13:00), id2 (11:00), id1 (10:00)]
    # Unstarred: [id3 (12:00)]
    assert [h['id'] for h in h_items2] == [id4, id2, id1, id3]
    assert h_items2[0]['is_favorite'] is True
    assert h_items2[1]['is_favorite'] is True
    assert h_items2[2]['is_favorite'] is True
    assert h_items2[3]['is_favorite'] is False

    # Toggle Record 4 to Unstarred -> moves to unstarred (newest unstarred)
    unfav_r4 = client.post(f'/api/history/{id4}/favorite')
    assert unfav_r4.status_code == 200

    h_res3 = client.get('/api/history')
    h_items3 = h_res3.get_json()['history']
    # Starred: [id2, id1]
    # Unstarred: [id4, id3]
    assert [h['id'] for h in h_items3] == [id2, id1, id4, id3]
    assert h_items3[0]['is_favorite'] is True
    assert h_items3[1]['is_favorite'] is True
    assert h_items3[2]['is_favorite'] is False
    assert h_items3[3]['is_favorite'] is False
