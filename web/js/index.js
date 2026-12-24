addEventListener('load', () => {

    fillAgentList();

    initiateSkewScroll();

    initializeSearch();

    initializeSettings();

    // EEL EXPOSING
    eel.expose( alertUser );
    eel.expose( askUserToChooseAgent );
    eel.expose( changeStatus );
    eel.expose( hideStopButton )

})

function fillAgentList() {

    const agentsContainer = document.getElementById("agents");

    fetch("./json/agents.json")
    .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then((agentJSON) => {

        let agents = Object.keys( agentJSON );

        for (const agent of agents) {

            let agent_div = document.createElement("div");
            agent_div.className = "agent";
            agent_div.id = agent;

            agent_div.addEventListener('click', () => pickAgent(agent));

            let agent_div_thumbnail = document.createElement("img");
            agent_div_thumbnail.className = "agent-thumb";
            agent_div_thumbnail.alt = agent;
            agent_div_thumbnail.src = `./assets/images/agent-banners/${ agent.toLowerCase() }.png`;

            let agent_div_name = document.createElement("p");
            agent_div_name.innerText = agent;

            agent_div.appendChild( agent_div_thumbnail );
            agent_div.appendChild( agent_div_name );

            agentsContainer.appendChild(agent_div);

        }

    })
    .catch((error) => {
        console.error("Could not load agents.json:", error);
        document.getElementById('status').innerText = "COULD NOT LOAD AGENTS";
    });

}

function toggleSettings() {

    const panel = document.getElementById('settings-panel');
    const toggle = document.getElementById('settings-toggle');
    if (!panel) return;

    const isOpen = !panel.classList.toggle('closed');
    if (toggle) toggle.setAttribute('aria-expanded', String(isOpen));

}

function closeSettings() {

    const panel = document.getElementById('settings-panel');
    const toggle = document.getElementById('settings-toggle');
    if (!panel) return;

    panel.classList.add('closed');
    if (toggle) toggle.setAttribute('aria-expanded', 'false');

}

function applyInstalockMode(mode, persist = true) {

    const normalized = mode === 'continuous' ? 'continuous' : 'once';
    const isContinuous = normalized === 'continuous';

    document.querySelectorAll('input[name="instalock-mode"]').forEach((radio) => {
        radio.checked = radio.value === normalized;
    });
    document.querySelectorAll('.settings-option').forEach((option) => {
        const radio = option.querySelector('input[name="instalock-mode"]');
        option.classList.toggle('selected', !!(radio && radio.checked));
    });

    const panel = document.getElementById('settings-panel');
    if (panel) panel.dataset.mode = normalized;

    const toggle = document.getElementById('settings-toggle');
    if (toggle) toggle.classList.toggle('continuous-active', isContinuous);

    const badge = document.getElementById('mode-badge');
    if (badge) {
        badge.innerText = isContinuous ? 'MODE: CONTINUOUS' : 'MODE: ONCE';
        badge.classList.toggle('continuous-active', isContinuous);
    }

    if (persist && window.eel && typeof eel.set_continuous === 'function') {
        eel.set_continuous(isContinuous);
    }

}

function initializeSettings() {

    let userChanged = false;

    const toggle = document.getElementById('settings-toggle');
    if (toggle) toggle.addEventListener('click', toggleSettings);

    const closeBtn = document.getElementById('settings-close');
    if (closeBtn) closeBtn.addEventListener('click', closeSettings);

    const badge = document.getElementById('mode-badge');
    if (badge) badge.addEventListener('click', toggleSettings);

    document.querySelectorAll('input[name="instalock-mode"]').forEach((radio) => {
        radio.addEventListener('change', () => {
            if (!radio.checked) return;
            userChanged = true;
            applyInstalockMode(radio.value, true);
        });
    });

    document.addEventListener('click', (event) => {
        const panel = document.getElementById('settings-panel');
        if (!panel || panel.classList.contains('closed')) return;
        if (
            event.target.closest('#settings-panel') ||
            event.target.closest('#settings-toggle') ||
            event.target.closest('#mode-badge')
        ) {
            return;
        }
        closeSettings();
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') closeSettings();
    });

    if (window.eel && typeof eel.get_settings === 'function') {
        eel.get_settings()((settings) => {
            if (userChanged) return;
            applyInstalockMode(settings && settings.continuous ? 'continuous' : 'once', false);
        });
    }

}

function alertUser(statusText = '', chosenAgentText = '') {

    gtag('event', `app_state_change_${statusText.split(' ').join('-')}_${chosenAgentText.split(' ').join('-')}`, {});

    let status = document.getElementById('status');
    let chosenAgent = document.getElementById('chosen-agent');
    let agent_preview = document.getElementById('agent-preview');

    agent_preview.src ='./assets/images/slurp.gif';
    status.innerText = statusText;
    chosenAgent.innerText = chosenAgentText;

}

function askUserToChooseAgent() {

    let status = document.getElementById('status');
    let chosenAgent = document.getElementById('chosen-agent');
    let agent_preview = document.getElementById('agent-preview');

    agent_preview.src ='./assets/images/slurp.gif';
    status.innerText = "CHOOSE AN AGENT";
    chosenAgent.innerText = "..."
    hideStopButton();

}

function changeStatus(status) {

    gtag('event', `status_update_${status.split(' ').join('-')}`, {});

    if (status == 'LOCKED') {

        gtag('event', `agent_locked_${document.getElementById('chosen-agent').innerText.split(' ').join('-')}`, {});

    }

    document.getElementById('status').innerText = status;

}

function initiateSkewScroll() {

    const section = document.querySelector('#agents');

    let currentPos = section.scrollTop;

    const update = () => {
        let newPos = section.scrollTop;
        let diff = newPos - currentPos;
        let speed = diff * 0.3;
        if (speed > 10) speed = 10;
        if (speed < -10) speed = -10;
        section.style.transform = `skewY(${ speed }deg)`;

        currentPos = newPos;
        requestAnimationFrame(update);
    }

    update();

}

function pickAgent( agent ) {

    document.getElementById('status').innerText = "WAITING FOR PRE-GAME"
    document.getElementById('chosen-agent').innerText = agent.toUpperCase();
    document.getElementById('agent-preview').src = `./assets/images/agent-previews/${ agent.toLowerCase() }-preview.gif`;
    showStopButton();

    gtag('event', `agent_selected_${agent.split(' ').join('-')}`, {});

    eel.try_lock(agent);

}

function initializeSearch() {

    const searchInput = document.getElementById('agent-search');
    const MAX_FUZZY_LENGTH = 32;
    const MAX_FUZZY_DISTANCE = 2;

    // Iterative Levenshtein distance (the recursive version was exponential and froze
    // the UI on long pasted search terms).
    function levenshteinDistance (source, target) {

        if (source === target) return 0;
        if (!source.length) return target.length;
        if (!target.length) return source.length;

        let previousRow = Array.from({ length: target.length + 1 }, (_, index) => index);

        for (let i = 1; i <= source.length; i++) {

            const currentRow = [i];

            for (let j = 1; j <= target.length; j++) {

                const substitutionCost = source[i - 1] === target[j - 1] ? 0 : 1;

                currentRow[j] = Math.min(
                    currentRow[j - 1] + 1,
                    previousRow[j] + 1,
                    previousRow[j - 1] + substitutionCost
                );

            }

            previousRow = currentRow;

        }

        return previousRow[target.length];

    }

    searchInput.addEventListener('input', (e) => {

        const searchTerm = e.target.value.toLowerCase().trim();
        const agents = document.querySelectorAll('.agent');
        const allowFuzzy = searchTerm.length > 0 && searchTerm.length <= MAX_FUZZY_LENGTH;

        let showAgents = [];
        let hideAgents = [];

        agents.forEach(agent => {

            const agentName = agent.querySelector('p').innerText.toLowerCase();

            if (searchTerm.length === 0 || agentName.includes(searchTerm)) {
                showAgents.push({agent: agent, agentName: agentName});
            }

            else {
                hideAgents.push({agent: agent, agentName: agentName});
            }

        });

        if (showAgents.length === 0 && allowFuzzy) {

            const fuzzyMatches = hideAgents.filter(({agentName}) =>
                Math.abs(searchTerm.length - agentName.length) <= MAX_FUZZY_DISTANCE &&
                levenshteinDistance(searchTerm, agentName) <= MAX_FUZZY_DISTANCE
            );

            showAgents = fuzzyMatches;
            hideAgents = hideAgents.filter(agent => !fuzzyMatches.includes(agent));

        }

        for (const agentStatus of showAgents) {
            agentStatus.agent.classList.remove('hidden');
        };
        for (const agentStatus of hideAgents) {
            agentStatus.agent.classList.add('hidden');
        }

    });

}

function showStopButton() {

    const button = bootstrap.Collapse.getOrCreateInstance( document.getElementById("stop-button-flex-row") );
    button.show();

}

function hideStopButton() {

    const button = bootstrap.Collapse.getOrCreateInstance( document.getElementById("stop-button-flex-row") );
    button.hide();

}

function stopLocking() {

    eel.stop_lock();
    askUserToChooseAgent();

}

function openInstagram() {

    gtag('event', 'social_clicked_instagram', {});

    eel.open_instagram();

}

function openGithub() {

    gtag('event', 'social_clicked_github', {});

    eel.open_github();

}
