// Basketball Prediction System - Frontend JavaScript

// API base URL
const API_BASE = '/api';

// Current calendar state
let currentYear = new Date().getFullYear();
let currentMonth = new Date().getMonth() + 1;

// Initialize app when DOM loads
document.addEventListener('DOMContentLoaded', function() {
    initializeTabs();
    initializeButtons();
    updateMonthLabel();
});

// Tab switching
function initializeTabs() {
    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            // Remove active class from all
            tabButtons.forEach(btn => btn.classList.remove('active'));
            tabContents.forEach(content => content.classList.remove('active'));

            // Add active class to clicked
            button.classList.add('active');
            const tabName = button.getAttribute('data-tab');
            document.getElementById(`${tabName}-tab`).classList.add('active');

            // Load data for specific tabs
            if (tabName === 'calendar') {
                loadCalendar();
            }
        });
    });
}

// Initialize button click handlers
function initializeButtons() {
    document.getElementById('load-upcoming').addEventListener('click', loadUpcomingGames);
    document.getElementById('load-picks').addEventListener('click', loadHighConfidencePicks);
    document.getElementById('load-upsets').addEventListener('click', loadUpsetAlerts);
    document.getElementById('prev-month').addEventListener('click', prevMonth);
    document.getElementById('next-month').addEventListener('click', nextMonth);

    // Modal close
    document.querySelector('.close').addEventListener('click', closeModal);
    window.addEventListener('click', (e) => {
        const modal = document.getElementById('game-modal');
        if (e.target === modal) {
            closeModal();
        }
    });
}

// Load upcoming games
async function loadUpcomingGames() {
    const days = document.getElementById('days-ahead').value;
    const container = document.getElementById('upcoming-games');

    container.innerHTML = '<p class="loading">Loading predictions...</p>';

    try {
        const response = await fetch(`${API_BASE}/predictions/upcoming?days=${days}&refine_top=10`);
        const data = await response.json();

        if (data.success) {
            displayGames(data.predictions, container);
        } else {
            container.innerHTML = `<div class="error">Error: ${data.error}</div>`;
        }
    } catch (error) {
        console.error('Error loading games:', error);
        container.innerHTML = `<div class="error">Failed to load predictions</div>`;
    }
}

// Load high confidence picks
async function loadHighConfidencePicks() {
    const container = document.getElementById('high-confidence-picks');

    container.innerHTML = '<p class="loading">Loading high confidence picks...</p>';

    try {
        const response = await fetch(`${API_BASE}/picks/high-confidence?days=7&max_picks=10`);
        const data = await response.json();

        if (data.success) {
            displayPicks(data.picks, container);
        } else {
            container.innerHTML = `<div class="error">Error: ${data.error}</div>`;
        }
    } catch (error) {
        console.error('Error loading picks:', error);
        container.innerHTML = `<div class="error">Failed to load picks</div>`;
    }
}

// Load upset alerts
async function loadUpsetAlerts() {
    const container = document.getElementById('upset-alerts');

    container.innerHTML = '<p class="loading">Loading upset alerts...</p>';

    try {
        const response = await fetch(`${API_BASE}/alerts/upsets?days=7&max_alerts=5`);
        const data = await response.json();

        if (data.success) {
            displayUpsets(data.alerts, container);
        } else {
            container.innerHTML = `<div class="error">Error: ${data.error}</div>`;
        }
    } catch (error) {
        console.error('Error loading upsets:', error);
        container.innerHTML = `<div class="error">Failed to load alerts</div>`;
    }
}

// Display games
function displayGames(predictions, container) {
    if (predictions.length === 0) {
        container.innerHTML = '<p class="loading">No games found</p>';
        return;
    }

    container.innerHTML = '';

    predictions.forEach(pred => {
        const game = pred.game || {};
        const prediction = pred.prediction || {};

        const card = createGameCard(game, prediction);
        card.addEventListener('click', () => showGameDetail(pred));
        container.appendChild(card);
    });
}

// Create game card element
function createGameCard(game, prediction) {
    const card = document.createElement('div');
    const tier = prediction.confidence_tier || 'low';
    card.className = `game-card ${tier}-confidence`;

    const homeTeam = prediction.home_team || game.home_team || 'Home';
    const awayTeam = prediction.away_team || game.away_team || 'Away';
    const homeProb = prediction.final_home_win_probability || prediction.team_a_win_probability || 50;

    const date = game.start_date ? new Date(game.start_date).toLocaleDateString() : 'TBD';

    card.innerHTML = `
        <div class="game-header">
            <div class="matchup">${homeTeam} vs ${awayTeam}</div>
            <div class="game-date">${date}</div>
        </div>
        <div class="prediction-bar">
            <div class="prediction-fill" style="width: ${homeProb}%">
                ${homeProb.toFixed(1)}%
            </div>
        </div>
        <div class="game-details">
            <div class="detail-item">
                <div class="detail-label">Confidence</div>
                <div class="detail-value">
                    <span class="confidence-badge ${tier}">${tier.toUpperCase()}</span>
                </div>
            </div>
            <div class="detail-item">
                <div class="detail-label">Expected Spread</div>
                <div class="detail-value">${(prediction.expected_point_differential || 0).toFixed(1)} pts</div>
            </div>
        </div>
    `;

    return card;
}

// Display picks
function displayPicks(picks, container) {
    if (picks.length === 0) {
        container.innerHTML = '<p class="loading">No high confidence picks found</p>';
        return;
    }

    container.innerHTML = '<h3>Top High-Confidence Picks</h3>';

    picks.forEach(pick => {
        const prediction = pick.prediction || {};
        const card = createPickCard(pick, prediction);
        container.appendChild(card);
    });
}

// Create pick card
function createPickCard(pick, prediction) {
    const card = document.createElement('div');
    card.className = 'game-card high-confidence';

    const homeTeam = prediction.home_team || 'Home';
    const awayTeam = prediction.away_team || 'Away';
    const homeProb = prediction.final_home_win_probability || prediction.team_a_win_probability || 50;

    const winner = homeProb > 50 ? homeTeam : awayTeam;
    const winProb = Math.max(homeProb, 100 - homeProb);

    card.innerHTML = `
        <div class="game-header">
            <div class="matchup">${homeTeam} vs ${awayTeam}</div>
        </div>
        <div class="pick-summary">
            <strong>PICK: ${winner}</strong> (${winProb.toFixed(1)}% confidence)
        </div>
        ${prediction.reasoning ? `<div class="reasoning">${prediction.reasoning}</div>` : ''}
        ${prediction.key_factors ? renderKeyFactors(prediction.key_factors) : ''}
    `;

    return card;
}

// Display upsets
function displayUpsets(upsets, container) {
    if (upsets.length === 0) {
        container.innerHTML = '<p class="loading">No upset alerts found</p>';
        return;
    }

    container.innerHTML = '<h3>Potential Upset Alerts</h3>';

    upsets.forEach(upset => {
        const prediction = upset.prediction || {};
        const card = createUpsetCard(upset, prediction);
        container.appendChild(card);
    });
}

// Create upset card
function createUpsetCard(upset, prediction) {
    const card = document.createElement('div');
    card.className = 'game-card';

    const homeTeam = prediction.home_team || 'Home';
    const awayTeam = prediction.away_team || 'Away';
    const upsetPotential = prediction.upset_potential || 0;

    card.innerHTML = `
        <div class="game-header">
            <div class="matchup">${homeTeam} vs ${awayTeam}</div>
            <div class="detail-value">Upset Potential: ${upsetPotential}%</div>
        </div>
        ${prediction.reasoning ? `<div class="reasoning">${prediction.reasoning}</div>` : ''}
        ${prediction.key_factors ? renderKeyFactors(prediction.key_factors) : ''}
    `;

    return card;
}

// Render key factors
function renderKeyFactors(factors) {
    if (!Array.isArray(factors) || factors.length === 0) return '';

    const items = factors.map(f => `<li>${f}</li>`).join('');
    return `
        <div class="key-factors">
            <strong>Key Factors:</strong>
            <ul>${items}</ul>
        </div>
    `;
}

// Load calendar
async function loadCalendar() {
    const container = document.getElementById('calendar');
    container.innerHTML = '<p class="loading">Loading calendar...</p>';

    try {
        const response = await fetch(`${API_BASE}/calendar/${currentYear}/${currentMonth}`);
        const data = await response.json();

        if (data.success) {
            displayCalendar(data.games_by_date);
        } else {
            container.innerHTML = `<div class="error">Error: ${data.error}</div>`;
        }
    } catch (error) {
        console.error('Error loading calendar:', error);
        container.innerHTML = `<div class="error">Failed to load calendar</div>`;
    }
}

// Display calendar
function displayCalendar(gamesByDate) {
    const container = document.getElementById('calendar');
    const daysInMonth = new Date(currentYear, currentMonth, 0).getDate();
    const firstDay = new Date(currentYear, currentMonth - 1, 1).getDay();

    let html = '<div class="calendar-grid">';

    // Day headers
    const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    days.forEach(day => {
        html += `<div class="calendar-header">${day}</div>`;
    });

    // Empty cells before first day
    for (let i = 0; i < firstDay; i++) {
        html += '<div class="calendar-day empty"></div>';
    }

    // Days
    for (let day = 1; day <= daysInMonth; day++) {
        const dateStr = `${currentYear}-${String(currentMonth).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
        const games = gamesByDate[dateStr] || [];
        const hasGames = games.length > 0;

        html += `
            <div class="calendar-day ${hasGames ? 'has-games' : ''}" data-date="${dateStr}">
                <div class="day-number">${day}</div>
                ${hasGames ? `<div class="day-games-count">${games.length} game${games.length > 1 ? 's' : ''}</div>` : ''}
            </div>
        `;
    }

    html += '</div>';
    container.innerHTML = html;

    // Add click handlers
    document.querySAll('.calendar-day.has-games').forEach(day => {
        day.addEventListener('click', () => {
            const date = day.getAttribute('data-date');
            loadDayGames(date);
        });
    });
}

// Load games for a specific day
async function loadDayGames(date) {
    try {
        const response = await fetch(`${API_BASE}/predictions/daily/${date}`);
        const data = await response.json();

        if (data.success) {
            showDayGamesModal(data);
        }
    } catch (error) {
        console.error('Error loading day games:', error);
    }
}

// Show day games in modal
function showDayGamesModal(data) {
    const modal = document.getElementById('game-modal');
    const detailDiv = document.getElementById('game-detail');

    let html = `<h2>Games on ${data.date}</h2>`;

    if (data.summary) {
        html += `
            <div class="summary">
                <p><strong>Total Games:</strong> ${data.summary.total_games}</p>
                <p><strong>High Confidence Picks:</strong> ${data.summary.high_confidence_picks}</p>
            </div>
        `;
    }

    html += '<div class="games-list">';
    data.games.forEach(game => {
        const card = createGameCard(game.game, game.prediction);
        html += card.outerHTML;
    });
    html += '</div>';

    detailDiv.innerHTML = html;
    modal.classList.add('active');
}

// Show game detail
function showGameDetail(predData) {
    const modal = document.getElementById('game-modal');
    const detailDiv = document.getElementById('game-detail');

    const game = predData.game || {};
    const prediction = predData.prediction || {};

    const homeTeam = prediction.home_team || game.home_team || 'Home';
    const awayTeam = prediction.away_team || game.away_team || 'Away';

    let html = `
        <h2>${homeTeam} vs ${awayTeam}</h2>
        <div class="game-details">
            <div class="detail-item">
                <div class="detail-label">Home Win Probability</div>
                <div class="detail-value">${(prediction.final_home_win_probability || prediction.team_a_win_probability || 50).toFixed(1)}%</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">Expected Spread</div>
                <div class="detail-value">${(prediction.expected_point_differential || 0).toFixed(1)} pts</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">Confidence</div>
                <div class="detail-value">
                    <span class="confidence-badge ${prediction.confidence_tier || 'medium'}">
                        ${(prediction.confidence_tier || 'medium').toUpperCase()}
                    </span>
                </div>
            </div>
        </div>
    `;

    if (prediction.reasoning) {
        html += `<div class="reasoning"><strong>Analysis:</strong> ${prediction.reasoning}</div>`;
    }

    if (prediction.key_factors) {
        html += renderKeyFactors(prediction.key_factors);
    }

    detailDiv.innerHTML = html;
    modal.classList.add('active');
}

// Close modal
function closeModal() {
    document.getElementById('game-modal').classList.remove('active');
}

// Calendar navigation
function prevMonth() {
    currentMonth--;
    if (currentMonth < 1) {
        currentMonth = 12;
        currentYear--;
    }
    updateMonthLabel();
    loadCalendar();
}

function nextMonth() {
    currentMonth++;
    if (currentMonth > 12) {
        currentMonth = 1;
        currentYear++;
    }
    updateMonthLabel();
    loadCalendar();
}

function updateMonthLabel() {
    const monthNames = ['January', 'February', 'March', 'April', 'May', 'June',
                        'July', 'August', 'September', 'October', 'November', 'December'];
    document.getElementById('current-month').textContent = `${monthNames[currentMonth - 1]} ${currentYear}`;
}
