(function () {
  const btn = document.getElementById("sound-toggle");
  let soundOn = false;
  let beepTimer = null;

  function label() {
    if (!btn) return;
    btn.textContent = soundOn
      ? btn.getAttribute("data-label-on") || ""
      : btn.getAttribute("data-label-off") || "";
  }

  function shouldBeep() {
    return btn && btn.getAttribute("data-sala-evacuar") === "true";
  }

  function beep() {
    if (!soundOn || !shouldBeep()) return;
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    const ctx = new Ctx();
    const o = ctx.createOscillator();
    o.frequency.value = 880;
    o.connect(ctx.destination);
    o.start();
    setTimeout(() => {
      o.stop();
      ctx.close();
    }, 180);
  }

  function syncBeep() {
    if (beepTimer) {
      clearInterval(beepTimer);
      beepTimer = null;
    }
    if (soundOn && shouldBeep()) {
      beepTimer = setInterval(beep, 4000);
    }
  }

  if (btn) {
    btn.addEventListener("click", () => {
      soundOn = !soundOn;
      label();
      syncBeep();
    });
  }

  document.body.addEventListener("htmx:afterSwap", () => {
    const next = document.getElementById("sound-toggle");
    if (next && btn !== next) {
      next.setAttribute("data-sala-evacuar", next.getAttribute("data-sala-evacuar") || "false");
    }
    syncBeep();
  });

  syncBeep();
})();
