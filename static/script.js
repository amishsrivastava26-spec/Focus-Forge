/* Choose a greeting using the time on this computer. */
var currentHour = new Date().getHours();
var greeting = "Good evening";

if (currentHour < 12) {
    greeting = "Good morning";
} else if (currentHour < 17) {
    greeting = "Good afternoon";
}

var greetingHeading = document.getElementById("welcome-greeting");
var studentName = greetingHeading.getAttribute("data-name");
greetingHeading.textContent = greeting + ", " + studentName + "!";

/* Show today's date. */
var today = new Date();
document.getElementById("current-date").textContent = today.toDateString();

/* Ask Flask for the selected graph made by Matplotlib. */
var graphType = document.getElementById("graph-type");
var focusGraph = document.getElementById("focus-graph");

graphType.onchange = function() {
    focusGraph.src = "/focus_graph/" + graphType.value + "?time=" + new Date().getTime();
    focusGraph.alt = graphType.options[graphType.selectedIndex].text + " made with Matplotlib";
    document.getElementById("chart-period-description").textContent =
        graphType.options[graphType.selectedIndex].text + " report";
};

/* Change the selected session duration. */
function chooseDuration(minutes, button) {
    document.getElementById("duration").value = minutes;

    var buttons = document.getElementsByClassName("duration-button");
    for (var i = 0; i < buttons.length; i++) {
        buttons[i].classList.remove("selected");
    }
    button.classList.add("selected");
}

var sessionMode = document.getElementById("session-mode");
var durationInput = document.getElementById("duration");
var breakTimeField = document.getElementById("break-time-field");
var monitorTitle = document.getElementById("monitor-title");
var monitorDescription = document.getElementById("monitor-description");
var monitorIcon = document.getElementById("monitor-icon");

function updateSessionMode() {
    if (sessionMode.value == "pomodoro") {
        durationInput.min = 25;
        if (Number(durationInput.value) < 25) {
            durationInput.value = 25;
        }
        breakTimeField.style.display = "block";
        monitorIcon.textContent = "Timer";
        monitorTitle.textContent = "Pomodoro Timer";
        monitorDescription.textContent = "No webcam. The full study timer counts as focus time.";
        document.getElementById("start-button").textContent = "Start Pomodoro Timer";
    } else {
        durationInput.min = 1;
        breakTimeField.style.display = "none";
        monitorIcon.textContent = "Camera";
        monitorTitle.textContent = "Webcam Focus Monitoring";
        monitorDescription.textContent = "Focus time counts when your face is present and eyes are open.";
        document.getElementById("start-button").textContent = "Start Focus Session";
    }
}

sessionMode.onchange = updateSessionMode;

var startButton = document.getElementById("start-button");
var stopButton = document.getElementById("stop-button");
var sessionMessage = document.getElementById("session-message");
var sessionTimer = document.getElementById("session-timer");
var statusTimer = null;
var pageIsRefreshing = false;

function showTimer(seconds) {
    var minutes = Math.floor(seconds / 60);
    var extraSeconds = seconds % 60;
    var minutesText = String(minutes);
    var secondsText = String(extraSeconds);

    if (minutes < 10) {
        minutesText = "0" + minutesText;
    }
    if (extraSeconds < 10) {
        secondsText = "0" + secondsText;
    }

    var timerText = minutesText + ":" + secondsText;
    sessionTimer.textContent = timerText;
}

/* Check whether the selected session is still running. */
function checkSessionStatus() {
    fetch("/session_status")
    .then(function(response) {
        return response.json();
    })
    .then(function(data) {
        sessionMessage.textContent = data.message;

        if (data.running && data.mode == "pomodoro") {
            sessionTimer.hidden = false;
            showTimer(data.remaining_seconds);
        } else {
            sessionTimer.hidden = true;
        }

        if (data.running) {
            startButton.disabled = true;
            stopButton.disabled = false;
            if (statusTimer == null) {
                statusTimer = setInterval(checkSessionStatus, 1000);
            }
        } else {
            startButton.disabled = false;
            stopButton.disabled = true;
            if (statusTimer != null) {
                clearInterval(statusTimer);
                statusTimer = null;
            }
        }

        if (data.refresh_dashboard && !pageIsRefreshing) {
            pageIsRefreshing = true;
            sessionMessage.textContent = "Session saved. Updating your dashboard...";
            window.setTimeout(function() {
                window.location.reload();
            }, 1000);
        }
    })
    .catch(function() {
        sessionMessage.textContent = "Could not check the session status.";
    });
}

/* Start the focus session. */
document.getElementById("session-form").onsubmit = function(event) {
    event.preventDefault();
    startButton.disabled = true;
    sessionMessage.textContent = "Starting your focus session...";

    fetch("/start_session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            subject: document.getElementById("subject").value,
            duration: document.getElementById("duration").value,
            mode: sessionMode.value,
            break_duration: document.getElementById("break-duration").value
        })
    })
    .then(function(response) {
        return response.json();
    })
    .then(function(data) {
        sessionMessage.textContent = data.message;
        if (data.success) {
            stopButton.disabled = false;
            statusTimer = setInterval(checkSessionStatus, 1000);
        } else {
            startButton.disabled = false;
        }
    })
    .catch(function() {
        sessionMessage.textContent = "Could not start the session. Check the app and try again.";
        startButton.disabled = false;
        stopButton.disabled = true;
    });
};

/* Stop the session and wait for it to finish saving. */
stopButton.onclick = function() {
    stopButton.disabled = true;
    sessionMessage.textContent = "Stopping your session...";

    fetch("/stop_session", { method: "POST" })
    .then(function(response) {
        return response.json();
    })
    .then(function(data) {
        sessionMessage.textContent = data.message;
        if (!data.success) {
            checkSessionStatus();
        }
    })
    .catch(function() {
        sessionMessage.textContent = "Could not stop the session. Try again.";
        stopButton.disabled = false;
    });
};

/* Restore the right buttons if the page is refreshed during a session. */
updateSessionMode();
checkSessionStatus();
