/*
 * Release-time gate for the Interview Result Checker.
 *
 * The page ships with one global, window.RELEASE_AT -- an ISO 8601 string in
 * the visitor's local time, injected by result_checker/ui.py from the
 * RELEASE_AT constant in result_checker/config.py. Until that instant this
 * script renders a live countdown; at the instant it hides the countdown and
 * enables the Check button (which starts out disabled).
 *
 * Note: this gate is cosmetic and runs only in the browser. The server
 * performs no time check of its own.
 */
(function () {
  "use strict";

  // Parse once up front. A malformed or missing value fails *open* (release
  // immediately) so a broken config can never lock visitors out.
  var releaseAtMs = Date.parse(window.RELEASE_AT);
  if (!isFinite(releaseAtMs)) {
    releaseAtMs = 0;
  }

  var timerInterval = null;

  function pad2(value) {
    return String(value).padStart(2, "0");
  }

  function updateCountdown() {
    var remainingMs = releaseAtMs - Date.now();

    if (remainingMs <= 0) {
      // Release time reached: hide the countdown and unlock the checker.
      var wrapper = document.getElementById("countdown-wrapper");
      var button = document.getElementById("checkButton");
      if (wrapper) wrapper.style.display = "none";
      if (button) button.disabled = false;
      if (timerInterval) clearInterval(timerInterval);
      return;
    }

    // Break the remaining milliseconds into days / hours / minutes / seconds.
    var days = Math.floor(remainingMs / (1000 * 60 * 60 * 24));
    var hours = Math.floor((remainingMs % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
    var minutes = Math.floor((remainingMs % (1000 * 60 * 60)) / (1000 * 60));
    var seconds = Math.floor((remainingMs % (1000 * 60)) / 1000);

    document.getElementById("days").textContent = pad2(days);
    document.getElementById("hours").textContent = pad2(hours);
    document.getElementById("minutes").textContent = pad2(minutes);
    document.getElementById("seconds").textContent = pad2(seconds);
  }

  // Start once the DOM is parsed (the markup this script touches is all
  // rendered by Shiny above the closing body tag).
  document.addEventListener("DOMContentLoaded", function () {
    timerInterval = setInterval(updateCountdown, 1000);
    updateCountdown();
  });
})();
